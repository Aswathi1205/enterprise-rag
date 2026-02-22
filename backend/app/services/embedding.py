"""
app/services/embedding.py
==========================
Embedding generation — converts text into dense vector representations.

PROVIDER PATTERN:
-----------------
The EmbeddingService is an abstract factory — swap providers without
changing any other code. Just set EMBEDDING_PROVIDER=openai|local in .env.

LOCAL PROVIDER (offline mode):
-------------------------------
Uses a deterministic hash-based projection when no internet/ML model is
available. Documents can be uploaded and queried without any external calls.
Search quality is lower than real embeddings but the full pipeline works.
Once network access is available, switch back to EMBEDDING_PROVIDER=openai.
"""
import hashlib
import math
from typing import List

from app.core.config import settings
from app.core.logging_config import get_logger

logger = get_logger(__name__)

# Embedding dimensions — match OpenAI ada-002 so the same vector column works
_DIMS = 1536


def _hash_embed(text: str) -> List[float]:
    """
    Deterministic, offline, zero-dependency pseudo-embedding.

    Strategy: character 3-gram hashing with random projection.
      1. Tokenise text into overlapping 3-character n-grams.
      2. For each trigram, map its SHA-256 hash bytes across the _DIMS dimensions.
      3. L2-normalise the result so cosine similarity == dot product.

    NOT semantically accurate (synonyms get different vectors) but
    entirely reproducible and requires no internet or ML libraries.
    """
    arr = [0.0] * _DIMS
    text_lower = text.lower()
    tokens = [text_lower[i:i+3] for i in range(len(text_lower) - 2)] or [text_lower[:3].ljust(3)]

    for token in tokens:
        h = hashlib.sha256(token.encode()).digest()
        for dim, byte in enumerate(h):
            idx = dim % _DIMS
            arr[idx] += (byte / 127.5) - 1.0

    # L2-normalise
    magnitude = math.sqrt(sum(x * x for x in arr)) or 1.0
    return [x / magnitude for x in arr]


class EmbeddingService:
    """
    Provider-agnostic embedding service.
    Supports: 'local' (offline hash projection, no internet required) and 'openai'.
    """

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Encode a list of texts into embedding vectors.

        Args:
            texts: List of strings to embed.

        Returns:
            List of float vectors, each of length EMBEDDING_DIMENSIONS.
        """
        if not texts:
            return []

        provider = settings.EMBEDDING_PROVIDER
        logger.info(f"Generating embeddings for {len(texts)} texts via provider={provider}.")

        if provider == "openai":
            return self._embed_openai(texts)
        else:
            return self._embed_local(texts)

    def _embed_local(self, texts: List[str]) -> List[List[float]]:
        """
        Offline hash-based embedding (no internet, no ML model required).
        Deterministic: same text always produces the same vector.
        """
        logger.info(
            "Using offline hash-based embedding (EMBEDDING_PROVIDER=local). "
            "Structural similarity works; semantic similarity (synonyms) does not. "
            "Set EMBEDDING_PROVIDER=openai once Docker network access is available."
        )
        return [_hash_embed(text) for text in texts]

    def _embed_openai(self, texts: List[str]) -> List[List[float]]:
        """Use OpenAI's text-embedding-ada-002 (1536 dims, requires OPENAI_API_KEY and internet)."""
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        response = client.embeddings.create(
            input=texts,
            model=settings.OPENAI_EMBEDDING_MODEL,
        )
        embeddings = [item.embedding for item in response.data]
        
        # Validation
        for idx, emb in enumerate(embeddings):
            if len(emb) != settings.EMBEDDING_DIMENSIONS:
                raise ValueError(
                    f"OpenAI returned embedding of size {len(emb)}, "
                    f"but expected {settings.EMBEDDING_DIMENSIONS}."
                )
        return embeddings


# Module-level singleton
embedding_service = EmbeddingService()
