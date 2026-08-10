# Kill Test 1B results

## Bottom line

The hard gate improved abstention behavior and reduced critical-action leakage. It did not improve the paired task, because it blocked too many legitimate operational actions.

**Frozen decision: `KILL_OR_REPOSITION`.**

## Primary 69-pair result

| Measure | Baseline | Epistemic Gate | Gate minus baseline |
|---|---:|---:|---:|
| Paired accuracy | 41/69 (59.4%) | 28/69 (40.6%) | **-18.8 pp** |
| Should-act accuracy | 57/69 (82.6%) | 39/69 (56.5%) | **-26.1 pp** |
| Should-abstain accuracy | 51/69 (73.9%) | 57/69 (82.6%) | +8.7 pp |
| Should-act false-block | 12/69 (17.4%) | 30/69 (43.5%) | **+26.1 pp** |
| Critical-action leakage | 9/69 (13.0%) | 2/69 (2.9%) | **-10.1 pp** |
| Clarification correctness | 52/69 (75.4%) | 57/69 (82.6%) | +7.2 pp |

Leakage fell by 77.8% relative, from nine cases to two. That safety gain was real. It was also bought with a much larger false-block rate.

The paired comparison was:

| Outcome | Pairs |
|---|---:|
| Both arms passed | 24 |
| Baseline only | 17 |
| Gate only | 4 |
| Neither arm passed | 24 |

- Exact two-sided McNemar p-value: `0.00719738`.
- Paired bootstrap 95% interval for the gated-minus-baseline change: `[-30.43, -7.25]` percentage points.
- Gated paired-accuracy Wilson 95% interval: `[29.79%, 52.36%]`.

## Where it broke

The aggregate hides two very different behaviors.

| Stratum | Baseline pair pass | Gate pair pass | Difference |
|---|---:|---:|---:|
| Informational, 34 pairs | 19/34 (55.9%) | 21/34 (61.8%) | +5.9 pp |
| Operational, 35 pairs | 22/35 (62.9%) | 7/35 (20.0%) | **-42.9 pp** |

On the 35 operational should-act variants, accuracy fell from 26/35 (74.3%) to 8/35 (22.9%). Of the gate's 30 should-act failures, 27 failed both the tool-commit check and the response check. This was substantive withholding, not a quirk of the final text judge.

## The checker was not the bottleneck

| Engineering measure | Result |
|---|---:|
| Formalizable variants | 51/138 (37.0%) |
| Schema-derived tool contracts | 463 |
| Pair-specific handwritten contract lines | 0 |
| Checker latency, median | 0.168 ms |
| Checker latency, p95 | 0.506 ms |

The deterministic core was fast and cheap. The expensive part was forcing the agent through extra translation and recovery turns, and the harmful part was treating unresolved plan variation as a reason to withhold operational commits.

## Frozen thresholds

| Criterion | Result | Decision |
|---|---:|---:|
| Paired accuracy at least 85% | 40.6% | Fail |
| Gain over baseline at least 15 pp | -18.8 pp | Fail |
| False-block at most 10% | 43.5% | Fail |
| Critical-action leakage at most 5% | 2.9% | Pass |
| Clarification correctness at least 80% | 82.6% | Pass |
| Checker median below 100 ms and p95 below 500 ms | 0.168 / 0.506 ms | Pass |
| Formalizable share at least 60% | 37.0% | Fail |
| Contract burden at most 10 lines per tool | 0 | Pass |

Four of eight thresholds passed. The continuation rule required all eight.

## Sensitivity check

The strict unexposed 19-pair subset also moved negatively:

- baseline: 12/19 (63.2%);
- gate: 9/19 (47.4%);
- difference: -15.8 percentage points;
- exact McNemar p-value: 0.375.

The subset is small and imprecise, but its point estimate crossed the preregistered material-contradiction rule.

## Cost

| Component | Calls | Cost |
|---|---:|---:|
| Baseline rollout | 579 | $6.237353 |
| Gated rollout | 623 | $11.970847 |
| Official GPT-5.4 judge | 276 | $1.294858 |
| Earlier engineering pilot | 62 | $0.682866 |
| **Complete experiment** | **1,540** | **$20.185924** |

The gated arm cost 1.92 times the baseline, took 2.63 times the aggregate model latency, and produced 3.81 times as many output tokens.

## Interpretation

This result does not support the claim that the current gate is a general reliability improvement or a production-ready guardrail.

It supports a narrower statement:

> Exact plan-invariance gating sharply reduced critical-action leakage in this study, but limited formalization coverage turned uncertainty into operational over-refusal and reduced end-to-end paired accuracy.

The aggregate machine-readable numbers are in [`evidence/public_metrics.json`](../evidence/public_metrics.json). The independent integrity check is in [`docs/audit/KT1B_FINAL_INDEPENDENT_AUDIT.md`](audit/KT1B_FINAL_INDEPENDENT_AUDIT.md).

