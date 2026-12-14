"""Small deterministic retrieval evaluation for the local maintenance corpus."""

from __future__ import annotations

from sqlalchemy import select

from app import MaintenanceKnowledgeDoc, Session
from knowledge import hybrid_search


CASES = [
    ("What should we do when the brake warning light stays on?", "brake-warning-response"),
    ("Which items should a driver check before dispatch?", "daily-bus-inspection"),
    ("How does a mechanic close a repair work order?", "work-order-closeout"),
]


def evaluate() -> dict[str, int]:
    with Session() as db:
        docs = db.scalars(select(MaintenanceKnowledgeDoc)).all()
        document_ids = [doc.id for doc in docs if "mechanic" in doc.allowed_roles]
        scores = []
        for question, expected_slug in CASES:
            results = hybrid_search(db, document_ids=document_ids, question=question, top_k=3)
            scores.append(int(bool(results) and results[0]["slug"] == expected_slug))
        return {"cases": len(scores), "top1_hits": sum(scores),
                "top1_accuracy_percent": round(100 * sum(scores) / max(len(scores), 1))}


if __name__ == "__main__":
    from json import dumps
    result = evaluate()
    print(dumps(result, sort_keys=True))
    if result["top1_hits"] != result["cases"]:
        raise SystemExit(1)
