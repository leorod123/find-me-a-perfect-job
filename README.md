# Find Me a Perfect Job

**Explore your career with evidence, not just a job title.**

A portable, AI-assisted career exploration kit and an inspectable portfolio of applied reasoning. "Perfect" names the search, not a promise that a single objectively ideal job exists.

> **v0.3 technical preview.** The conversational guide, deterministic reference checker and manual model-comparison and selective-method kits are usable locally. Model-level improvements, individual proficiency, employer outcomes and empirical forecasting performance are not established.

## Start in a conversation

1. Open [the conversation guide](use/START.md), copy it into a new conversation with an AI of your choice, and add a redacted resume or a description of your experience. You can use any language.
2. Answer only the questions that matter to the next decision. Ask the AI to show the evidence, uncertainty and alternatives behind its recommendations.
3. Request a portable JSON decision packet when you want to compare pathways or resume the investigation in another conversation. Keep it private; use [the example](research/examples/fictional-case.json) as a format reference.

No account, server, model API key or private service is required by this kit. The AI provider you choose may process your inputs under its own terms. Never submit unnecessary personal information, confidential work, credentials, customer data or a resume that you are not authorized to share. This is a decision aid, not a psychometric instrument, eligibility authority or hiring predictor. You decide whether to apply, contact, learn or change careers.

## Explore the three areas

| Area | What it shows |
| --- | --- |
| [use/START.md](use/START.md) | Self-contained, adaptive AI career exploration |
| [portfolio/CAPABILITIES.md](portfolio/CAPABILITIES.md) | A map from capability claims to inspectable work and limits |
| [research/METHOD.md](research/METHOD.md) | Conditional pathways, prospective predictions and a fair comparison plan |
| [research/fictional-walkthrough.md](research/fictional-walkthrough.md) | An openly illustrative conversation and decision trace |
| [research/career_check.py](research/career_check.py) | Offline deterministic condition and record checker |
| [research/evaluation/README.md](research/evaluation/README.md) | Runnable A/B/C comparison, eight fictional cases, human review sheet |
| [research/selective/README.md](research/selective/README.md) | Optional method cards, separate A/B/C/D experiment and input accounting |
| [research/RESULTS.md](research/RESULTS.md) | What was actually checked, what was not |

## Try the executable example

Python 3.10+; standard library only. Run from this directory:

```sh
python research/career_check.py research/examples/fictional-case.json
python research/career_check.py research/examples/fictional-case.json --assume remote=met
python -m unittest discover -s research/tests -v
```

The example is fictional. The second command creates a counterfactual, not a new fact. The checker evaluates explicitly supplied conditions, checks references and record chronology, and separates scenarios, policies and empirical predictions. It never discovers facts, determines job eligibility, scores a person's intelligence, contacts anyone or proves that a model can reason well. `READY_FOR_REVIEW` means only that the supplied conditions are satisfied.

## Compare the reasoning, not the marketing

```sh
python research/evaluation/compare.py plan
python research/evaluation/demo.py
```

The first command plans 24 exploratory model interactions (eight public development cases and three methods). The second reproduces two **scripted fixtures**, not model responses. For real model trials, follow [the evaluation guide](research/evaluation/README.md): copy identical case interfaces into fresh model chats, record exact responses, disclose settings and failures, then use blind review. The kit scores selected structural checks, not intelligence or real employability. No independent model trial has been run yet. The separate [v0.3 selective experiment](research/selective/README.md) adds arm D: retrieve up to two small method cards only when useful. Run `python research/selective/experiment.py plan` or `python research/selective/demo.py`. The latter uses authored fixtures, not AI calls. The original A/B/C suite is preserved.

## Portuguese quick start / Início rápido

Abra `use/START.md`, copie as instruções para uma conversa com sua IA e forneça um currículo sem dados pessoais desnecessários. Peça a conversa em português. O método investiga experiências, capacidades, finalidades e alternativas; você escolhe o caminho. Nenhuma candidatura é enviada pela ferramenta. O exemplo de código usa dados fictícios. Para comparar três métodos de IA, veja `research/evaluation/README.md`. O comando `compare.py plan` planeja os casos, e `demo.py` demonstra apenas a infraestrutura de avaliação com respostas escritas para teste; não é resultado de modelos.

## Evidence, attribution and release

This technical preview contains only fictional examples, general methods, a capability map, reference code and public development evaluation fixtures. The author proposed and directed the project in collaboration with AI; the initial code and documentation were AI-assisted. It does not establish independent individual proficiency or comparative effectiveness. Personal career records and employer-specific investigations are outside this preview. Original documentation and conversational guide are licensed under [CC BY 4.0](LICENSE-DOCS.md); code, tests and supporting machine-readable files are licensed under [MIT](LICENSE). The grant covers rights held by the project contributors. See the license files for scope and terms. General methods are not claims of novelty.
