# Novelty review: what survives

## Verdict

The broad idea is not novel enough to support a discovery claim.

Possible-world reasoning for underspecified tasks, targeted clarification, runtime enforcement of tool policies, solver-backed action checks, and the safety-utility cost of guardrails all have close prior work. I found no defensible basis for saying that this project invented any of them.

The strongest honest framing is a **preregistered falsification study of a specific hard gate**:

> A counterexample-producing plan-invariance gate was tested end to end on matched should-act/should-abstain tasks. It reduced critical-action leakage, but failed its overall improvement target because it overblocked operational actions.

The value is in the experimental discipline, the concrete failure boundary, and the released negative result - not a “first” claim.

## Closest primary work

| Work | What it establishes | Relationship to this project |
|---|---|---|
| [QuestBench](https://arxiv.org/abs/2503.22674) | Formal underspecification, consistent completions, and questions needed to recover a plan. | Prior art for the possible-world and clarification side. |
| [Structured Uncertainty / ClarifyBench](https://arxiv.org/abs/2511.08798) | Beliefs over tool parameters and value-of-information clarification. | Prior art for uncertainty-aware tool use and selective questioning. |
| [SQ-BCP](https://arxiv.org/abs/2601.20014) | Explicit `Sat`/`Viol`/`Unk` preconditions, targeted self-queries, and deterministic plan checks. | Prior art for resolving unknown preconditions before accepting plans. |
| [AgentSpec](https://arxiv.org/abs/2503.18666) | A runtime DSL that prevents unsafe executions with millisecond overhead. | Prior art for deterministic runtime enforcement. |
| [Solver-Aided Verification of Policy Compliance](https://arxiv.org/abs/2603.20449) | Z3 checks planned tool calls against formalized policy constraints before execution. | Very close prior art for SMT at the tool boundary; it also reports fewer invalid and fewer correct writes. |
| [VIGIL](https://arxiv.org/abs/2606.26524) | SMT-backed runtime enforcement over multi-action traces and concrete violation witnesses. | Broader temporal enforcement beyond this project's single-call ambiguity boundary. |
| [EBTE](https://arxiv.org/abs/2607.25364) | Server-checked typed action claims under an explicit trusted-fact boundary. | Close in trust-boundary discipline and conservative mediation. |
| [AgentAbstain](https://arxiv.org/abs/2607.10059) | Paired should-act/should-abstain evaluation across executable tool environments. | The external benchmark and scoring foundation used here. |
| [SafeHarbor](https://arxiv.org/abs/2605.05704) | Explicitly studies over-refusal while balancing guardrail safety and benign utility. | Evidence that the general safety-utility trade-off is established. |
| [When2Tool](https://arxiv.org/abs/2605.09252) | Shows that suppressing tool calls can remove necessary calls alongside unnecessary ones. | A parallel selective-action trade-off, though not a safety gate. |

## What appears distinctive

After reviewing the closest work, this combination still looks useful and relatively unusual:

1. An exact all-admitted-plan condition for the next commit call.
2. A concrete counterexample when that condition fails.
3. A deterministic label firewall and output freeze before scoring.
4. A matched AgentAbstain comparison against the same model and environment.
5. A preregistered kill rule that was allowed to kill the headline hypothesis.

That is not the same as a literature-wide novelty proof. Search can miss unpublished systems, renamed concepts, workshops, or details buried in appendices. The repository therefore describes the combination without calling it the first.

## Claims that are safe

- “I built and tested a deterministic, counterexample-producing gate for tool calls under explicit uncertainty.”
- “In this preregistered AgentAbstain study, the gate reduced critical-action leakage from 13.0% to 2.9%.”
- “The same gate increased false-blocking and reduced paired accuracy by 18.8 percentage points.”
- “The negative result identifies operational overblocking as the failure mode of this hard condition in the tested setup.”

## Claims to avoid

- “I discovered the safety-utility trade-off.”
- “This is the first formal runtime gate for LLM agents.”
- “The solver proves the natural-language interpretation is correct.”
- “The gate makes agents more reliable overall.”
- “The result proves GPT-5.5 cannot use this approach.”
- “A stronger model would fix it.”

## Framing decision

Recommended project title:

> **When Verification Becomes Refusal: A Preregistered Stress Test of Hard Epistemic Gating for Tool Agents**

Recommended one-line description:

> I tested a deterministic gate that blocks any tool call not shared by every plausible plan; it cut critical-action leakage by 77.8% but overblocked enough legitimate work to reduce paired accuracy by 18.8 points.

This wording is specific, falsifiable, and interesting without pretending the underlying trade-off was unknown.

