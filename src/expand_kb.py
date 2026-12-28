"""UniCare AI: add five attributed guidance notes to the Step 8 corpus.
Run from UniCareAI_System with the web server stopped: python src/expand_kb.py

Only the four managed data files are updated. Existing tests are left alone.
Embeddings come from the existing local Ollama client, never a remote API.
"""
import json
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copy2
from rdflib import Graph
from rdflib.compare import isomorphic

if __package__:
    from . import prepare_kb, student_ontology as ont, vector_search as vs
else:
    import prepare_kb
    import student_ontology as ont
    import vector_search as vs

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/knowledge_base.json"
TTL = ROOT / "ontology/unicare.ttl"
CHUNKS = ROOT / "vector_db/chunks.json"
INDEX = ROOT / "vector_db/index_minilm.json"
BASE = "https://openstax.org/books/college-success/pages/"
NOTES = [
    ("KB06", "TimeManagement", "Start an assignment instead of putting it off",
     "3.3 Procrastination: The Enemy Within", "3-3-procrastination-the-enemy-within",
     "If you keep putting off an assignment, choose one small task with a clear finish. "
     "For example, write a working title and three headings. Put a start time in your calendar and close distracting apps before you begin.",
     "To stay accountable, tell a classmate what you intend to finish and agree on a time to check in. "
     "After you reach that goal, take a short break or choose a small reward before the next task."),
    ("KB07", "StudyPlanning", "Take lecture notes with the Cornell method",
     "5.3 Taking Notes", "5-3-taking-notes",
     "For Cornell notes, divide a page into a wide column for lecture notes, a narrow column for cues and a space at the bottom for a summary. "
     "During the lecture, record key ideas in the wide column. Leave gaps for details you need to check.",
     "To revise with Cornell notes, fill gaps soon after class and write a keyword or question beside each main idea. "
     "Cover the main notes and try to explain the idea from its cue. Finish with a short summary in your own words."),
    ("KB08", "ExamStress", "Settle in and manage time on exam day",
     "6.3 Test Taking, Test Day", "6-3-test-taking",
     "If you feel nervous before an exam, aim to reach the exam room a little early. "
     "Set out only permitted materials, take a few calm breaths and give yourself a quiet moment before the test starts.",
     "When the exam starts, listen for any changes to the instructions. Once allowed, scan the paper to see the sections. "
     "Decide how much time to spend on each section before starting your answers."),
    ("KB09", "UniversityAdjustment", "Participate in a large university class",
     "2.7 The Hidden Curriculum", "2-7-the-hidden-curriculum",
     "If a large lecture makes it difficult to ask questions, write down one point that was unclear. "
     "Ask the lecturer which discussion channel to use or whether you can arrange a short meeting.",
     "If you are new to university and find it hard to join a large discussion, invite a few classmates to review a lecture together. "
     "An available course discussion board can give you time to prepare a question and respond to others."),
    ("KB10", "StudentSupport", "Find tutoring or financial support",
     "1.3 College Culture and Expectations, Table 1.5", "1-3-college-culture-and-expectations",
     "If you are stuck on coursework, ask student support whether peer or staff tutoring is available. "
     "Bring a problem you have attempted, point to the step you find difficult and practise a similar problem yourself.",
     "If your funding no longer covers study costs, ask student services who can explain financial assistance options. "
     "Check eligibility and application rules with the institution. This guide does not confirm any award or entitlement."),
]


def extra_notes():
    return [dict(id=key, title=title, concern=category, scope="general_guidance",
                 source="OpenStax, College Success, " + section, source_url=BASE + slug,
                 accessed="2026-12-27",
                 attribution="Adapted from OpenStax, College Success. Summarised with original examples for UniCare AI. Access for free at " + BASE + "1-introduction",
                 license="CC BY-NC-SA 4.0", license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
                 text=first+"\n\n"+second)
            for key, category, title, section, slug, first, second in NOTES]


def merge(old):
    prepare_kb.prepare(old)
    by_id = {d["id"]:d for d in old}
    for n in range(1,6):
        if f"KB{n:02}" not in by_id:
            raise ValueError("Use the original Step 8 knowledge base. No changes made.")
    for note in extra_notes():
        key = note["id"]
        if key in by_id and by_id[key] != note:
            raise ValueError(f"{key} already contains other material. No changes made.")
        by_id[key] = note
    return list(by_id.values())


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode("utf-8")


def commit(payloads, originals):
    # All validation and local model work happens before any project file is replaced.
    if any((p.read_bytes() if p.exists() else None) != v for p,v in originals.items()):
        raise RuntimeError("Files changed during preparation. Stop the app and try again.")
    backup = ROOT / "vector_db" / "backups" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup.mkdir(parents=True, exist_ok=False)
    for p, content in originals.items():
        if content is not None:
            (backup/p.name).write_bytes(content)
    with TemporaryDirectory(dir=ROOT) as stage:
        for p, b in payloads.items():
            (Path(stage)/p.name).write_bytes(b)
        done = []
        try:
            for p in payloads:
                p.parent.mkdir(exist_ok=True, parents=True)
                (Path(stage)/p.name).replace(p)
                done.append(p)
        except (OSError, KeyboardInterrupt):
            print("Restoring prior files from", backup.relative_to(ROOT))
            for p in reversed(done):
                if originals[p] is None:
                    p.unlink(missing_ok=True)
                else:
                    copy2(backup/p.name, p)
            raise
    print("Previous data backed up in", backup.relative_to(ROOT))


def main():
    print("UniCare AI | Knowledge base v2 |", vs.MODEL)
    originals = {p: p.read_bytes() if p.exists() else None for p in (DATA, TTL, CHUNKS, INDEX)}
    if not originals[DATA]:
        raise ValueError("Missing data/knowledge_base.json. Put expand_kb.py in src.")
    old = json.loads(originals[DATA].decode("utf-8-sig"))
    documents = merge(old)
    chunks = prepare_kb.prepare(documents)
    g = ont.build(documents)
    ttl = g.serialize(format="turtle")
    parsed = Graph().parse(data=ttl, format="turtle")
    if not isomorphic(g,parsed):
        raise ValueError("RDF validation failed. No changes made.")
    ont.check(parsed, documents)
    if originals[TTL]:
        existing = Graph().parse(data=originals[TTL].decode("utf-8-sig"),format="turtle")
        if not (isomorphic(existing,ont.build(old)) or isomorphic(existing,g)):
            raise ValueError("Existing ontology has custom changes. No files were replaced.")
    print("Preparing", len(chunks), "passages using local Ollama...", flush=True)
    inputs = [c["title"]+" — "+c["text"] for c in chunks]
    vectors = []
    for start in range(0, len(inputs), 5):
        vectors.extend(vs.embed(inputs[start:start+5]))
    if len(vectors) != len(chunks) or {len(v) for v in vectors} != {384}:
        raise ValueError("Unexpected vector count or size. No changes made.")
    index = {"model":vs.MODEL, "chunks":chunks, "vectors":vectors}
    commit({DATA:encode(documents), CHUNKS:encode(chunks), TTL:ttl.encode("utf-8"),
            INDEX:encode(index)}, originals)
    print("Documents:",len(documents),"| Chunks:",len(chunks),"| Vector dimensions:",len(vectors[0]))
    for note in extra_notes():
        print(f"  {note['id']}  {note['concern']:22} {note['title']}")
    print("Ontology:",len(g),"triples | RDF round-trip and link checks: PASS")
    print("Index:", INDEX.relative_to(ROOT))
    print("Ready. Existing files in tests/results have been preserved.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
        raise SystemExit(f"Update stopped: {exc}") from exc
