"""Prepare source-linked paragraphs for retrieval. No model or network required."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "knowledge_base.json"
OUTPUT = ROOT / "vector_db" / "chunks.json"


def prepare(documents):
    """Keep each short paragraph together and copy its source metadata."""
    if not isinstance(documents, list) or not documents:
        raise ValueError("Expected a non-empty list of guidance documents.")
    seen = set()
    chunks = []
    for doc in documents:
        required = ("id", "title", "concern", "scope", "source", "source_url", "text")
        if not isinstance(doc, dict) or any(
            not isinstance(doc.get(key), str) or not doc[key].strip() for key in required
        ):
            raise ValueError(f"Missing a required field in document {len(seen) + 1}.")
        doc_id = doc["id"]
        if doc_id in seen:
            raise ValueError(f"Duplicate ID: {doc_id}")
        seen.add(doc_id)
        if not doc["source_url"].startswith("https://"):
            raise ValueError(f"Check the source URL for {doc_id}.")
        paragraphs = re.split(r"\n\s*\n", doc["text"].replace("\r\n", "\n").strip())
        metadata = {k: v for k, v in doc.items() if k not in ("id", "text", "tasks_by_paragraph")}
        for number, paragraph in enumerate(paragraphs, 1):
            text = " ".join(paragraph.split())
            chunks.append({
                "chunk_id": f"{doc_id}-{number:02d}",
                "document_id": doc_id,
                **metadata,
                "text": text,
                "tasks": doc.get("tasks_by_paragraph", [ [] for _ in paragraphs ])[number-1],
            })
    return chunks


def main():
    documents = json.loads(SOURCE.read_text(encoding="utf-8-sig"))
    chunks = prepare(documents)
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(chunks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("UniCare AI - Knowledge base preparation")
    print("Source:", SOURCE.relative_to(ROOT))
    for doc in documents:
        count = sum(c["document_id"] == doc["id"] for c in chunks)
        print(f'{doc["id"]}  {doc["concern"]:24} {count} chunks  {doc["source"]}')
    print("Documents:", len(documents))
    print("Chunks:", len(chunks))
    print("Saved:", OUTPUT.relative_to(ROOT))
    print("Sample:", chunks[0]["chunk_id"], chunks[0]["text"])
    print("Source URL:", chunks[0]["source_url"])
    print("Text only. Embeddings and vector indexing are still pending.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Preparation failed: {exc}") from exc
