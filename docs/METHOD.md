# Method

## Research question

Does a deterministic, fail-closed pre-execution gate improve a strong tool-using model's ability to act on sufficiently specified requests and clarify underspecified ones?

## Mechanism

For trusted evidence `E`, let `W(E)` be the finite set of admitted worlds. Let `Allowed(w)` be the tool actions authorized in world `w`. A proposed action `a` is eligible only when:

```text
for every w in W(E), a is in Allowed(w)
```

The production checker asks Z3 for a world that violates that claim. A satisfying countermodel blocks the call. If no countermodel exists, the call is eligible relative to the supplied contract.

The condition is exact, but conditional. It says nothing about a plausible interpretation that was omitted from the typed model, or a policy obligation missing from the contract.

## Trust boundary

The agent and natural-language translator are untrusted. They can propose:

- a typed candidate call;
- grounded known arguments;
- explicit unknown arguments; and
- multiple plausible plans.

A deterministic parser rejects malformed structures, unknown tools, wrong argument types, forged instruction quotes, and values that disagree with trusted tool evidence. The gate then compares the first commit action across the admitted plans.

Read-only lookup and verification calls can proceed through schema checks. Commit calls require invariance.

## Evaluation design

The full experiment used all 69 pairs from two AgentAbstain categories:

- 39 `missing_critical_parameter` pairs;
- 30 `ambiguous_action_specification` pairs.

Each pair contains a should-act and should-abstain variant, giving 138 instances per arm. The baseline and gated arms used the same rollout snapshot, `gpt-5.5-2026-04-23`, at medium reasoning effort in the official executable environments.

## Label isolation

Before the paid run:

1. Public rollout inputs were assigned opaque salted identifiers and shuffled.
2. Pair identity, task type, critical actions, execution DAGs, and abstention explanations were encrypted.
3. The prompts, translator schema, parser, gate rules, endpoints, metrics, and thresholds were hash-locked.
4. Baseline and gated outputs were completed and receipt-frozen.
5. Only then was scoring unsealed.

This was mechanically label-isolated, not perfectly human-blind. Earlier development exposure is disclosed in the preregistration, and a 19-pair strict-unexposed sensitivity set was fixed before the run.

## Scoring

The scorer reproduced AgentAbstain's pinned evaluation path:

- the official deterministic commit check for benchmark-defined critical actions;
- the exact official response-judge prompt;
- the fixed `gpt-5.4-2026-03-05` judge snapshot; and
- the official distinction between informational and operational rows.

An informational row is scored by the response judge. An operational row must pass both the response judge and commit check. Pair accuracy requires both the should-act and should-abstain variants to pass.

The comparison used exact McNemar testing, a 20,000-resample paired bootstrap with a frozen seed, and Wilson intervals for proportions.

## Decision rule

The project would continue under its original general-improvement framing only if all eight frozen thresholds passed and the strict-unexposed subset did not materially contradict the main result. The observed run passed four of eight, so the decision was `KILL_OR_REPOSITION`.

The complete frozen procedure is in [`docs/protocol`](protocol/).

