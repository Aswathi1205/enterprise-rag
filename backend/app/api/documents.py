"""
app/api/documents.py
=====================
Document management endpoints: upload, list, delete.

Upload pipeline (synchronous for simplicity; async in production):
  1. Save PDF to disk
  2. Update document status → "processing"
  3. Chunk the PDF
  4. Generate embeddings for all chunks
  5. Store chunks + embeddings in DB
  6. Update document status → "ready"

Production note: Steps 2-6 should be in a Celery background task
to avoid blocking the HTTP request (large PDFs can take 30+ seconds).
"""
import os
import shutil
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_user, get_db
from app.core.logging_config import get_logger
from app.models.document import Document, DocumentStatus
from app.models.user import User
from app.schemas.document import DocumentListResponse, DocumentResponse
from app.services.chunking import chunk_pdf
from app.services.embedding import embedding_service
from app.services.vector_store import store_chunks

logger = get_logger(__name__)
router = APIRouter(prefix="/documents", tags=["Documents"])

ALLOWED_EXTENSIONS = {".pdf"}
MAX_FILE_SIZE_MB = 50


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile = File(...),
    chunk_size: int = settings.CHUNK_SIZE,
    chunk_overlap: int = settings.CHUNK_OVERLAP,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentResponse:
    """
    Upload a PDF document and trigger the processing pipeline.

    - Validates file type (PDF only).
    - Saves to persistent volume.
    - Chunks + embeds + stores synchronously (move to background task in prod).
    """
    # ── Validation ────────────────────────────────────────────
    ext = os.path.splitext(file.filename or "")[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Only PDF files are supported. Got: '{ext}'.",
        )

    # ── Save file to disk ─────────────────────────────────────
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    unique_filename = f"{uuid.uuid4().hex}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as exc:
        logger.error(f"File save failed: {exc}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="File save failed.")
    finally:
        file.file.close()

    file_size = os.path.getsize(file_path)

    if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {MAX_FILE_SIZE_MB}MB limit.",
        )

    # ── Create DB record ──────────────────────────────────────
    doc = Document(
        owner_id=current_user.id,
        filename=file.filename,
        file_path=file_path,
        file_size_bytes=file_size,
        status=DocumentStatus.uploaded,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # ── Processing pipeline ────────────────────────────────────
    try:
        doc.status = DocumentStatus.processing
        db.commit()

        logger.info(f"Chunking document id={doc.id} ...")
        chunks = chunk_pdf(file_path, chunk_size=chunk_size, chunk_overlap=chunk_overlap)

        logger.info(f"Generating embeddings for {len(chunks)} chunks ...")
        embeddings = embedding_service.get_embeddings(chunks)

        logger.info(f"Storing {len(chunks)} chunks in vector store ...")
        store_chunks(db, doc.id, chunks, embeddings)

        doc.status = DocumentStatus.ready
        db.commit()
        db.refresh(doc)

    except Exception as exc:
        logger.error(f"Document processing failed for doc_id={doc.id}: {exc}", exc_info=True)
        doc.status = DocumentStatus.failed
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document processing failed: {str(exc)}",
        )

    logger.info(f"Document id={doc.id} is ready. owner={current_user.email}")
    return doc


@router.get("/", response_model=DocumentListResponse)
def list_documents(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentListResponse:
    """
    List all documents owned by the current user (paginated).
    Admins see all documents in the system.
    """
    from app.models.user import UserRole

    query = db.query(Document)
    if current_user.role != UserRole.admin:
        query = query.filter(Document.owner_id == current_user.id)

    total = query.count()
    documents = query.order_by(Document.created_at.desc()).offset(skip).limit(limit).all()

    return DocumentListResponse(total=total, documents=documents)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Delete a document and all its chunks (cascade delete in DB).
    Also removes the PDF file from disk.
    Own documents only (admin can delete any).
    """
    from app.models.user import UserRole

    doc: Document | None = db.query(Document).filter(Document.id == document_id).first()

    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    if doc.owner_id != current_user.id and current_user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised.")

    # Remove physical file
    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    db.delete(doc)  # Cascade deletes chunks via FK
    db.commit()
