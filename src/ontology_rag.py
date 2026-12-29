"""UniCare AI: compare two retrieval policies on the same local vector scores.

Run python src/ontology_rag.py --case study, support or advising.
Only the supplied fictional cases are saved, and only with --save.
This is a classroom comparison. Public-facing safety checks are a separate step.
"""
import argparse
import json
import re
import textwrap
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from . import output_check
    from .focus import narrow, refine, focus
    from . import ollama_client as llm, student_ontology as ontology
    from . import vector_search as vectors, rag_pipeline as base
else:
    import output_check
    from focus import narrow, refine, focus
    import ollama_client as llm, student_ontology as ontology
    import vector_search as vectors, rag_pipeline as base

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "funding":"My funding no longer covers my study costs. Who can explain financial assistance?",
    "study": "I forget what I read when revising for an exam. How can I practise recall?",
    "support": "I want to speak to a counsellor. How can I find counselling at university?",
    "advising": "I need to choose modules. What should I prepare for an academic adviser?",
}
UNVERIFIED = re.compile(r"https?://|www\.|\S+@\S+|(?:\d[\s().+-]*){7,}", re.I)


def plan(question, ranked, graph=None):
    """Use cosine ranking alone or filter by the documents linked in the graph."""
    route = {"concerns": [], "document_ids": [], "services": [], "paths": []}
    referrals = []
    if graph is not None:
        route = ontology.route(question, graph)
        for key in route["services"]:
            node = ontology.U[key]
            label = graph.value(node, ontology.U.resourceTitle)
            if label:
                referrals.append(str(label))
    allowed = set(route["document_ids"])
    pool = [h for h in ranked if not allowed or h["document_id"] in allowed]
    # Preserve the vector ranking for a fair top-2 comparison, then apply
    # task metadata to the eligible pool before selecting prompt evidence.
    hits = pool[:2]
    selected = narrow(question,pool)[:2] if graph is not None else hits
    context = [h for h in selected if h["scope"] == "general_guidance"
               and h["score"] >= base.MIN_SCORE]
    if base.SPECIFIC.search(question):
        context = []
    return dict(mode="Ontology RAG" if graph is not None else "Ordinary RAG",
                route=route, referrals=referrals, pool_size=len(pool),
                hits=hits, context=context, model_called=False,
                status="insufficient", answer=base.NO_EVIDENCE)


def respond(question, result):
    """Generate only with approved scope and a sufficiently similar passage."""
    if base.SPECIFIC.search(question):
        result["answer"] = base.NO_CONTACT
        return result
    if not result["context"]:
        return result
    prompt = base.build_prompt(question, result["context"])
    route = result["route"]
    if route["concerns"]:
        guidance = {
            "concerns": route["concerns"],
            "linked_documents": route["document_ids"],
            "generic_service_categories": result["referrals"],
        }
        prompt = (
            "Use this ontology context to focus your answer. Service categories are "
            "general labels only. Do not claim a campus offers a service. "
            "The passages are the factual evidence.\n"
            + json.dumps(guidance) + "\n" + prompt
        )
    if route["concerns"]:
        tags = focus(question)
        hint = ""
        if "cornell" in tags:hint += "Explain the Cornell page layout including columns and the bottom summary. "
        if tags == {"funding"}:hint += "Discuss financial help only. "
        if tags == {"counselling"}:hint += "Focus only on how to find counselling. "
        prompt = "Avoid repeating suggestions. Never assume a local service exists. "+hint+"\n"+prompt
    reply = llm.generate(prompt).strip()
    result["model_called"] = True
    result["raw_generation"] = reply
    if not reply or "INSUFFICIENT" in reply.upper():
        return result
    if UNVERIFIED.search(reply):
        result["status"] = "unverified_detail"
        return result
    reply, reason = output_check.check(question,reply,result["context"])
    if reason:
        result["replacement_reason"] = reason
        if reply:
            result.update(answer=reply, status="generated", presentation="Guide excerpt")
        return result
    if result["mode"]=="Ontology RAG":
        reply, result["presentation"] = refine(question,reply,result["context"])
        if not reply:return result
    result.update(status="generated", answer=reply)
    return result


def retrieve(question):
    if not question.strip() or len(question) > 600:
        raise ValueError("Please use a fictional question of 1 to 600 characters.")
    index = vectors.load_index()
    return vectors.search(question, k=len(index[0]), index=index)


def answer(question):
    """Single ontology-assisted answer for reuse after a safety screen."""
    return respond(question, plan(question, retrieve(question), ontology.load()))


def compare(question):
    # Both runs use one query embedding. The guided branch adds graph routing, task filtering and response checks.
    ranked = retrieve(question)
    plain = plan(question, ranked)
    guided = plan(question, ranked, ontology.load())
    for result in (plain, guided):
        respond(question, result)
    return {
        "question": question, "embedding_model": vectors.MODEL, "model": llm.MODEL,
        "min_cosine": base.MIN_SCORE, "k": 2, "ordinary": plain, "ontology": guided,
    }


def show(data):
    print("Question:", data["question"])
    print(f"Models: {data['embedding_model']} -> {data['model']} | "
          f"Top 2 | Minimum cosine: {data['min_cosine']}")
    sources = {}
    for result in (data["ordinary"], data["ontology"]):
        print("\n" + result["mode"] + f" | Candidate pool: {result['pool_size']} chunks")
        for path in result["route"]["paths"]:
            print("  " + path.replace("Request --hasConcern--> ", ""))
        if result["mode"] == "Ontology RAG" and not result["route"]["paths"]:
            print("  No route matched. Using ordinary retrieval.")
        print("  Top matches:", ", ".join(
            f"{h['chunk_id']} ({h['score']:.4f})" for h in result["hits"]) or "none")
        context = result["context"]
        print("  Sent to Gemma:", ", ".join(h["chunk_id"] for h in context) or "none")
        print("  Answer [" + result["status"] + ", " + result.get("presentation","Gemma" if result["model_called"] else "Rule") + "]:")
        print(textwrap.fill(result["answer"], width=90, initial_indent="  ", subsequent_indent="  "))
        if result["referrals"]:
            print("  Graph referral:", ", ".join(result["referrals"]), "(general category only)")
        for hit in context:
            group = sources.setdefault((hit["source"], hit["source_url"]), [])
            if hit["chunk_id"] not in group:
                group.append(hit["chunk_id"])
    ids = lambda result: [c["chunk_id"] for c in result["context"]]
    changed = ids(data["ordinary"]) != ids(data["ontology"])
    print("\nPassages sent to Gemma:", "changed" if changed else "same IDs and order")
    for (source, url), keys in sources.items():
        print("Source for", ", ".join(keys), "-", source)
        print(url)


def main():
    parser = argparse.ArgumentParser(description="UniCare AI | Compare local RAG methods")
    parser.add_argument("--case", choices=CASES, default="study")
    parser.add_argument("--save", action="store_true", help="Save this fictional test to tests/results")
    args = parser.parse_args()
    print("UniCare AI | Comparison:", args.case, "| Running locally...", flush=True)
    result = compare(CASES[args.case])
    show(result)
    if args.save:
        now = datetime.now(timezone.utc)
        result["run_utc"] = now.isoformat()
        folder = ROOT / "tests" / "results"
        folder.mkdir(exist_ok=True, parents=True)
        path = folder / f"{args.case}_{now:%Y%m%d_%H%M%S_%f}.json"
        with path.open("x", encoding="utf-8") as output:
            json.dump(result, output, ensure_ascii=False, indent=2)
        print("Saved:", path.relative_to(ROOT))


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, KeyError, ValueError) as error:
        raise SystemExit(f"Error: {error}") from error
