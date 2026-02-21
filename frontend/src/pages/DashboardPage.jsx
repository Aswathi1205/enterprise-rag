/**
 * pages/DashboardPage.jsx
 * ─────────────────────────
 * Document library with drag-and-drop upload.
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { toast } from 'react-toastify'
import { documentsApi } from '../api/client'
import { FileText, Trash2, Upload } from 'lucide-react'

function StatusBadge({ status }) {
    const icons = { ready: '✅', processing: '⏳', failed: '❌', uploaded: '📄' }
    return (
        <span className={`status-badge ${status}`}>
            {icons[status] || '•'} {status}
        </span>
    )
}

function DocumentCard({ doc, onDelete }) {
    const [deleting, setDeleting] = useState(false)

    const handleDelete = async () => {
        if (!confirm(`Delete "${doc.filename}"?`)) return
        setDeleting(true)
        try {
            await documentsApi.delete(doc.id)
            onDelete(doc.id)
            toast.success('Document deleted.')
        } catch {
            toast.error('Failed to delete document.')
        } finally {
            setDeleting(false)
        }
    }

    return (
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flex: 1, minWidth: 0 }}>
                    <FileText size={18} style={{ color: 'var(--accent)', flexShrink: 0 }} />
                    <span style={{ fontWeight: 500, fontSize: '0.875rem', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {doc.filename}
                    </span>
                </div>
                <button id={`delete-doc-${doc.id}`} className="btn btn-danger btn-sm" onClick={handleDelete} disabled={deleting}>
                    {deleting ? <span className="spinner" style={{ width: 14, height: 14, borderTopColor: 'var(--danger)' }} /> : <Trash2 size={14} />}
                </button>
            </div>
            <StatusBadge status={doc.status} />
            <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem', display: 'flex', gap: '1rem' }}>
                <span>{doc.file_size_bytes ? `${(doc.file_size_bytes / 1024).toFixed(1)} KB` : '—'}</span>
                <span>Chunks: {doc.chunk_size ?? '—'} / {doc.chunk_overlap ?? '—'} overlap</span>
            </div>
        </div>
    )
}

export function DashboardPage() {
    const [docs, setDocs] = useState([])
    const [total, setTotal] = useState(0)
    const [loading, setLoading] = useState(true)
    const [uploading, setUploading] = useState(false)
    const [dragging, setDragging] = useState(false)
    const fileInputRef = useRef()

    const fetchDocs = useCallback(async () => {
        try {
            const { data } = await documentsApi.list()
            setDocs(data.documents)
            setTotal(data.total)
        } catch {
            toast.error('Failed to load documents.')
        } finally {
            setLoading(false)
        }
    }, [])

    useEffect(() => { fetchDocs() }, [fetchDocs])

    const handleUpload = async (file) => {
        if (!file || !file.name.endsWith('.pdf')) {
            toast.error('Only PDF files are supported.')
            return
        }
        const formData = new FormData()
        formData.append('file', file)

        setUploading(true)
        try {
            const { data } = await documentsApi.upload(formData)
            setDocs((prev) => [data, ...prev])
            setTotal((t) => t + 1)
            toast.success(`"${data.filename}" uploaded and processed!`)
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Upload failed.')
        } finally {
            setUploading(false)
        }
    }

    const handleDrop = (e) => {
        e.preventDefault()
        setDragging(false)
        handleUpload(e.dataTransfer.files[0])
    }

    return (
        <div>
            <div className="page-header">
                <h1>Document Library</h1>
                <p>{total} document{total !== 1 ? 's' : ''} in your workspace</p>
            </div>

            {/* Upload zone */}
            <div
                id="upload-zone"
                className={`upload-zone ${dragging ? 'dragging' : ''}`}
                style={{ marginBottom: '2rem' }}
                onClick={() => !uploading && fileInputRef.current?.click()}
                onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
                onDragLeave={() => setDragging(false)}
                onDrop={handleDrop}
            >
                <input
                    id="file-input"
                    ref={fileInputRef}
                    type="file"
                    accept=".pdf"
                    style={{ display: 'none' }}
                    onChange={(e) => handleUpload(e.target.files[0])}
                />
                {uploading ? (
                    <>
                        <span className="spinner" style={{ width: 32, height: 32, border: '3px solid rgba(255,255,255,0.2)', borderTopColor: 'var(--accent)', margin: '0 auto 1rem' }} />
                        <p>Processing document...</p>
                    </>
                ) : (
                    <>
                        <div className="upload-icon"><Upload size={36} /></div>
                        <p><strong>Click to upload</strong> or drag and drop</p>
                        <p style={{ marginTop: '0.3rem', fontSize: '0.8rem' }}>PDF files only · Max 50MB</p>
                    </>
                )}
            </div>

            {/* Document grid */}
            {loading ? (
                <div className="empty-state"><span className="spinner" style={{ width: 32, height: 32, borderTopColor: 'var(--accent)', margin: '0 auto' }} /></div>
            ) : docs.length === 0 ? (
                <div className="empty-state">
                    <div className="empty-icon">📂</div>
                    <p>No documents yet. Upload a PDF to get started.</p>
                </div>
            ) : (
                <div className="card-grid">
                    {docs.map((doc) => (
                        <DocumentCard key={doc.id} doc={doc} onDelete={(id) => setDocs((d) => d.filter((x) => x.id !== id))} />
                    ))}
                </div>
            )}
        </div>
    )
}
