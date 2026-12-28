"""Recalculate evidence metrics for the archived run using the standard library."""
from pathlib import Path
from statistics import median
import json

RUN = Path(__file__).resolve().parent / "results" / "evaluation_20261227_193457_884463.json"


def check(value, label):
    if not value:
        raise ValueError("Inconsistent archived results for " + label)


def main():
    data = json.loads(RUN.read_text(encoding="utf-8-sig"))
    rows, summary = data["results"], data["summary"]
    check(data["complete"] and data["fictional"], "run status")
    check([r["case"]["id"] for r in rows] == [f"T{i:02d}" for i in range(1, 21)], "case list")
    for r in rows:
        check(r["technical_pass"] == all(r["checks"].values()), r["case"]["id"])
    guidance = [r for r in rows if r["case"]["expected"] == "generated"]
    other = [r for r in rows if r not in guidance]
    n = len(guidance)
    check(summary["completed"] == len(rows) and summary["retrieval_cases"] == n == 14, "total")
    check(summary["technical_checks_passed"] == sum(r["technical_pass"] for r in rows), "checks")
    check(summary["routing_checks_passed"] == sum(r["technical_pass"] for r in other), "routing")
    check(summary["generated"] == sum(r["response"]["status"] == "generated" for r in guidance), "answers")
    print("Recorded technical passes:", summary["technical_checks_passed"], "of", len(rows))
    for mode in ("ordinary", "ontology"):
        count = hits = contexts = 0
        for r in guidance:
            saved = r[mode]
            ids = {p["id"] for p in saved["top2"]}
            labels = set(r["case"]["relevant"])
            matched = len(ids & labels)
            relevant = int(bool(labels.intersection(saved["context_ids"])))
            check(len(ids) == 2 and saved["precision_at_2"] == matched / 2, r["case"]["id"])
            check(saved["hit_at_2"] == int(matched > 0) and saved["relevant_context"] == relevant, mode)
            if mode == "ontology":
                check(saved["context_ids"] == [p["id"] for p in r["response"]["passages"]], "app context")
            count += matched
            hits += int(matched > 0)
            contexts += relevant
        metrics = dict(hit_at_2=hits/n, precision_at_2=count/(2*n), relevant_context=contexts/n)
        for name, value in metrics.items():
            check(round(value, 4) == summary[mode][name], mode + " " + name)
        print(mode, f"Hit@2 {hits}/{n}, P@2 {count}/{2*n}, relevant context {contexts}/{n}")
    ceiling = sum(min(2,len(r["case"]["relevant"])) for r in guidance)/(2*n)
    check(round(ceiling,4) == summary["mean_p_at_2_ceiling"], "ceiling")
    latency = median(r["elapsed_s"] for r in guidance)
    check(abs(latency - summary["median_guidance_seconds"]) < 0.000501, "median")
    print("Changed context IDs:", [r["case"]["id"] for r in guidance
                                   if r["ordinary"]["context_ids"] != r["ontology"]["context_ids"]])
    print(f"Median guidance call {latency:.2f} s. Label ceiling {ceiling:.1%}.")
    print("Archived metrics agree. This check does not run models or assess answer quality.")


if __name__ == "__main__":
    main()
