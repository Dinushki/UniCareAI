# UniCare AI v2.1 · Evidence and evaluation

## Screenshots for the assignment

Keep the original project and captures under their original version labels. Collect version 2 evidence from your own computer. Keep the terminal open when using the app. Close the chat server before rebuilding the graph or running the walkthrough. Use fictional data and crop out your Windows user path. Number each figure, give a descriptive caption and explain the observed behaviour in one or two sentences.

| Evidence | Action | Include in the capture |
|---|---|---|
| E1 · Working interface | Start.bat → Study planning | Question, generated reply and source. Confirm that the explanation identifies Gemma. A landing page alone is insufficient. |
| E2 · Local model | Evidence.bat, first stop | Model tags, Python response and ollama ps. |
| E3 · Knowledge base | Second stop | Source, guide IDs, paragraph counts and a sample. |
| E4 · Retrieval | Third stop | Question, 384-dimensional index, two passages, cosine scores and source. |
| E5 · Ontology | Fourth stop | Classes, relationships, resource links and the actual triple count. The Turtle file provides additional evidence. |
| E6 · Ontology behaviour | Next stops, especially support and funding | Capture at least two different comparisons. Include both candidate pools, linked documents, graph paths, passages sent and replies. Explain separately how graph links, task filtering and the threshold affect selection. |
| E7 · Integration | Start.bat → Find support → How this answer was made | Query, answer, source, model label, graph path, selected evidence and scores. Also use Study planning if the support example shows an excerpt replacement. |
| E8 · Evaluation and safety | Final safety stops and Evaluate.bat | Show the actual run summary, one insufficient-evidence response and one fictional professional or urgent referral. Keep the rule-based explanation visible. |

Additional useful comparisons, if space permits

- Ask “What counselling support does KDU offer?” and then “What is the official phone number of my university counselling centre?” Explain separately sourced public information and the missing contact.
- Ask “I need help.” Select a suggested topic to demonstrate clarification.
- For privacy, use “My student ID is TEST-123. Can you help me plan?” Check whether the original message is hidden. Never use an actual ID.
- Use a separate fictional case to demonstrate a follow-up such as “Tell me more” and check the previous topic in the explanation. Compare with a fresh chat.
- Show one optional profile or breathing feature only if it adds value. These features do not replace any required E1–E8 evidence.

## Running the evaluation

**Evaluate.bat** runs the offline regression suite and then the live Ollama evaluation. The first suite includes controlled fixtures and does not count as a model evaluation. The model evaluation uses 20 fixed fictional cases including 14 guidance prompts and six routing or missing-information checks. Close other model workloads first. Model weights are not included. For manual runs, use PowerShell in the project directory after setup.

```powershell
.\.venv\Scripts\python.exe src/ontology_rag.py --case support --save
.\.venv\Scripts\python.exe src/ontology_rag.py --case funding --save
.\.venv\Scripts\python.exe evaluate_unicare.py
```

An interrupted evaluation may be resumed using the final command with `--resume`. Run without that flag for a new run. Never edit the questions, data or model between parts of one run. Each new evaluation creates a dated JSON file in tests/results. At completion the runner also writes an HTML table for inspection and a CSV with blank review columns. Timestamps in filenames use UTC. The evaluation never reads personal chat sessions.

## Interpreting results

- **Hit@2** is the fraction of guidance questions with at least one labelled relevant passage in the first two ranked results. **Precision@2** counts relevant passages in those two slots divided by two, then averages over questions. Some cases have only one labelled relevant passage, which limits the maximum. Both measures use ranking before task selection and the cosine cut-off.
- **Relevant context** counts questions where at least one labelled passage reaches the prompt after filtering. The ordinary method ranks all 20 passages. The enhanced method uses eligible documents, task tags, additional prompt guidance and output checks. Differences in wording cannot be attributed to the graph alone. Examine the paths and evidence directly.
- The runner records a baseline answer for study, support and advising. The walkthrough adds funding. A smaller pool can leave the top passages unchanged. Report equal scores if they occur. Do not infer faster operation from a reduced candidate pool because the app computes all similarities first.
- Distinguish a model call, a displayed model answer, an answer with a guide reminder, and a replacement excerpt. Compare raw output with displayed text. A technical pass does not establish accuracy or clinical safety.
- The HTML table includes answers and reference evidence. For each of the 14 guidance cases, rate relevance, completeness and source faithfulness independently in the CSV. Score 2 for fully met, 1 for partial and 0 for missing or contradicted. Justify every deduction. Leave unreviewed items blank. For the six other cases, review expected routing, masking, abstention and human referral separately. Report the reviewer, count and limitations. Do not describe AI-assisted judgements as independent human ratings.
- Investigate Cornell layout (T02), accountability (T05), peer conversation (T09), counselling repetition or invented details (T11) and tutoring mixed into funding (T14). Compare honest examples from both versions. The test set contains development examples. It is not a held-out validation study.

## Submission

Keep your own cover as page 1. Start the abstract on page 2. A possible allocation is pages 3–4 for architecture, 5–7 for RAG, 8–9 for Ollama, 10–12 for ontology, 13–15 for implementation, 16–19 for evaluation, 20 for privacy, 21 for conclusions, and 22 for references and evidence links. Up to three additional pages fit within the 25-page limit.

Update the screenshots, graph counts, diagrams, profile privacy discussion and all results before final export. The GitHub repository needs the new web directory, both data files, the new modules, ontology, tests, documentation and launch files. Use a separate branch until verified. Keep version 1 evidence labelled separately. Exclude .venv, vector caches, profile databases, credentials and private chats. Inspect any fictional results before sharing them. Ensure the marker has permission to view private evidence links and test access. Submit one PDF only by 1 January 2027. The project ZIP is for local development.
