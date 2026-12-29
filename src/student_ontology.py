"""UniCare AI: build an OWL vocabulary, save as Turtle and trace resource choices.

From UniCareAI_System:
    python src/student_ontology.py
    python src/student_ontology.py --demo
    python src/student_ontology.py --query "How can I plan my time?"

English phrases identify candidate concepts. The RDF graph selects resources.
These examples are general guidance, not a crisis classifier or a campus directory.
"""
import argparse
import json
import re
from pathlib import Path
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, OWL, XSD
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "knowledge_base.json"
FILE = ROOT / "ontology" / "unicare.ttl"
U = Namespace("https://example.org/unicare#")  # Local vocabulary identifier.
CLASSES = {
    "StudentRequest": None, "StudentConcern": None,
    "AcademicConcern": "StudentConcern", "WellbeingConcern": "StudentConcern",
    "SupportResource": None, "GuidanceDocument": "SupportResource",
    "ReferralService": "SupportResource",
}
RELATIONS = {
    "hasConcern": ("StudentRequest", "StudentConcern"),
    "supportedBy": ("StudentConcern", "SupportResource"),
    "recommendsResource": ("StudentConcern", "GuidanceDocument"),
    "requiresReferral": ("StudentConcern", "ReferralService"),
    "applicableTo": ("SupportResource", "StudentConcern"),
    "relatedTo": ("StudentConcern", "StudentConcern"),
}
# Phrases are transparent rules. No student messages are written to the graph.
CONCERNS = {
    "TimeManagement": ("AcademicConcern", "Managing time and deadlines",
        ["putting off","procrastinating","stay accountable","put off","procrastination","plan my time", "deadlines", "same week", "time management", "manage my time", "study schedule"]),
    "FinancialSupport": ("StudentConcern", "Finding financial guidance",
        ["financial assistance","funding","financial aid","study costs","financial support","scholarship","bursary"]),
    "StudyPlanning": ("AcademicConcern", "Learning and recall",
        ["cornell","lecture notes","forget what i read", "cannot remember", "can't remember", "recall", "revision", "study plan", "study tips"]),
    "ExamStress": ("WellbeingConcern", "Ordinary examination stress",
        ["exam stress", "exam anxiety", "nervous before", "exam nerves", "worried about my exam"]),
    "UniversityAdjustment": ("WellbeingConcern", "Adjusting to university",
        ["new to university", "first semester", "feel isolated", "lonely", "make friends", "settling in"]),
    "StudentSupport": ("StudentConcern", "Finding student support",
        ["student support", "student services", "tutoring", "academic advice"]),
    "CourseChoice": ("AcademicConcern", "Request for academic advising",
        ["choose modules", "which modules", "module selection", "choose my courses", "academic adviser", "academic advisor"]),
    "CounsellingRequest": ("WellbeingConcern", "Request to speak to a counsellor",
        ["counselling","counseling","counsellor","counselor","speak to a counsellor", "talk to a counsellor", "see a counsellor",
         "speak to a counselor", "talk to a counselor", "find counselling", "find counseling"]),
}
SERVICES = {
    "AcademicAdvising": ("CourseChoice", "Academic advising",
        "A human adviser can discuss module choices and programme requirements."),
    "CounsellingService": ("CounsellingRequest", "University counselling",
        "A student can ask about speaking to a qualified counsellor."),
}
EXAMPLES = [
    ("ExampleA", "I forget what I read. How can I revise?", "StudyPlanning"),
    ("ExampleB", "I want to speak to a counsellor. Where should I start?", "CounsellingRequest"),
]


def normal(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def name(node):
    return str(node).rsplit("#", 1)[-1]


def build(documents):
    g = Graph()
    g.bind("uni", U)
    g.add((U.UniCare, RDF.type, OWL.Ontology))
    g.add((U.UniCare, RDFS.comment, Literal("Student support prototype. Service types are generic.")))
    for cls, parent in CLASSES.items():
        g.add((U[cls], RDF.type, OWL.Class))
        if parent:
            g.add((U[cls], RDFS.subClassOf, U[parent]))
    for rel, (domain, target) in RELATIONS.items():
        g.add((U[rel], RDF.type, OWL.ObjectProperty))
        g.add((U[rel], RDFS.domain, U[domain]))
        g.add((U[rel], RDFS.range, U[target]))
    for rel in [U.recommendsResource, U.requiresReferral]:
        g.add((rel, RDFS.subPropertyOf, U.supportedBy))
    g.add((U.applicableTo, OWL.inverseOf, U.supportedBy))
    for field in ["resourceTitle", "description", "source", "applicability", "sourceURL", "phrase"]:
        g.add((U[field], RDF.type, OWL.DatatypeProperty))
        g.add((U[field], RDFS.domain, U.StudentConcern if field == "phrase" else U.SupportResource))
        g.add((U[field], RDFS.range, XSD.anyURI if field == "sourceURL" else XSD.string))

    for key, (kind, label, phrases) in CONCERNS.items():
        g.add((U[key], RDF.type, U[kind]))
        g.add((U[key], RDFS.label, Literal(label)))
        for phrase in phrases:
            g.add((U[key], U.phrase, Literal(phrase)))

    def connect(concern, relation, resource):
        g.add((concern, relation, resource))
        g.add((concern, U.supportedBy, resource))
        g.add((resource, U.applicableTo, concern))

    def describe(node, kind, title, description, doc, scope):
        g.add((node, RDF.type, kind))
        g.add((node, RDFS.label, Literal(title)))
        for prop, value in [(U.resourceTitle, title), (U.description, description),
                            (U.source, doc["source"]), (U.applicability, scope)]:
            g.add((node, prop, Literal(value)))
        g.add((node, U.sourceURL, Literal(doc["source_url"], datatype=XSD.anyURI)))

    if not isinstance(documents, list) or not documents:
        raise ValueError("Expected a list of documents.")
    seen, support = set(), []
    for doc in documents:
        key, category = doc["id"], doc["concern"]
        if not re.fullmatch(r"KB[0-9]+", key) or key in seen:
            raise ValueError(f"Invalid or duplicate document identifier: {key}")
        if category not in CONCERNS:
            raise ValueError(f"Add a concept for {category} before rebuilding.")
        seen.add(key)
        describe(U[key], U.GuidanceDocument, doc["title"], doc["text"].split("\n")[0],
                 doc, doc["scope"])
        connect(U[category], U.recommendsResource, U[key])
        if key == "KB10":
            connect(U.FinancialSupport, U.recommendsResource, U[key])
        if category == "StudentSupport":
            support.append(doc)
    if not support:
        raise ValueError("No student support document found.")
    for service, (concept, label, description) in SERVICES.items():
        g.add((U[concept], U.relatedTo, U.StudentSupport))
        describe(U[service], U.ReferralService, label, description, support[0],
                 "General service type. Confirm local availability and eligibility.")
        connect(U[concept], U.requiresReferral, U[service])
    for key, _, concept in EXAMPLES:
        g.add((U[key], RDF.type, U.StudentRequest))
        g.add((U[key], U.hasConcern, U[concept]))
    return g


def route(question, graph=None):
    """Return traceable document and service IDs. Never persist user input."""
    g = graph if graph is not None else load()
    text = " " + normal(question) + " "
    concepts = {node for node, phrase in g.subject_objects(U.phrase)
                if " " + normal(str(phrase)) + " " in text}
    docs, services, paths = set(), set(), []
    for node in sorted(concepts):
        prefix = "Request --hasConcern--> " + name(node)
        for service in sorted(g.objects(node, U.requiresReferral)):
            services.add(name(service))
            paths.append(prefix + " --requiresReferral--> " + name(service))
        # Follow direct document recommendations and one related concept.
        for other in [node] + sorted(g.objects(node, U.relatedTo)):
            via = "" if other == node else " --relatedTo--> " + name(other)
            for doc in sorted(g.objects(other, U.recommendsResource)):
                docs.add(name(doc))
                paths.append(prefix + via + " --recommendsResource--> " + name(doc))
    return {"concerns": sorted(map(name, concepts)), "document_ids": sorted(docs),
            "services": sorted(services), "paths": paths}


def load():
    if not FILE.exists():
        raise FileNotFoundError("Run python src/student_ontology.py first.")
    return Graph().parse(data=FILE.read_text(encoding="utf-8"), format="turtle")


def check(g, documents):
    for doc in documents:
        node, concern = U[doc["id"]], U[doc["concern"]]
        if (concern, U.recommendsResource, node) not in g or (node, U.applicableTo, concern) not in g:
            raise ValueError("Missing link for " + doc["id"])
    for key, question, _ in EXAMPLES:
        result = route(question, g)
        expected = name(g.value(U[key], U.hasConcern))
        if expected not in result["concerns"] or not result["document_ids"]:
            raise ValueError("Check ontology example " + key)
    if "CounsellingService" not in route(EXAMPLES[1][1], g)["services"]:
        raise ValueError("Missing counselling service link.")


def main():
    cli = argparse.ArgumentParser(description="Build or explore the UniCare student ontology.")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--demo", action="store_true")
    group.add_argument("--query")
    args = cli.parse_args()
    if args.demo or args.query is not None:
        g = load()
        print("UniCare AI | Ontology routing only | ontology/unicare.ttl")
        for question in ([q for _, q, _ in EXAMPLES] if args.demo else [args.query]):
            r = route(question, g)
            print("\nQuestion:", question)
            for path in r["paths"]:
                print(path)
            if not r["paths"]:
                print("No matching concept. Ask for clarification or try semantic retrieval.")
            for key in r["document_ids"] + r["services"]:
                print("Selected:", key, "-", g.value(U[key], U.resourceTitle))
        return
    documents = json.loads(DATA.read_text(encoding="utf-8-sig"))
    g = build(documents)
    data = g.serialize(format="turtle")
    parsed = Graph().parse(data=data, format="turtle")
    if not isomorphic(g, parsed):
        raise ValueError("RDF round-trip check failed.")
    check(parsed, documents)
    FILE.parent.mkdir(exist_ok=True)
    # Preserve any manually edited ontology before replacing it.
    if FILE.exists() and FILE.read_text(encoding="utf-8") != data:
        from datetime import datetime
        from shutil import copy2
        copy2(FILE, FILE.with_name("unicare_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".ttl"))
    FILE.write_text(data, encoding="utf-8")
    print("UniCare AI | OWL ontology | RDFLib | Turtle")
    print("Classes:", len(CLASSES), "| Object properties:", len(RELATIONS),
          "| Data properties:", len(set(g.subjects(RDF.type, OWL.DatatypeProperty))))
    for cls, parent in CLASSES.items():
        print(" ", cls, "subClassOf " + parent if parent else "")
    print("Object properties:")
    for prop, (left, right) in RELATIONS.items():
        print(f"  {left} --{prop}--> {right}")
    print("Concerns:", len(CONCERNS), "| Documents:", len(documents),
          "| Generic services:", len(SERVICES))
    print("Example links:")
    for item in sorted(g.subjects(RDF.type, U.GuidanceDocument)):
        for concern in sorted(g.objects(item, U.applicableTo)):
            print(" ", name(concern), "--recommendsResource-->", name(item))
    print("RDF round-trip and link checks: PASS | Triples:", len(g))
    print("Saved:", FILE.relative_to(ROOT))


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, TypeError) as exc:
        raise SystemExit(f"Ontology error: {exc}") from exc
