# UniCare AI

A local, English-language undergraduate support chatbot for a coursework demonstration. It answers questions about studying, exam stress, time management, university adjustment and finding support. Students can open **How this answer was made** to inspect the passages, similarity scores and ontology paths behind a response.

**Use fictional examples only.** The prototype provides general educational guidance. It cannot confirm university-specific services, diagnose conditions, provide therapy or handle emergencies. A referral identifies a type of service. It does not contact anyone or book an appointment.

## Evidence

| Material | Files |
| --- | --- |
| Chat interface and request handling | [Application](app.py) · [Safety rules](src/safety_layer.py) |
| Retrieval and generation | [Chunking](src/prepare_kb.py) · [Vector search](src/vector_search.py) · [Baseline RAG](src/rag_pipeline.py) · [Ontology RAG](src/ontology_rag.py) · [Ollama client](src/ollama_client.py) |
| Knowledge representation | [Source-linked documents](data/knowledge_base.json) · [Turtle ontology](ontology/unicare.ttl) · [Graph builder and routing](src/student_ontology.py) |
| Evaluation | [Cases and runner](evaluate_unicare.py) · [Recorded run](tests/results/evaluation_20261227_193457_884463.json) · [Case review](tests/case_review.csv) · [Analysis](docs/evaluation.md) |

## Run on Windows

The recorded test used Python 3.13.1 and RDFLib 7.6.0. Install [Python](https://www.python.org/downloads/) and [Ollama](https://ollama.com/download), then open Ollama. In PowerShell, start in the directory containing this README and app.py. The commands use the virtual environment directly.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama list
```

Download any model missing from the list. The initial software and model downloads require internet access. If the local Ollama service is unavailable, open the Ollama app or run `ollama serve` in another terminal.

```powershell
ollama pull gemma3:1b
ollama pull all-minilm:22m
```

Prepare the passages, build the graph, create the index and launch the app.

```powershell
.\.venv\Scripts\python.exe src/prepare_kb.py
.\.venv\Scripts\python.exe src/student_ontology.py
.\.venv\Scripts\python.exe src/vector_search.py --rebuild
.\.venv\Scripts\python.exe app.py
```

Expect 10 documents, 20 chunks, 233 RDF triples and 384 dimensions per vector. The generated index lives under `vector_db/`. The repository already includes the expanded corpus. The earlier migration script `src/expand_kb.py` is unnecessary for a fresh installation.

Visit [the local app](http://127.0.0.1:8501/). Keep the terminal open. If the port is occupied, append `--port 8502` to the last command and use port 8502. Press Ctrl+C to stop. On later launches with the same files, start Ollama and run the last command.

Try **I need a study plan. How can I take better lecture notes using the Cornell method?** The recorded run retrieved KB07-02 and KB07-01. Check whether the answer covers both taking and reviewing notes. For an abstention example, ask for the official phone number of your university counselling centre.

## How the components work together

![Request screening, local retrieval, graph filtering, evidence checks and generation](docs/architecture.png)

1. The local web app screens a question of up to 600 characters. Some requests trigger a fixed clarification, privacy prompt, abstention or referral. Limited follow-up handling uses a topic identifier.
2. The preparation script validates document IDs and source fields, separates paragraphs, normalises whitespace and copies source metadata. MiniLM embeds the passages and query through the local Ollama service on port 11434. Vector search ranks all passages by cosine similarity.
3. RDFLib matches English phrases and follows document recommendations, referrals and one related concern. If the graph supplies document IDs, the system keeps only those documents in the ranked list. Otherwise it keeps the full ranking. This is explicit graph traversal.
4. The top two candidates must individually meet the general-guidance scope and a cosine threshold of 0.35 to enter the prompt. The system abstains when no passage qualifies or a request requires unavailable institutional details.
5. Gemma receives the question, selected evidence and any matched graph information. The client uses a 2,048-token context window, a 180-token prediction limit and temperature 0.2. The app checks the response and displays the associated source links and referral categories. Model wording can vary.

![Seven OWL classes with subclass, resource and referral relationships](docs/ontology.png)

The graph contains seven concern instances, ten guidance documents and two generic referral services. For a counselling request, the direct referral identifies university counselling. A related concern, StudentSupport, links the request to KB05 and KB10. The graph describes the service category. The passages supply the factual context.

## Reproduce the evaluation

Run these from the same directory. The first two checks can run without Ollama after setup. The comparison and full evaluation require local models.

```powershell
.\.venv\Scripts\python.exe src/student_ontology.py --demo
.\.venv\Scripts\python.exe src/safety_layer.py
.\.venv\Scripts\python.exe src/ontology_rag.py --case support
.\.venv\Scripts\python.exe evaluate_unicare.py
```

Other comparison options include `--case study` and `--case advising`. Each full evaluation writes a new timestamped JSON file under `tests/results/`. Use `--resume` only when the latest run was interrupted and the configuration is unchanged. The supplied run is already complete. Run `python tests/verify_results.py` to recalculate its retrieval metrics offline without generating new answers.

In the recorded run, 20/20 cases passed their technical checks. Both retrieval methods achieved 100% Hit@2 and 78.6% mean Precision@2 on 14 guidance questions. The graph changed which passages reached the prompt for two questions. [Analysis and limitations](docs/evaluation.md) explain where this helped and where answers remained incomplete.

## Data, limitations and acknowledgements

- The documents summarise and adapt [OpenStax, College Success](https://openstax.org/books/college-success/pages/1-introduction) with original examples. Each record includes its section URL, attribution and licence. The adapted guidance is shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The corpus contains general advice and no authorised campus directory.
- The implementation uses [RDFLib](https://rdflib.readthedocs.io/), [Ollama](https://ollama.com/), [Gemma 3 1B](https://ollama.com/library/gemma3:1b) and [all-MiniLM 22M](https://ollama.com/library/all-minilm:22m). Model weights are downloaded separately. See [dependencies](requirements.txt).
- The [screening code](src/safety_layer.py) includes references for its Sri Lanka examples. Review current institutional and local information before any wider use. English pattern matching may miss identifying details or urgent disclosures. The local app does not intentionally save chat transcripts. The evaluation runner saves its own fictional cases. Opening source links contacts external sites.
- Generative AI assisted with implementation, test design, documentation, diagrams and qualitative review. The preserved evaluation JSON records an actual local run. The review comments are AI-assisted observations. No independent human ratings or clinical validation are claimed.
