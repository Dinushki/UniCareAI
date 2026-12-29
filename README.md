# UniCare AI · Student support · v2.1

A local English-language coursework prototype for undergraduate students. It provides preliminary guidance and links to resources. Use fictional scenarios only. It cannot provide therapy, verify appointments or contact anyone.

## V2.1 evaluation evidence

[Two-run analysis and case review](docs/evidence-v2.1/review.md) · [Original evaluation exports](docs/evidence-v2.1) · [Ontology](ontology/unicare.ttl) · [Guidance documents](data/knowledge_base.json) · [Evaluation code](evaluate_unicare.py)

The same 20 fictional cases were run twice on 28 December 2026. Both runs passed 20 technical checks, including six routing checks. Retrieved passages were consistent across the runs, while wording and completeness varied. Both methods scored 78.6% precision@2. Among passages actually sent to Gemma, the proportion matching the labels was 22/28 for ordinary RAG and 24/25 for ontology RAG. These measures describe retrieval. Answer quality requires a separate review.

T07 is an example of why the display check matters. In Run 1 it detected internal instructions and substituted the guide passages. In Run 2 the model generated a direct answer. These checks are heuristic. Read the [paired observations](docs/evidence-v2.1/review.md) or open docs/evidence-v2.1/review.html locally for a side-by-side view. The assessment is AI-assisted. Human score columns remain blank.

After setup, use **Evaluate.bat** to repeat the local evaluation. It runs the offline tests first. New results go to tests/results. Outputs and latency can vary. The [earlier V2 files](docs/evidence-v2) include a T07 example used as an offline regression fixture and four separate comparison runs. Keep these files available to the tests.

## Windows quick start

1. Extract the entire project into a new folder such as Desktop/UniCareAI-v2.1. Keep the previous installation and results separate. Close the previous server with Ctrl+C.
2. Use Python 3.13 and open Ollama. Check the two model tags with `ollama list`. If needed, run `ollama pull all-minilm:22m` and `ollama pull gemma3:1b`. The models are outside this archive.
3. Double-click **Start.bat**. Setup creates a local virtual environment and installs the pinned packages on the first run. Internet access may be needed for setup. Keep the terminal open. Visit http://127.0.0.1:8501/ if the browser does not open. Stop the server with Ctrl+C.
4. Check for **Local AI ready**, ask a study question and expand **How this answer was made**. Check the source, scores, display method and graph path. The first model request can take longer while Ollama creates the index. **Guide mode** means the readiness check failed. Open Ollama, confirm model tags and refresh. An offline guide response cannot demonstrate model integration.
5. Optional local account. Click **Guest → Create a local profile**. Use an invented alias like RiverFern and a unique demo passphrase of 12–128 characters. Save a guide, choose a profile avatar or pause motion. Never reuse a university password. Sign out after use. No email or account recovery service exists.

## Manual PowerShell alternative

Open the terminal in this directory. Activation is unnecessary.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/prepare_kb.py
.\.venv\Scripts\python.exe src/student_ontology.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe app.py
```

If the default port is busy, stop the old server or run the final command with `--port 8502`. After editing guides, rebuild chunks, ontology and index. See [Evidence guide](docs/EVIDENCE.md).

## What changed

- A responsive chat interface with a painted landscape, animated birds, light and water, motion controls and a one-minute breathing timer. The timer is optional and has no validated therapeutic outcome.
- Guest use, optional local profiles, saved guides, guide search, up to six current-tab chats, privacy masking and quick access to urgent information.
- Separate KDU information cards and source links. These use explicit KDU queries and rules. They are excluded from the general vector index.
- A FinancialSupport concept, more routing phrases and task tags for each paragraph. Funding and tutoring share one guide but use different evidence. The application checks repeated advice and selected omissions. The explanation identifies when a guide excerpt replaces a generated response.
- A model-free guide fallback, separate test suite and human-review export. The archived results under docs/evidence-v2 belong to V2.

## Architecture

![Online workflow](docs/architecture.png)

The Python server accepts loopback requests. The screening layer first handles risk, privacy, professional referrals, missing details, ambiguous prompts and public KDU cards. For general guidance, the app embeds the question with all-minilm:22m, computes cosine similarity and follows the ontology in [unicare.ttl](ontology/unicare.ttl) using RDFLib. Phrase matching finds candidate concerns. Direct links or one related concern select guides. If no document route matches, the full collection is available. The ontology branch can narrow evidence further by paragraph task. Up to two passages with cosine at least 0.35 can enter the prompt. The threshold is a design choice and needs calibration. Similarity is not a probability of correctness.

The local Gemma 3 1B model receives JSON evidence plus graph information for recognised concerns. The generator uses a 2048-token context, a maximum of 180 generated tokens and temperature 0.2. Code checks output and adds source links. New wording, multilingual questions and mixed needs can still cause incorrect routes. For recovery when a model call fails, the offline path looks up an ontology-matched guide and uses word overlap. This path has no vector score and does not count as a model run.

![Selected ontology paths](docs/ontology.png)

The ontology diagram shows selected possible routes. There are seven classes, six object properties, six datatype properties, eight concern instances, ten guidance documents and two generic referral categories. These paths use graph traversal and explicit rules. The project does not run a general OWL reasoner.

## Data handling and limits

- Only the previous topic may accompany a short follow-up. A new chat resets context. **Clear**, refresh or changing accounts removes chats from this tab. Messages reach the local Python process. Permitted queries can reach the local Ollama service. Privacy rules can miss personal details. No transcripts are intentionally written by this chat application. Browser, operating-system and model logs have not been audited.
- Profile aliases, avatars, preferences and saved guide IDs are stored in SQLite under `%USERPROFILE%\.unicare_ai\profiles.sqlite3`. Saved guides may reveal interests. The database is not encrypted. Passwords are stored as salted scrypt digests. Session tokens are in memory with a 30-minute account inactivity timeout. A timeout does not clear the visible tab. Do not share a browser profile. Delete the fictional profile through the account panel. Never include databases or real messages in coursework.
- Local demonstration only. Do not expose this HTTP server publicly. Screening is rule based. Referrals indicate service categories. Recheck official information before any wider use. Opening source links contacts third parties.
- The web app is the integrated entry point. Individual model and comparison scripts are for controlled fictional tests and do not offer the full set of chat safeguards.

## Sources and acknowledgement

The ten general guides adapt [OpenStax College Success](https://openstax.org/books/college-success/pages/1-introduction) with short examples. See [per-guide attribution](data/knowledge_base.json) and [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The two separate [institutional summaries](data/campus.json) refer to [KDU facilities for students](https://kdu.ac.lk/facilities-for-students/). These are public summaries and no institutional endorsement is claimed. Confirm permitted coursework sources with the module guidance.

The safety layer references [NIMH](https://nimh.health.gov.lk/), [1990 Suwa Seriya](https://www.1990.lk/faq/) and [WHO](https://www.who.int/news-room/questions-and-answers/item/suicide). See [RDFLib](https://rdflib.readthedocs.io/), [pyparsing](https://pypi.org/project/pyparsing/), [Ollama](https://ollama.com/), [Gemma 3](https://ollama.com/library/gemma3:1b), [MiniLM](https://ollama.com/library/all-minilm:22m) and [Graphviz](https://graphviz.org/).

Generative AI assisted substantially with code, tests, documentation, diagrams and the background illustration. Review, adapt and explain the work yourself. Follow institutional AI-use and acknowledgement rules. Test results must come from the actual release being described.
