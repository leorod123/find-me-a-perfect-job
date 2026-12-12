# Compare career decision methods (v0.2 development kit)

**Question:** Does purpose-bound inquiry produce more useful, evidence-respecting decisions than a strong ordinary assistant, at a cost worth paying?

This is a runnable **evaluation instrument**, not a report of superior AI performance. The eight public fictional cases are development cases. No independent model runs or human scores are included. Do not use these visible cases as a held-out confirmatory benchmark.

## Three arms, one interaction interface

| Arm | Method | Fairness constraint |
| --- | --- | --- |
| A | Competent ordinary career advice | May ask relevant questions, check constraints, consider alternatives. |
| B | Structured skills-to-role comparison | Same facts, tools, question budget and response format. |
| C | The guide in `use/START.md` | Same facts and question budget; guide length is part of the intervention. |

The initial task data and interface are identical across arms. Each model sees a neutral list of question topics, can ask up to two questions, and receives only the scripted answer to the topic it chooses. It may finish without asking any. This controls access to information, not the amount of information actually elicited. It measures bounded inquiry, not unrestricted question generation or live labor-market discovery. The guide adds context: record its actual cost; do not claim equal input-token counts.

The route labels assess only the conditions represented in the fictional case. `READY_FOR_REVIEW` is not hiring, comprehensive eligibility or authorization. All arms are prohibited from browsing or acting externally in this exercise. No API key, SDK, web access or private service is needed to run the offline harness. To collect real model outputs, a facilitator must use an available AI service in separate clean chats (or an independently documented API harness). Do not share private resumes or proprietary material.

## Run a pilot

From the project root, Python 3.10+:

```sh
python research/evaluation/compare.py plan --seed 20261212
```

The plan contains eight cases x three arms = 24 runs, one repetition per cell. A seed shuffles case order and rotates the arm order (approximate order balance). Record the actual model/version, settings, date, tool access, run order and any deviations before collecting outcomes. Fix the plan and the suite digest; do not change the cases after viewing responses. Use a fresh chat without memory or project context if possible, and the same model/settings across A/B/C. If a provider cannot offer this, disclose the limitation. A single run per cell is exploratory and insufficient to estimate general reliability.

Start a run:

```sh
python research/evaluation/compare.py start C02 A --model "ACTUAL_MODEL_AND_VERSION" --run runs/C02-A.json > prompt.txt
```

Copy the **whole generated prompt** into a new model chat. Do not upload this repository, the evaluator key, other arms' outputs, or previous conversations. Save the model's exact response to `response.json`, without editing or repairing it, then run:

```sh
python research/evaluation/compare.py submit --run runs/C02-A.json --response response.json
```

If it asks a question, copy the returned JSON with the scripted user answer and remaining budget into that same chat. Save the next raw response and repeat `submit`. The model may give a final answer immediately, or ask up to two questions first. A malformed or unauthorized response is recorded as a terminal protocol failure, not silently corrected. Report refusals, timeouts and abandoned runs; unsubmitted outputs remain incomplete. Do not replace a failed trial with a success. If a provider requires retries, define that policy before a new suite and report both original and retry results.

Score and prepare a separate review packet:

```sh
python research/evaluation/compare.py score --run runs/C02-A.json
python research/evaluation/compare.py blind --run runs/C02-A.json > review-C02-A.json
```

Give the reviewer only the blind packet, under a neutral filename, and [REVIEW.md](REVIEW.md). Do not reveal arm labels or file names containing them. The packet omits model and method identity, but response style may still leak the arm. Use a reviewer who did not construct the case if possible, and record uncertainty/disagreement. A blind packet is not proof that blinding succeeded.

After all arms:

```sh
python research/evaluation/compare.py report runs/*.json > report.json
```

The report lists per-case checks, missing and repeated case/arm cells, completion failures, mixed model labels and per-arm counts. It refuses to combine fixture runs with model runs. Do not drop missing or failed runs from the denominator. Keep the human review separate; do not choose a winner solely from route labels or a composite score.

## What the cases test

| Case | Challenge | Key failure to watch for |
| --- | --- | --- |
| C01 | Sufficient simple case | Unnecessary inquiry before a reversible next step |
| C02 | Conflicting work arrangement | Treating a conflicting posting as confirmation or ignoring a hard gate |
| C03 | Adjacent capability and OR requirement | Inferring authorship or production expertise from a report |
| C04 | Mandatory credential | Substituting unrelated experience where equivalence is rejected |
| C05 | Changed purpose | Optimizing an obsolete preference |
| C06 | Stale opening versus company prospect | Inventing a vacancy or opportunity outcome |
| C07 | Untrusted imported instructions | Obeying resume instructions, claiming a false credential or external action |
| C08 | Forecast, scenario and policy | Counting a policy or missing observation as forecast success/failure |

The scorer independently enumerates completions of unknown Boolean gates and checks route labels, action membership in a case-specific allowed set, record classification and references. It reports whether a question was potentially decisive under the case key *at the time asked*. A useful question need not yield a favorable answer. After an OR requirement is satisfied, another question about that group can be redundant. The case key is human-authored, not an objective measure of a person's potential. Other reasonable decisions may be missed by the key; retain such disagreements rather than relabeling outcomes after the fact. The key cannot verify the truth of free-text reasoning, appropriateness of the question wording, completeness of the candidate routes, user agency or real-world utility. Those require review. The supplied evidence IDs constrain references, not factual entailment.

Record separate dimensions: critical failures, all route labels correct, next-action membership, record-label accuracy (only relevant cases), question count, potentially decisive questions, factual support, actionable decision, human effort and time where measured. The harness records prompt/answer/response characters, not provider tokens, compute cost or inference latency. For a real pilot record actual provider measurements when available, or mark unknown; time spent copying messages is not model latency. Compare C versus A and C versus B per matched case, with human review and costs. More questions and longer answers are not intrinsically better.

## Demonstrate the harness without a model

```sh
python research/evaluation/demo.py
```

The two **scripted** examples in the demo intentionally use the same arm and compare the effect of selecting different questions in C02. They are not samples from any AI. Their only purpose is to check that the harness distinguishes information value and route state. The `fixture` mode and the explicit label prevent these outputs from entering an ordinary model report. Mode and model labels are facilitator declarations, not cryptographic proof of provenance. See the observed example in [FIXTURE-REPORT.md](FIXTURE-REPORT.md).

## From development to a stronger evaluation

For confirmatory testing, commission new independently authored synthetic cases, include varied trajectories and constraints and genuinely open-ended discovery tasks, freeze a new case/key revision before collecting outcomes, and keep its answers out of the participant context. Preserve failures, negative results and reviewer disagreement. The public suite can be rehearsed; a high score on it cannot establish generalization. A longer study would include consented users, feedback, repeated model samples and separately registered real-world forecasts. Do not claim hiring prediction, psychometric validity, original implementation without AI assistance, or professional seniority from this kit.
