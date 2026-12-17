"""Ingest bilingual SOP markdown documents into the cached embedding store.

Adapted from AI_Reference/RagSystem/pro_implementation/ingest.py for SurfaceIQ.
Run with:
    python -m backend.app.services.sop_ingest
"""

from pathlib import Path

from backend.app.config import (
    OPENAI_API_KEY,
    OPENAI_EMBEDDING_MODEL,
    SOP_DIR,
)
from backend.app.services.sop_rag import (
    _get_chunk_embeddings,
    load_sop_chunks,
)


def ingest_sops(
    sop_dir: Path = SOP_DIR,
    api_key: str | None = None,
    embedding_model: str | None = None,
) -> int:
    """Parse SOP documents into section chunks and precompute embeddings."""

    chunks = load_sop_chunks(sop_dir=sop_dir)
    if not chunks:
        return 0

    active_key = OPENAI_API_KEY if api_key is None else api_key
    active_model = embedding_model or OPENAI_EMBEDDING_MODEL
    if not active_key:
        raise RuntimeError(
            "OPENAI_API_KEY is required to build the SOP embedding index."
        )

    _get_chunk_embeddings(
        chunks=chunks,
        api_key=active_key,
        model=active_model,
        sop_dir=sop_dir,
    )
    return len(chunks)


if __name__ == "__main__":
    count = ingest_sops()
    print(f"Ingested {count} SOP chunks into {SOP_DIR / '.cache'}")
