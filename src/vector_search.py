"""UniCare AI: build a small local vector index and show retrieval evidence.

Run from the project root:
    python src/vector_search.py
    python src/vector_search.py "How can I remember what I read?"
    python src/vector_search.py --rebuild
Requires the Ollama app and the local all-minilm:22m model.
"""

import argparse
import json
import math
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DB = Path(__file__).resolve().parents[1] / "vector_db"
CHUNKS = DB / "chunks.json"
INDEX = DB / "index_minilm.json"
MODEL = "all-minilm:22m"
URL = "http://127.0.0.1:11434/api/embed"
DEMO = "I have a report due and an exam in the same week. How can I plan my time?"


def normalize(vector):
    """Make a vector unit length so a dot product gives cosine similarity."""
    if not isinstance(vector, list) or not vector or not all(
        isinstance(x, (float, int)) and math.isfinite(x) for x in vector
    ):
        raise ValueError("Invalid embedding. Check Ollama and retry with --rebuild.")
    length = math.hypot(*vector)
    if not length or not math.isfinite(length):
        raise ValueError("Invalid vector length. Retry with --rebuild.")
    return [x / length for x in vector]


def embed(texts):
    """Send texts to local Ollama. The same model encodes passages and queries."""
    body = {"model": MODEL, "input": texts, "truncate": False}
    req = Request(URL, data=json.dumps(body).encode("utf-8"),
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=180) as response:
            result = json.load(response)
    except HTTPError as exc:
        error = exc.read().decode("utf-8", errors="replace")
        hint = f" Run ollama pull {MODEL} if the model is missing."
        raise RuntimeError(f"Ollama HTTP {exc.code}: {error}.{hint}") from exc
    except TimeoutError as exc:
        raise RuntimeError("Ollama timed out. Close unused apps and retry.") from exc
    except URLError as exc:
        raise RuntimeError("Open Ollama and check 'ollama list', then retry.") from exc
    vectors = result.get("embeddings") if isinstance(result, dict) else None
    if not isinstance(vectors, list) or len(vectors) != len(texts):
        raise ValueError("Ollama did not return one embedding per input.")
    vectors = [normalize(v) for v in vectors]
    if len({len(v) for v in vectors}) != 1:
        raise ValueError("Ollama returned inconsistent vector sizes.")
    return vectors


def load_index(rebuild=False):
    """Build once, then reuse until the chunks or embedding model change."""
    if not CHUNKS.is_file():
        raise FileNotFoundError("Missing vector_db/chunks.json. Run python src/prepare_kb.py first.")
    chunks = json.loads(CHUNKS.read_text(encoding="utf-8-sig"))
    fields = ("chunk_id", "text", "title", "source", "source_url", "scope")
    if not isinstance(chunks, list) or not chunks or any(
        not isinstance(c, dict) or any(not isinstance(c.get(k), str) or not c[k].strip()
                                       for k in fields) for c in chunks
    ):
        raise ValueError("Invalid chunks. Run python src/prepare_kb.py again.")
    if len(set(c["chunk_id"] for c in chunks)) != len(chunks):
        raise ValueError("Duplicate chunk IDs. Check the knowledge base.")
    if INDEX.is_file() and not rebuild:
        try:
            saved = json.loads(INDEX.read_text(encoding="utf-8"))
            if saved["model"] == MODEL and saved["chunks"] == chunks:
                vectors = [normalize(v) for v in saved["vectors"]]
                if len(vectors) == len(chunks) and len({len(v) for v in vectors}) == 1:
                    return chunks, vectors
        except (KeyError, ValueError, TypeError):
            pass  # A damaged cache can be rebuilt from the original chunks.
    vectors = embed([c["title"] + " — " + c["text"] for c in chunks])
    data = {"model": MODEL, "chunks": chunks, "vectors": vectors}
    temp = INDEX.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    temp.replace(INDEX)
    return chunks, vectors


def search(question, k=2, index=None):
    """Return ranked passage candidates, not a generated or verified answer."""
    if not question.strip() or k < 1:
        raise ValueError("Provide a non-empty question and a positive result count.")
    chunks, vectors = index if index is not None else load_index()
    query = embed([question.strip()])[0]
    if len(query) != len(vectors[0]):
        raise ValueError("Vector sizes differ. Retry with --rebuild.")
    ranked = []
    for chunk, vector in zip(chunks, vectors, strict=True):
        score = math.fsum(a * b for a, b in zip(query, vector, strict=True))
        ranked.append({**chunk, "score": score})
    return sorted(ranked, key=lambda hit: hit["score"], reverse=True)[:k]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", default=DEMO)
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    print("UniCare AI | Local semantic search")
    print("Embedding model:", MODEL, flush=True)
    chunks, vectors = load_index(args.rebuild)
    print("Indexed chunks:", len(chunks))
    print("Vector dimensions:", len(vectors[0]))
    print("Index:", INDEX.relative_to(DB.parent))
    print("Question:", args.question)
    for rank, hit in enumerate(search(args.question, index=(chunks, vectors)), 1):
        print(f"\nRank {rank} | {hit['chunk_id']} | Cosine similarity: {hit['score']:.4f}")
        print("Passage:", hit["text"])
        print("Source:", hit["source"])
        print("URL:", hit["source_url"])
    print("\nRetrieval only. Check relevance before using the passages as evidence.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as error:
        raise SystemExit(f"Error: {error}") from error
