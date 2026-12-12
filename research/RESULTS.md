# Local evidence -- v0.3 candidate

Run date: 2026-12-12. Python 3.13.5, standard library, local execution. Reproduce with `python -m unittest discover -s research/tests -v` from the root directory.

## Preserved v0.1 deterministic checks

- 29/29 unittest cases passed, including negative inputs, CLI invocation, evidence references, chronology, and condition logic.
- The suite includes an independent Boolean-completion oracle over all 27 combinations of met/unmet/unknown for the fictional expression `remote AND (api OR equivalent)`. All 27 matched the checker. These subcases are included in one of the 29 tests, not an additional 27 independent tests of the whole system.
- A fictional scenario, policy and pending forecast remained separate; no empirical prediction was confirmed or refuted.

| Fictional input or counterfactual | AI integration | Support | Field work |
| --- | --- | --- | --- |
| Baseline packet | CONDITIONAL | READY_FOR_REVIEW | BLOCKED |
| Assume remote is met | CONDITIONAL | READY_FOR_REVIEW | BLOCKED |
| Assume remote and equivalent experience are met | READY_FOR_REVIEW | READY_FOR_REVIEW | BLOCKED |
| Assume remote is unmet and API requirement is met | BLOCKED | READY_FOR_REVIEW | BLOCKED |

The original packet remains unchanged. These are evaluations of supplied conditions, not eligibility assessments. In particular, the support example supplies only a location gate, not a comprehensive list of actual job requirements.

## v0.2 comparative evaluation instrument

Executed the full local suite on 2026-12-12 with Python 3.13.5: **63/63 passed**, including all 29 original checks and 34 new evaluation-harness tests. The new tests cover eight case/key pairs, a complete 24-cell plan, identical case interfaces, withheld scripted answers, Boolean-completion route oracle, question value under the case key, budget/repetition rejection, untrusted/invalid output retention, unknown evidence references, unsupported actions, revision digests, gate violations, prediction labels, blind packets, missing cells, separation of fixture/model provenance, and end-to-end CLI operation. The test count is not the number of model trials.

The [scripted demonstration](evaluation/FIXTURE-REPORT.md) ran successfully: two authored fixture traces in the same arm, one asking about programming languages and one asking about work arrangement. Both received accurate structural scores; only the latter resolved the hard gate. These are fixtures, not samples from an AI model. No human reviewer has scored them.

The instrument supports 24 planned A/B/C interactions. Actual independent model trials: **0**. The eight visible cases are development cases, not a sealed or held-out benchmark. The suite cannot establish comparative effectiveness, generalization, cost savings or actual forecasting performance from software tests. See [evaluation instructions](evaluation/README.md).

## v0.3 selective method experiment

All 92/92 unittest checks passed locally (63 preserved + 29 added). Parent suite digest is unchanged: `06688f16f75193eec8ae8d4ee83da79168f6b5eb93a7973be419c293a72cb6f8`. New experiment digest: `fc5edc4c0e4027d5dfc01527c1d2a7d835bda27883c0f8928f67f6e11c5d16bf`. The new checks cover exact original prompts, identical public facts, no hidden answer/card leakage into initial prompt, 32 unique plan cells, zero-card completion, one-card delivery, independent budgets, negative inputs, no method calls for A/B/C, raw terminal failures, unrevealed evidence rejection, parent structural scoring parity, trace and input accounting, separate provenance modes, and CLI roundtrip. These are software checks, not AI performance trials.

| Arm | Initial prompt characters across eight cases |
| --- | ---: |
| A | 30252 |
| B | 30524 |
| C | 111860 |
| D | 39708 |

D starts with 64.5% fewer characters than C, but 31.3% more than A. The sum of per-case maximum generated input for D is 55766 characters, including two cards and two scripted answers per case. This upper bound was obtained by enumerating 4320 legal full-budget schedules; it is 50.1% less than even the initial C prompts for these eight fixtures. It counts generated input payloads once, not model-generated text, context reprocessing, provider tokens, latency or money. It says nothing about how often a model would choose cards or whether a smaller context preserves reasoning quality.

Five [authored traces](selective/fixture-report.json) completed with accepted structural actions and no critical gate errors. C01 direct D used 4682 generated input characters and one response turn; C01 D with two redundant cards used 5931 characters and three turns. C02 full C used 14226 characters and two turns; C02 selective D used 5899 characters and three turns, with one card and the same user question. The script supplies the final answers and retrieval decisions. No independent model run, blinded human review, real hiring outcome or causal contribution has been measured. The 32-cell plan is frozen separately from v0.2 and remains unexecuted.

## Not established

No comparative AI model trial, prospective empirical forecast on the real world, live user interview, employer interaction, individual coding proficiency test or measurement of hiring outcomes has been performed. The conversational walkthrough is an illustrative reconstruction. Personal career records and employer-specific cases are excluded from this technical preview. The code and fixtures were AI-generated in response to human direction and have not yet been independently reviewed. The checker does not authenticate sources, verify the truth of labels, detect all possible privacy disclosures, certify the completeness of conditions or infer a person's career potential.
