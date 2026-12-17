import hashlib
import json
import logging
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from backend.app.config import (
    OPENAI_API_KEY,
    OPENAI_EMBEDDING_MODEL,
    SOP_DIR,
)

logger = logging.getLogger(__name__)

OPENAI_EMBEDDINGS_URL = "https://api.openai.com/v1/embeddings"

BILINGUAL_SYNONYMS = {
    "scratch": {"scratch", "scratches", "خدش", "خدوش", "clear-coat", "ورنيش"},
    "dent": {"dent", "dents", "انبعاج", "انبعاجات", "deformation", "تشوه"},
    "pass": {"pass", "clean", "سليمة", "اجتاز", "release", "الإفراج"},
    "multiple": {"multiple", "combined", "متعددة", "مركبة", "containment", "احتواء"},
    "rework": {"rework", "polish", "إعادة", "تلميع", "صنفرة"},
    "escalation": {"escalation", "supervisor", "تصعيد", "مشرف"},
}

QUERY_EXPANSIONS = {
    "scratch": "scratch clear-coat primer rework polishing escalation خدش إعادة معالجة",
    "dent": "dent deformation quarantine stamping escalation انبعاج عزل تصعيد",
    "pass": "PASS clean panel release verification اجتاز صفيحة سليمة إفراج",
    "multiple": "multiple combined defects quarantine containment عيوب متعددة احتواء",
}


@dataclass(frozen=True)
class SopChunk:
    chunk_id: str
    sop_id: str
    title: str
    headline: str
    summary: str
    original_text: str
    language: str
    file_name: str
    content_hash: str

    @property
    def page_content(self) -> str:
        return f"{self.headline}\n\n{self.summary}\n\n{self.original_text}"

    @property
    def text(self) -> str:
        return self.original_text


def _split_markdown_sections(content: str) -> list[tuple[str, str]]:
    """Split a markdown SOP into (section_heading, section_body) pairs."""

    lines = content.splitlines()
    sections: list[tuple[str, list[str]]] = []
    current_heading = ""
    current_lines: list[str] = []

    for line in lines:
        if line.startswith("## "):
            if current_lines:
                sections.append((current_heading, current_lines))
            current_heading = line[3:].strip()
            current_lines = [line]
        elif not line.startswith("# "):
            current_lines.append(line)

    if current_lines:
        sections.append((current_heading, current_lines))

    parsed: list[tuple[str, str]] = []
    for heading, body_lines in sections:
        body = "\n".join(body_lines).strip()
        if not body or body.startswith("> Status:") or body.startswith("> الحالة:"):
            non_quote = [
                ln for ln in body_lines if ln.strip() and not ln.strip().startswith(">")
            ]
            if not non_quote:
                continue
        if heading:
            parsed.append((heading, body))

    if not parsed:
        parsed.append(("Overview", content.strip()))

    return parsed


def _summarize_section(sop_id: str, title: str, heading: str, body: str) -> str:
    plain_lines = [
        line.lstrip("-*0123456789. ").strip()
        for line in body.splitlines()
        if line.strip() and not line.startswith("#") and not line.startswith(">")
    ]
    lead = " ".join(plain_lines[:2]).strip()
    if len(lead) > 180:
        lead = lead[:177].rstrip() + "..."
    return f"{sop_id} ({title}) - {heading}: {lead}"


def _parse_sop_file(path: Path, language: str) -> list[SopChunk]:
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        return []

    first_line = content.splitlines()[0].lstrip("#").strip()
    if ":" in first_line:
        sop_id_part, title_part = first_line.split(":", 1)
        sop_id = sop_id_part.strip()
        title = title_part.strip()
    else:
        sop_id = path.stem.upper()
        title = first_line or path.stem

    chunks: list[SopChunk] = []
    for idx, (heading, body) in enumerate(_split_markdown_sections(content), start=1):
        headline = f"{sop_id} — {heading}"
        summary = _summarize_section(sop_id, title, heading, body)
        page_text = f"{headline}\n\n{summary}\n\n{body}"
        content_hash = hashlib.sha256(page_text.encode("utf-8")).hexdigest()[:16]
        chunks.append(
            SopChunk(
                chunk_id=f"{language}:{path.stem}#s{idx}",
                sop_id=sop_id,
                title=title,
                headline=headline,
                summary=summary,
                original_text=body,
                language=language,
                file_name=path.name,
                content_hash=content_hash,
            )
        )

    return chunks


def load_sop_chunks(sop_dir: Path = SOP_DIR) -> list[SopChunk]:
    """Load section-level bilingual markdown SOP chunks from sops/en and sops/ar."""

    chunks: list[SopChunk] = []
    for language in ("en", "ar"):
        lang_dir = sop_dir / language
        if not lang_dir.is_dir():
            continue
        for md_path in sorted(lang_dir.glob("*.md")):
            chunks.extend(_parse_sop_file(md_path, language))
    return chunks


def _request_embeddings(
    texts: list[str],
    api_key: str,
    model: str,
    timeout: float = 15.0,
) -> list[list[float]]:
    payload = json.dumps({"model": model, "input": texts}).encode("utf-8")
    request = urllib.request.Request(
        OPENAI_EMBEDDINGS_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read().decode("utf-8"))
    items = sorted(body["data"], key=lambda entry: entry["index"])
    return [entry["embedding"] for entry in items]


def _load_embedding_cache(cache_file: Path) -> dict[str, list[float]]:
    if not cache_file.is_file():
        return {}
    try:
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, json.JSONDecodeError):
        logger.warning("Ignoring unreadable SOP embedding cache.")
    return {}


def _save_embedding_cache(
    cache_file: Path,
    cache: dict[str, list[float]],
) -> None:
    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(cache), encoding="utf-8")
    except OSError:
        logger.warning("Unable to persist SOP embedding cache.")


def _get_chunk_embeddings(
    chunks: list[SopChunk],
    api_key: str,
    model: str,
    sop_dir: Path,
) -> np.ndarray:
    cache_file = sop_dir / ".cache" / "embeddings.json"
    cache = _load_embedding_cache(cache_file)

    missing = [
        chunk
        for chunk in chunks
        if f"{model}:{chunk.content_hash}" not in cache
    ]

    if missing:
        vectors = _request_embeddings(
            [chunk.page_content for chunk in missing],
            api_key=api_key,
            model=model,
        )
        for chunk, vector in zip(missing, vectors):
            cache[f"{model}:{chunk.content_hash}"] = vector
        _save_embedding_cache(cache_file, cache)

    return np.array(
        [cache[f"{model}:{chunk.content_hash}"] for chunk in chunks],
        dtype=np.float32,
    )


def _tokenize(text: str) -> set[str]:
    tokens = set(re.findall(r"[\w\u0600-\u06FF]+", text.lower()))
    expanded = set(tokens)
    for group in BILINGUAL_SYNONYMS.values():
        if tokens & group:
            expanded |= group
    return expanded


def _lexical_score(query_text: str, chunk: SopChunk) -> float:
    query_tokens = _tokenize(query_text)
    if not query_tokens:
        return 0.0
    doc_tokens = _tokenize(chunk.page_content)
    if not doc_tokens:
        return 0.0
    overlap = len(query_tokens & doc_tokens)
    if overlap == 0:
        return 0.0
    return min(1.0, overlap / max(3.0, len(query_tokens) * 0.6))


def _lexical_retrieve(
    query_text: str,
    chunks: list[SopChunk],
    top_k: int,
    min_score: float,
) -> list[tuple[SopChunk, float]]:
    scored: list[tuple[SopChunk, float]] = []
    for chunk in chunks:
        score = _lexical_score(query_text, chunk)
        if score >= min_score:
            scored.append((chunk, float(score)))

    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:top_k]


def _expand_query(query_text: str) -> str:
    lowered = query_text.lower()
    expansions = [
        phrase
        for key, phrase in QUERY_EXPANSIONS.items()
        if key in lowered
    ]
    return f"{query_text} {' '.join(expansions)}".strip()


def merge_chunks(
    primary: list[tuple[SopChunk, float]],
    secondary: list[tuple[SopChunk, float]],
) -> list[tuple[SopChunk, float]]:
    """Merge and deduplicate ranked chunks (answer.py merge_chunks pattern)."""

    by_id: dict[str, tuple[SopChunk, float]] = {}
    for chunk, score in primary + secondary:
        existing = by_id.get(chunk.chunk_id)
        if existing is None or score > existing[1]:
            by_id[chunk.chunk_id] = (chunk, score)

    merged = list(by_id.values())
    merged.sort(key=lambda item: item[1], reverse=True)
    return merged


def retrieve_sop_passages(
    query_text: str,
    language: str = "en",
    top_k: int = 4,
    min_score: float = 0.25,
    sop_dir: Path = SOP_DIR,
    api_key: str | None = None,
    embedding_model: str | None = None,
) -> list[tuple[SopChunk, float]]:
    """Dual-query retrieve, merge, and hybrid-rerank relevant SOP sections."""

    all_chunks = load_sop_chunks(sop_dir=sop_dir)
    candidates = [chunk for chunk in all_chunks if chunk.language == language]
    if not candidates:
        candidates = all_chunks
    if not candidates:
        return []

    active_key = OPENAI_API_KEY if api_key is None else api_key
    active_model = embedding_model or OPENAI_EMBEDDING_MODEL
    expanded_query = _expand_query(query_text)

    if active_key:
        try:
            doc_matrix = _get_chunk_embeddings(
                candidates,
                api_key=active_key,
                model=active_model,
                sop_dir=sop_dir,
            )
            query_vectors = _request_embeddings(
                [query_text, expanded_query]
                if expanded_query != query_text
                else [query_text],
                api_key=active_key,
                model=active_model,
            )

            def rank_with_vector(raw_vec: list[float]) -> list[tuple[SopChunk, float]]:
                q_vec = np.array(raw_vec, dtype=np.float32)
                norms = np.linalg.norm(doc_matrix, axis=1) * (
                    np.linalg.norm(q_vec) + 1e-12
                )
                sims = np.dot(doc_matrix, q_vec) / np.maximum(norms, 1e-12)
                ranked: list[tuple[SopChunk, float]] = []
                for chunk, sim in zip(candidates, sims.tolist()):
                    # Blend semantic similarity with lexical overlap for reranking
                    hybrid = 0.8 * max(0.0, float(sim)) + 0.2 * _lexical_score(
                        query_text,
                        chunk,
                    )
                    ranked.append((chunk, min(1.0, hybrid)))
                ranked.sort(key=lambda item: item[1], reverse=True)
                return ranked[: max(top_k * 2, 6)]

            primary_hits = rank_with_vector(query_vectors[0])
            secondary_hits = (
                rank_with_vector(query_vectors[1])
                if len(query_vectors) > 1
                else []
            )
            merged = merge_chunks(primary_hits, secondary_hits)
            return [
                (chunk, score)
                for chunk, score in merged[:top_k]
                if score >= min_score
            ]
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as err:
            logger.warning(
                "Falling back to lexical SOP retrieval after embedding error: %s",
                err,
            )

    primary_lex = _lexical_retrieve(
        query_text=query_text,
        chunks=candidates,
        top_k=max(top_k * 2, 6),
        min_score=min_score,
    )
    secondary_lex = (
        _lexical_retrieve(
            query_text=expanded_query,
            chunks=candidates,
            top_k=max(top_k * 2, 6),
            min_score=min_score,
        )
        if expanded_query != query_text
        else []
    )
    return merge_chunks(primary_lex, secondary_lex)[:top_k]
