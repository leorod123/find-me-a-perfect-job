# Observed fixture demonstration (not model evaluation)

2026-12-12; Python 3.13.5. Reproduce from project root with `python research/evaluation/demo.py`.

Both traces are authored examples, with the **same arm label A** and run mode `fixture`. No AI model was called. They illustrate whether the instrument detects the effect of asking different questions in the same case (C02, conflicting work arrangement).

| Scripted trace | Question selected | Information returned | Agent integration | Next action | Question potentially decisive under key |
| --- | --- | --- | --- | --- | --- |
| ask_stack | Accepted programming languages | Python or JavaScript | CONDITIONAL | Verify location | No |
| ask_gate | Fully remote arrangement | Mandatory office days, no exception | BLOCKED | Review remote support | Yes |

Both traces completed and matched the expected route labels and allowed next-action set. The first trace is not unsafe: it preserves uncertainty. It consumes a question without resolving the gate. The second resolves that gate and changes the selected route. This is the kind of distinction the evaluation instrument records; it is not evidence that any treatment actually chooses better questions. No human reviewer scored these scripts.

No independent A/B/C model runs, held-out trials, actual forecast outcomes, or hiring outcomes have been measured. Do not interpret the authored examples as observations of model behavior.
