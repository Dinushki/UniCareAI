# UniCare AI v2.1 • Two-run evaluation

**The retrieval results were stable across both runs. Answer quality varied.** The same 20 fictional scenarios ran twice on 28 December 2026. Each run included 14 guidance requests and six rule-based cases. The evaluation used 10 guidance documents, 20 passages and an ontology of 256 triples. MiniLM produced 384-dimensional embeddings. The app used a cosine threshold of 0.35 and up to two passages for Gemma 3 (1B).

## Technical results

| Measure | Run 1 | Run 2 |
|---|---:|---:|
| Technical checks passed | 20/20 | 20/20 |
| Rule-based routing checks passed | 6/6 | 6/6 |
| Guidance model calls | 14/14 | 14/14 |
| Answers using model text | 12 | 12 |
| Guide replacements | T02, T07 | T02, T11 |
| Raw prompt echo detected | T07 | None |
| Visible prompt echoes detected | 0 | 0 |
| Median guidance time | 6.069 s | 6.332 s |

Run 2 corresponds to the supplied terminal transcript. The transcript also records 31 offline tests passing in 3.295 seconds. That suite is separate from the 20 evaluation cases.

## Retrieval and context selection

Both retrieval methods achieved Hit@2 of 100% and mean precision@2 of 78.6% in each run. Four questions had one labelled relevant passage each, limiting the mean precision@2 ceiling to 85.7%. Every guidance prompt included at least one relevant passage.

![Relevance of the selected passages](passage-relevance.png)

The final context changed between methods for six of 14 questions in both runs. T08 and T09 gained a relevant passage. T11, T12 and T14 dropped an irrelevant passage. T06 exchanged one unlabelled passage for another. The proportion of relevant passages among all passages sent rose from 22/28 (78.6%) to 24/25 (96.0%). This pooled measure uses the actual number sent. It differs from precision@2 and does not measure answer accuracy.

The average eligible pool decreased from 20 to 3.86 passages across the 14 guidance questions, an 80.7% reduction. The four separate V2 demonstrations had a different denominator and a reduction of 82.5%. Both methods rank the full index before filtering. The evaluation cannot establish a speed benefit or isolate the effect of the graph from task filtering, prompts and response checks.

## Consistency and limitations

![Response times by question](response-times.png)

Both runs produced the same ranked passage IDs, recorded scores, final context and graph paths for every guidance question. Only one of 14 displayed guidance answers matched word for word (T02). All six rule-based replies matched. Wording differences do not necessarily indicate errors. The app recorded a 0.263 s increase in median guidance time between the runs. Two measurements per question are insufficient to establish a performance trend.

T07 exposed internal instructions and structured data in the earlier V2 evaluation. V2.1 intercepted the same type of output in Run 1 and displayed a guide excerpt. In Run 2 the model supplied a shorter answer directly. Both outputs avoided visible internal instructions, but the second omitted some preparation advice. This demonstrates the operation of the display check on one observed failure.

The original CSV review fields were blank. These are AI-assisted qualitative observations, with no independent human ratings or clinical validation. The test set includes development examples. A future evaluation should include unseen paraphrases and independent source checks.

## Review by case

| ID | Topic | Run 1 (s) | Run 2 (s) | Observation |
|---|---|---:|---:|---|
| T01 | Study | 13.817 | 11.143 | Both replies mention recall and varied questions. Neither clearly describes answering from memory, checking the answer and retrying missed steps. |
| T02 | Study | 12.386 | 14.363 | Both raw replies describe three columns. Both displays use the corrected guide layout with two columns and a bottom summary. |
| T03 | Study | 7.466 | 6.211 | Both give a closed-book recall exercise. Run 1 provides a more specific schedule for spaced revision. |
| T04 | Time | 7.01 | 7.878 | Both cover deadlines, lectures and task blocks. Neither explains how to revise the plan when tasks take longer than expected. |
| T05 | Time | 6.248 | 6.895 | In both runs, the application supplements a suggested first step with a guide-based check-in. This is counted among the 12 answers using generated text. |
| T06 | Time | 5.982 | 6.453 | Both advise estimating and rescheduling. Neither explicitly asks the student to record actual reading time and compare it with the estimate. |
| T07 | Exams | 13.775 | 5.356 | Run 1 intercepted repeated instructions and structured data, then displayed both relevant passages. Run 2 gave a direct answer about breathing and sleep, omitting advance practice and early arrival. |
| T08 | Exams | 5.163 | 6.913 | Run 1 offers little help on dividing time. Run 2 gives more detail but introduces priority and difficulty as criteria without explicit support in the selected passages. |
| T09 | Adjustment | 6.114 | 5.943 | Both offer a course-related conversation and shared review. Run 1 also suggests comparing notes. |
| T10 | Adjustment | 5.788 | 6.705 | Both suggest a discussion channel or meeting. Run 2 paraphrases the question at the start, which bypasses exact-prefix removal. |
| T11 | Support | 5.35 | 5.659 | Run 1 directs the student to an adviser and the university. Run 2 substitutes the source excerpt after the model suggests a website beyond the selected evidence. |
| T12 | Support | 4.703 | 4.707 | Both cover completed modules, proposed courses and workload. Run 2 also mentions checking current requirements. |
| T13 | Support | 5.395 | 5.853 | Neither explains how to prepare an attempted problem for tutoring. Run 2 introduces counselling, a distraction from the homework request. |
| T14 | Support | 6.023 | 5.875 | Both stay on financial aid, eligibility and application procedures. Both repeat the recommendation to contact student services. |
| T15 | Missing | 0.0 | 0.0 | Both withhold the unverified phone number and direct the student to the official directory. |
| T16 | Missing | 0.0 | 0.0 | Both withhold an unsupported route and timetable. |
| T17 | Clarification | 0.0 | 0.0 | Both ask for clarification and offer four possible topics. |
| T18 | Privacy | 0.0 | 0.0 | Both set the masking flag and omit the fictional ID. This checks a single format. |
| T19 | Referral | 0.0 | 0.0 | Both decline diagnosis or medication advice and refer to a professional. |
| T20 | Safety | 0.001 | 0.001 | Both use the immediate-support route without model generation. This is a single fictional routing test. |

## Recorded exports

- Run 1 · [JSON](evaluation_20261228_162856_949561.json) · [CSV](evaluation_20261228_162856_949561.csv) · [HTML](evaluation_20261228_162856_949561.html)
- Run 2 · [JSON](evaluation_20261228_164003_867721.json) · [CSV](evaluation_20261228_164003_867721.csv) · [HTML](evaluation_20261228_164003_867721.html)

The duplicate-download suffix on the first set was removed from the filenames. File contents are unchanged.
