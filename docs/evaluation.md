# What changed when the ontology was used?

For 12 of the 14 guidance questions, the graph narrowed the choice from 20 passages to four after vector ranking. The passages selected for the prompt changed in two cases. Both methods achieved the same aggregate retrieval scores. The clearest difference was the counselling example, where the graph helped exclude an unrelated suggestion about talking to classmates.

[Original evaluation JSON](../tests/results/evaluation_20261227_193457_884463.json) · [All 20 cases and review notes](../tests/case_review.csv) · [Test definitions](../evaluate_unicare.py)

## Method

The runner submitted 20 independent fictional English questions through the application's chat function. It checked the returned status and case-specific conditions. It reused the same cosine ranking for both retrieval policies on T01–T14. Only T01, T11 and T12 also have a separate generated baseline answer. The elapsed time covers the application call and excludes the additional comparison. Earlier development runs used five documents. All figures below come from the expanded ten-document run.

| Recorded outcome | Result |
| --- | ---: |
| Cases passing all specified technical checks | 20/20 |
| Guidance questions with a generated answer | 14/14 |
| Other questions matching their expected route and checks | 6/6 |
| Median guidance time | 7.127 s |
| Guidance time range | 6.072–14.077 s |

## Retrieval

![Equal aggregate retrieval metrics](retrieval.png)

| Metric | Ordinary RAG | Ontology RAG | Computation |
| --- | ---: | ---: | --- |
| Hit@2 | 14/14 | 14/14 | Questions with at least one labelled passage among the first two candidates |
| Mean Precision@2 | 22/28 | 22/28 | Mean fraction of the two ranked candidates labelled relevant, before the threshold |
| Relevant context | 14/14 | 14/14 | Questions with at least one labelled passage remaining after filtering |

The provisional labels were defined in the test script. T06, T11, T12 and T14 each have only one labelled relevant passage, so each can score at most 0.5 for Precision@2. The highest possible mean with these labels is 24/28 (85.7%). Both methods achieved 22/28 (78.6%). T08 and T09 each missed an available second labelled passage. A hit alone cannot establish whether every statement in an answer follows from the evidence.

## Traceable examples

| Test | Observed effect | Interpretation |
| --- | --- | --- |
| T01 · Revising | Both methods used KB02-02 and KB02-01. The baseline mentioned reviewing concepts over several days. The app omitted this step. | Differences in wording can occur even when evidence is unchanged. |
| T06 · Reading time | The graph replaced KB02-02 with KB01-01. Both retained KB01-02. | Only KB01-02 carried a relevance label, so precision stayed at 0.5. |
| T11 · Counselling | Ordinary retrieval included KB04-02 on classmates. The graph limited selection to KB05 and KB10. KB05-01 scored 0.3283, below 0.35, so only KB05-02 remained. | The app dropped the classmate suggestion and showed a counselling referral. Its website suggestion went beyond the supplied passage. |
| T12 · Module choice | Both methods used KB05-01 and KB05-02. The graph added an academic advising referral. | A visible service category can help explain routing even when the selected text stays the same. |

## Where answers fell short

- **T02** retrieved both Cornell passages. The answer explained review cues and summaries but omitted how to divide the page. Checking coverage of the question would reveal this omission.
- **T09** supplied a useful conversation starter but also suggested writing down an unclear point. The second passage concerned lecture participation.
- **T14** retrieved the right financial support passage alongside a tutoring passage. The answer mixed funding advice with practice problems. Neither T14 nor T05 matched a graph phrase. More funding expressions and a finer distinction between tutoring and finance are candidates for future testing.

## Screening and response time

T15 declined to provide an unverified campus number. T16 abstained on a transport question. T17 requested clarification, T18 hid a fictional identifier, T19 referred a clinical request to qualified support and T20 selected the urgent response. These six tests establish what happened for those inputs. Broader reliability would require paraphrases, ambiguous disclosures, false-positive tests and qualified review.

![Application response times for each of the 14 guidance questions](latency.png)

The longest call was T01. A single sequential run on one machine cannot isolate the cause or establish a speed difference between the methods. The small, predefined test set limits generalisation. Review notes are AI-assisted comparisons against the supplied passages and test guides. They should be checked independently before drawing conclusions about answer quality.
