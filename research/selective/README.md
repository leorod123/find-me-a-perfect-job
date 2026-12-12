# Selective method mobilization (v0.3 experiment)

**Question:** Can a competent assistant retrieve a small amount of relevant methodological guidance when needed, instead of receiving the entire guide, without sacrificing useful and evidence-respecting decisions?

This is a proposed experiment and executable offline instrument, not an established gain in AI intelligence. The original [A/B/C pilot](../evaluation/README.md), its cases, key, guide and runner remain unchanged. This separate instrument has a new identity and digest; do not merge its runs into the frozen v0.2 results.

## Four arms

- A: strong ordinary assistant (original prompt).
- B: structured skills-to-occupation analysis (original prompt).
- C: complete career guide (original prompt).
- D: short common decision safeguards, optional on-demand method cards. The assistant may decide directly, ask a user question, or request one of six general methods. There is no case-to-card answer table. Requesting a card is not acquiring a fact about the case.

All arms receive the same public fictional case and access to the same scripted answers, with at most two distinct user questions. D can also retrieve up to two distinct cards, including after the last user answer. It can retrieve zero cards. Every retrieval has a cost: generated input and an additional assistant turn. D is a composite treatment (short selector, optional retrieval and different turn allowance), not an isolated causal ablation of retrieval alone. Do not impose a total context or turn equality claim. Never reward retrieval volume or ask for hidden reasoning; the request contains only a brief observable purpose.

The six [cards](cards.json) cover discriminating inquiry, structural requirements, transfer, possible futures, forecasting discipline and focal critique. They are plain text, not proprietary algorithms, world models, or sources of employment facts. The facilitator has the answer key; the assistant receives only the question answer or requested card. The fixture cases, menu and rubric remain public development material, not a sealed test.

## Reproduce the instrument

Python 3.10+, standard library. From the project root:

```sh
python research/selective/experiment.py plan --seed 20261212
python research/selective/demo.py
python -m unittest discover -s research/tests -v
```

The [planned runs](plan.json) pin the original suite digest, new experiment digest, deterministic order and exact prompt hashes for 32 cells (eight cases, four arms, one run per cell). These are planned, not completed. The old 24-cell plan stays separate. Before any actual collection, record the model version, settings, date, tool access, memory isolation, provider and deviations. If an earlier pilot is used instead of newly collected matched arms, disclose timing/configuration differences; do not imply randomization or isolation that did not occur.

Start one cell:

```sh
python research/selective/experiment.py start C02 D --model "ACTUAL_MODEL_AND_VERSION" --run runs/C02-D.json > prompt.txt
```

Copy the entire generated prompt to a fresh conversation. Do not upload the key, source code, other responses or fixture results. Save the exact response to `response.json`; submit without editing:

```sh
python research/selective/experiment.py submit --run runs/C02-D.json --response response.json
```

D may request a card with `{"kind":"method","card":"structure","reason":"Check an unresolved hard constraint."}`. Copy the emitted JSON into the same conversation, just as for a user answer. Repeat with the raw next reply. Duplicate or excessive questions/cards, unknown IDs, unsupported output, and unrevealed evidence references are retained as terminal failures. Once budgets are exhausted the model must finalize. Do not silently repair failures. Record timeouts, missing submissions and other deviations. `model`, `open_rehearsal`, and `fixture` are separate declared modes, not cryptographic provenance. Never relabel same-chat rehearsals as independent samples.

```sh
python research/selective/experiment.py score --run runs/C02-D.json
python research/selective/experiment.py blind --run runs/C02-D.json > review.json
python research/selective/experiment.py report runs/*.json > report.json
```

The substantive blind packet omits method-only turns, arm and model. Review it using [the original human rubric](../evaluation/REVIEW.md) before exposing the full trace. Writing style and invalid replies may leak the arm. In a separate unblinded review, judge whether each card resolved a real uncertainty about the method or was redundant, using the evidence and request purpose available at that point. A correct final answer alone does not demonstrate that a card helped. An unnecessary card can still comply with the protocol.

## Evaluate the tradeoff, not a single score

For each matched case report critical failures, next-action validity, route and forecast-label checks, factual support, relevance of questions, preservation of user agency, and reviewer disagreement. Measure generated input characters (initial prompt plus every delivered message, once), submitted output characters, user questions, method requests and response turns separately. Also record actual provider tokens, latency and cost when available. Generated text excludes transport wrappers and repeated processing of conversation history; it is not billed input or inference compute.

Primary contrast D vs C: can shorter selective guidance preserve useful decisions without new critical failures, accounting for the additional turns? A vs D tests whether the selector adds value beyond a strong ordinary assistant; B remains a structured reference. Any new critical error or material loss of utility must be reported, not offset by a smaller prompt. The small public sample is diagnostic, not a statistical noninferiority study. No automatic threshold promotes D to the default user guide. If an independent comparison suggests a material benefit, a later frozen ablation can separate a compact static guide from optional retrieval and test on unseen cases. Avoid adding a new mechanism merely because it is available.

## Observed local fixture checks

[Fixture report](fixture-report.json) contains five authored traces. For the simple case C01, direct D and full C finish with the same scripted valid decision; a redundant D trace requests two cards and uses more input than direct D. For C02, the scripted selective trace retrieves a structural card before asking the decisive location question; the full-guide trace asks the same question without retrieving a card. These are not observed model selections or proof that retrieval caused a better decision. The demo enumerates all 4,320 legal full-budget message schedules across the eight cases to bound D's generated input length under this specific protocol; it does not enumerate actual AI behavior.

## Iniciar em portugues

Execute o comando `plan`, escolha uma celula e execute `start`. Copie apenas o prompt gerado em uma conversa nova com a IA. Registre a resposta literal com `submit`; se houver pergunta ou pedido de metodo, devolva somente o JSON emitido. Repita ate finalizar. Compare os resultados com a mesma configuracao de modelo e preserve falhas. Nenhuma chamada a modelos ou a servicos externos e realizada por este programa.
