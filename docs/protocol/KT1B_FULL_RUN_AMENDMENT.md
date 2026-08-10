# Kill Test 1B Full-Run Execution Amendment

**Date:** 9 August 2026  
**Original design-lock SHA-256:**
`e871e83a64f83834fb9f905212d2f0916ad9adc2a7f3ae03f4b7a968672d7d79`

The six-instance API engineering pilot completed before this amendment. Its
receipt is fixed at SHA-256
`2c5bdcd05218ac3960de9fa95e420c379a4673dbd96f3d98483cab6f922ed42e`.
It contains six baseline and six gated rows, 62 provider responses, a valid
hash-chained usage ledger, `$0.682866` recorded spend, and no scoring-label
access. `KT1B_PILOT_AUDIT.md` is a private-workspace audit artifact and is not
part of this public bundle. Its fixed SHA-256 identifier is preserved in the
public [`full_run_execution_lock.json`](../../evidence/full_run_execution_lock.json).

## Unchanged research design

This amendment does not change the pinned dataset or runtime revisions, 138
opaque instances, shuffled order, system prompts, translator prompt, response
schema, parser, gate algorithm, generated contracts, model snapshot, reasoning
effort, maximum turns, retry policy, metrics, 19-pair sensitivity stratum,
continue/kill thresholds, or encrypted scoring payload.

The full run remains `gpt-5.5-2026-04-23` with medium reasoning over the OpenAI
Responses API, baseline then gated for each opaque public instance. Both output
files must contain exactly 138 unique rows and must pass the existing freeze
receipt before any scoring-label access.

## Execution-only additions

- Orchestrate the complete 138-instance prefix using the already-frozen
  `run_rollout` implementation.
- Require an explicit cumulative dollar ceiling on every paid command, with an
  absolute software maximum of `$30.00`.
- Preserve the original token prices and conservative per-request reservation
  check.
- Verify completed output rows form an exact prefix of the frozen baseline-then-
  gated order.
- Require every provider response in the append-only ledger to be accounted for
  by a completed output row before resuming.
- Refuse an implicit retry when ledger/output mismatch indicates a partially
  completed rollout. Such an interruption requires explicit outage
  adjudication under the preregistered policy.
- Automatically create the existing 138-row freeze receipt and a full-run
  receipt only after both arms are complete.

These additions harden orchestration and accounting only. They do not use the
pilot's behavior to tune the model, translator, parser, gate, or prompts.
