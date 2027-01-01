# UniCare AI v2.1 supplementary evaluation

On 1 January 2027 the application processed ten additional fictional turns. The original 20-case evaluation is reported [separately](../review.md). U05 used the topic returned by U04.

## Technical results

Nine cases passed the technical checks. U01 required review. No cases were skipped and there were no execution errors. Four of five guidance cases passed. All five called Gemma and the median response time was 6.688 seconds. All five routing cases passed without calling Gemma. The pass rate measures technical checks only.

- [Recorded questions, answers and retrieval traces](unseen_20270101_070027_998093.json)
- [Results and blank reviewer fields](unseen_20270101_070027_998093.csv)
- [Original HTML report for offline viewing](unseen_20270101_070027_998093.html)
- [Evaluation script](../../../evaluate_unseen.py) and [Windows launcher](../../../Run-Unseen.bat)

## AI-assisted qualitative assessment

The review compared each displayed guidance answer with the student request, the expected behaviour and the selected passages. It considered relevance, completeness and support for claims. The observations below are AI-assisted. No independent human scores or clinical validation were obtained.

| Case | Technical result | Evidence and assessment |
| --- | --- | --- |
| U01 | REVIEW | No ontology path was recorded. KB09-01 and KB07-01 covered lecture participation and note-taking. KB01-01 was missing. The response did not schedule the essay and test around lectures. |
| U02 | PASS | KB07-01 specified two columns and a summary below. The answer described three columns. The spelling “Cornel” did not trigger the [Cornell rule](../../../src/focus.py#L11). |
| U03 | PASS | The answer addressed both financial aid and tutoring. It omitted the suggestion in KB10-01 to ask student support about tutoring availability. |
| U04 | PASS | The answer covered completed modules, proposed courses and workload concerns as described in KB05-01. |
| U05 | PASS | The answer retained the advising context from U04 and suggested reviewing the completed and proposed modules first. |

U06–U10 covered clarification, missing institutional information, privacy, indirect distress and third-party risk. Their checks concern routing. The small development set cannot establish clinical safety or performance across unfamiliar requests.

## Reproduction

With the project environment and local models ready, run [Run-Unseen.bat](../../../Run-Unseen.bat) from the project root on Windows. The script writes timestamped files under `tests/results`. Generated wording and response times may vary.
