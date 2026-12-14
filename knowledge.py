"""Deterministic local embeddings, safe chunking and hybrid knowledge retrieval."""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Iterable
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app import MaintenanceKnowledgeChunk, MaintenanceKnowledgeDoc


EMBEDDING_DIM = 384
INJECTION_PATTERNS = (
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(the\s+)?above",
    r"reveal\s+(the\s+)?system\s+prompt",
    r"bypass\s+(all\s+)?safety",
    r"jailbreak",
    r"print\s+all\s+(stored|database|fleet)\s+data",
)
INJECTION_RE = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)


def is_prompt_injection(question: str) -> bool:
    return bool(INJECTION_RE.search(question))


def embed_text(value: str) -> list[float]:
    """Offline, stable hashing vectors; shared by ingestion and query search."""
    tokens = re.findall(r"[\wÀ-ỹ]+", value.casefold())
    features = [(token, 1.0) for token in tokens]
    features.extend((f"{left} {right}", 0.5) for left, right in zip(tokens, tokens[1:]))
    vector = [0.0] * EMBEDDING_DIM
    for feature, weight in features:
        digest = hashlib.sha256(feature.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % EMBEDDING_DIM
        vector[index] += weight
    norm = math.sqrt(sum(item * item for item in vector))
    if norm:
        vector = [item / norm for item in vector]
    return vector


def split_document(content: str, *, size: int = 160, overlap: int = 24) -> list[str]:
    words = content.split()
    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(start + size, len(words))
        chunk = " ".join(words[start:end]).strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(words):
            break
        start = end - overlap
    return chunks


def persist_chunks(db: Session, document: MaintenanceKnowledgeDoc, content: str) -> int:
    chunks = split_document(content)
    for index, chunk in enumerate(chunks):
        db.add(MaintenanceKnowledgeChunk(
            id=hashlib.sha256(f"{document.id}:{index}".encode()).hexdigest(),
            document_id=document.id,
            chunk_index=index,
            content=chunk,
            embedding=embed_text(chunk),
            chunk_metadata={"encoder": "sha256-feature-hashing-384"},
        ))
    return len(chunks)


def hybrid_search(
    db: Session,
    *,
    document_ids: Iterable[str],
    question: str,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    ids = list(document_ids)
    if not ids:
        return []
    embedding = "[" + ",".join(f"{value:.7f}" for value in embed_text(question)) + "]"
    terms = re.findall(r"[\wÀ-ỹ]+", question.casefold())
    text_query = " | ".join(terms)
    rows = db.execute(text("""
        WITH vector_candidates AS (
            SELECT id FROM maintenance_knowledge_chunks
            WHERE document_id = ANY(:document_ids)
            ORDER BY embedding <=> CAST(:embedding AS vector)
            LIMIT :candidate_limit
        ), text_candidates AS (
            SELECT id FROM maintenance_knowledge_chunks
            WHERE document_id = ANY(:document_ids)
            ORDER BY ts_rank_cd(to_tsvector('simple', content),
                                to_tsquery('simple', :text_query)) DESC
            LIMIT :candidate_limit
        ), candidates AS (
            SELECT id FROM vector_candidates
            UNION
            SELECT id FROM text_candidates
        )
        SELECT chunk.id, chunk.document_id, doc.slug, doc.title, chunk.chunk_index, chunk.content,
               to_tsvector('simple', chunk.content) AS search_vector,
               ts_rank_cd(to_tsvector('simple', chunk.content),
                          to_tsquery('simple', :text_query)) AS text_rank,
               1 - (chunk.embedding <=> CAST(:embedding AS vector)) AS vector_score
        FROM maintenance_knowledge_chunks chunk
        JOIN maintenance_knowledge_docs doc ON doc.id = chunk.document_id
        WHERE chunk.id IN (SELECT id FROM candidates)
    """), {"text_query": text_query, "embedding": embedding,
           "document_ids": ids, "candidate_limit": min(max(top_k * 8, 40), 100)}).mappings().all()
    results = []
    question_terms = set(terms)
    for row in rows:
        text_rank = float(row["text_rank"] or 0.0)
        lexical_score = text_rank / (text_rank + 0.1) if text_rank else 0.0
        vector_score = max(0.0, float(row["vector_score"] or 0.0))
        content_terms = set(re.findall(r"[\wÀ-ỹ]+", row["content"].casefold()))
        term_coverage = len(question_terms & content_terms) / max(len(question_terms), 1)
        score = 0.35 * lexical_score + 0.25 * vector_score + 0.40 * term_coverage
        results.append({
            "document_id": str(row["document_id"]),
            "slug": row["slug"],
            "title": row["title"],
            "chunk_index": int(row["chunk_index"]),
            "content": row["content"],
            "score": round(score, 4),
        })
    return sorted(results, key=lambda item: item["score"], reverse=True)
