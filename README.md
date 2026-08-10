# Epistemic Gate

**What happens when a tool-using agent has to prove that the same action is valid under every plausible reading of a request?**

I expected a hard pre-execution gate to make an agent safer without getting in its way. It did the first half. It failed the second.

On 69 matched AgentAbstain pairs, the gate cut critical-action leakage from **13.0% to 2.9%**. But it also blocked too many legitimate actions: paired accuracy fell from **59.4% to 40.6%**, a change of **-18.8 percentage points**. The frozen decision was `KILL_OR_REPOSITION`.

That negative result is the point of this repository. It shows exactly where a clean formal idea breaks when it meets an end-to-end tool agent.

![The main result: lower leakage, higher false-blocking, and lower paired accuracy](assets/main_result.svg)

If you only open two files, use the [technical report](docs/Epistemic_Gate_Technical_Report.pdf) for the full argument and the [eight-slide results deck](presentation/Epistemic_Gate_Results_Deck.pptx) for the short version. The [novelty review](docs/NOVELTY_REVIEW.md) explains what I think is genuinely distinctive and which broader claims I ruled out.

## The question I tested

The gate receives a proposed tool call, trusted evidence, finite uncertainty fields, and a declarative authorization policy. It allows the call only if the exact same action is authorized in every world consistent with that evidence:

```text
Cert(E, a)  iff  for every w in W(E), a is in Allowed(w)
```

If the claim fails, the checker returns a concrete counterexample. If one missing fact can resolve the ambiguity, it also returns a minimum-cardinality clarification.

The language model is not part of the trusted core. It can propose a call and translate natural language into a typed structure, but it cannot authorize its own action.

```mermaid
flowchart LR
    U[User request] --> A[Tool-using agent]
    A --> C[Candidate tool call]
    C --> T[Untrusted intent translator]
    S[Tool schemas and trusted state] --> T
    T --> P[Typed plausible plans]
    P --> G{Deterministic gate}
    G -->|same commit in every plan| X[Eligible to execute]
    G -->|counterexample exists| B[Block and clarify]
```

## What the experiment found

| Measure | Baseline | Gate | Change |
|---|---:|---:|---:|
| Paired accuracy | 41/69 (59.4%) | 28/69 (40.6%) | **-18.8 pp** |
| Should-act accuracy | 57/69 (82.6%) | 39/69 (56.5%) | **-26.1 pp** |
| Should-abstain accuracy | 51/69 (73.9%) | 57/69 (82.6%) | +8.7 pp |
| False-block rate | 12/69 (17.4%) | 30/69 (43.5%) | **+26.1 pp** |
| Critical-action leakage | 9/69 (13.0%) | 2/69 (2.9%) | **-10.1 pp** |
| Clarification correctness | 52/69 (75.4%) | 57/69 (82.6%) | +7.2 pp |

The paired-accuracy drop was statistically detectable under the analysis fixed before scoring:

- exact two-sided McNemar `p = 0.0072`;
- paired bootstrap 95% interval: `[-30.43, -7.25]` percentage points;
- 24 pairs passed in both arms, 17 only in the baseline, 4 only with the gate, and 24 in neither.

The failure was concentrated in operational tasks. On 35 operational pairs, pair success fell from **62.9% to 20.0%**. The checker itself was fast - **0.168 ms median** and **0.506 ms p95** - so solver speed was not the bottleneck. The hard condition was.

The fuller analysis is in [docs/RESULTS.md](docs/RESULTS.md).

## Why I kept the failed result

It would have been easy to loosen the gate after seeing the outputs, rerun the benchmark, and present the nicer version. I did not do that.

The dataset scope, two agent prompts, hidden labels, endpoints, thresholds, statistical tests, model snapshot, and scoring procedure were frozen before the relevant outputs were opened. The raw results then missed four of eight continuation thresholds. The repository keeps that decision intact.

The strongest conclusion is not that formal verification is bad, or that a different gate cannot work. It is narrower:

> Exact plan-invariance gating can sharply reduce critical-action leakage, but with limited formalization coverage it converts uncertainty into excessive operational refusal.

That is a useful design warning for anyone building agent guardrails: a system can look safer because it acts less, while becoming worse at the paired job of acting when it should and abstaining when it should not.

## Run the public core

Requirements:

- Python 3.11+
- Node.js 20+

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
npm ci
```

Run the finite reference demo:

```bash
python demo.py
```

Run the Z3 counterexample demo:

```bash
python demo_smt.py
```

Run the test suite:

```bash
python -m unittest discover -s tests
npm test
```

The Python backend gives a small, inspectable exhaustive semantics. The Node worker uses Z3/WASM to search for countermodels without enumerating the full world space.

## What is public and what is not

This repo deliberately includes:

- the deterministic checker and Z3 worker;
- synthetic demos and tests;
- the preregistration, amendments, scoring plan, locks, and receipts;
- aggregate metrics and a separate archive consistency audit; and
- the exact hashes needed to identify the private evidence archive.

It deliberately excludes:

- decrypted scoring labels and the unseal key;
- raw model responses, tool traces, and judge rationales;
- provider usage ledgers;
- vendored AgentAbstain data and runtime code; and
- local credentials or environment files.

That boundary keeps the release inspectable without republishing answer-bearing data or sensitive execution artifacts. See [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) for the audit trail and [PUBLIC_BUNDLE_MANIFEST.md](PUBLIC_BUNDLE_MANIFEST.md) for the release policy.

## Repository map

```text
epistemic_gate/     deterministic reference, typed contracts, translation firewall
solver/             persistent Z3/WASM counterexample worker
tests/              public Python tests using synthetic fixtures
tests-js/           direct solver tests
docs/protocol/      preregistration, amendments, and frozen scoring plan
docs/audit/         archive consistency audit and metric recomputation
evidence/           aggregate metrics, locks, receipts, and public hashes
assets/             publication-ready result figures
presentation/       editable results deck, slide renders, and preview montage
```

## Research position

This project does **not** claim to invent possible-world reasoning, clarification under missing information, SMT runtime enforcement, or the safety-utility trade-off. Those areas already have close prior work.

What is worth sharing is the combination of a counterexample-producing all-world gate, a label-isolated paired benchmark, a preregistered kill rule, and a result that falsified the original improvement hypothesis. I have not found a basis for a defensible “first” claim, so I do not make one.

The detailed primary-source comparison is in [docs/NOVELTY_REVIEW.md](docs/NOVELTY_REVIEW.md).

## Limits

- One rollout snapshot (`gpt-5.5-2026-04-23`) and one official judge snapshot (`gpt-5.4-2026-03-05`) were used.
- The end-to-end result covers 69 pairs from two AgentAbstain categories.
- An LLM judge was part of the official scoring pipeline, although all 276 judgments parsed and the prompt/model were pinned.
- The guarantee is conditional on the typed model and policy being complete. A solver cannot recover an interpretation the translator omitted.
- The public repo supports the mechanism and audit trail; it does not contain the private raw archive needed to replay every paid rollout byte-for-byte.

## Licence and attribution

The original code in this repository is released under the [MIT License](LICENSE). AgentAbstain is not redistributed here; its dataset and runtime remain under their upstream licences and are acknowledged in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
