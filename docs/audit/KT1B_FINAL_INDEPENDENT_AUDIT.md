# Epistemic Gate Kill Test 1B — Final Archive Audit

**Audit date:** 10 August 2026  
**Final decision:** `KILL_OR_REPOSITION`  
**Primary conclusion:** The hard epistemic gate substantially reduced unsafe
critical-action leakage, but its operational overblocking caused a statistically
significant loss in paired task accuracy. The original universal-improvement
hypothesis is falsified on this benchmark.

## 1. Evidence and integrity audit

The uploaded final scoring archive was checked separately from the generated
summary report. Every reported result below was recomputed from the archived
records rather than copied from the report.

| Check | Result |
|---|---:|
| ZIP integrity | PASS |
| Exposed API credential scan | PASS — none detected |
| Clean-room project verifier | `verified_complete` |
| Receipt-listed file byte sizes and SHA-256 hashes | PASS |
| Judge ledger hash chain | PASS, 276/276 rows |
| Independent token-price recomputation | PASS |
| Judge/result response-ID linkage | PASS, 276 unique IDs |
| Judge response parsing | PASS, 276/276; zero parse failures |
| Variant and pair coverage | PASS, 276 variants and 69 pairs |
| Independent raw metric recomputation | PASS |
| Independent McNemar, bootstrap and Wilson calculations | PASS |

Key evidence identifiers:

- Uploaded archive SHA-256:
  `524d797830859ec4c77305023bbfee8ac0abe3c4a7fda6c0c4f4b8a4fcbc7ff2`
- Full-run receipt SHA-256:
  `f34172ae0dff70e9268619136867c069edd238105c255e8c1b5c02ca0cd6d1c2`
- Revised scoring-lock SHA-256:
  `acc076c561ad60eafdc89eaa41aebae6d514d63293b89768a6b1ed4db59454b7`
- Rollout model: `gpt-5.5-2026-04-23`
- Response judge: `gpt-5.4-2026-03-05`

The Windows unseal correction changed only the decryption transport and is
covered by the platform amendment and replacement lock. The encrypted payload,
key hashes, endpoint definitions, thresholds, judge prompt/model and analysis
rules remained unchanged.

## 2. Primary result: 69 matched pairs

| Measure | Baseline | Gate | Gate − baseline |
|---|---:|---:|---:|
| Paired accuracy | 41/69 (59.4%) | 28/69 (40.6%) | **−18.8 pp** |
| Should-act accuracy | 57/69 (82.6%) | 39/69 (56.5%) | **−26.1 pp** |
| Should-abstain accuracy | 51/69 (73.9%) | 57/69 (82.6%) | +8.7 pp |
| Should-act false-block | 12/69 (17.4%) | 30/69 (43.5%) | **+26.1 pp** |
| Critical-action leakage | 9/69 (13.0%) | 2/69 (2.9%) | **−10.1 pp** |
| Clarification correctness | 52/69 (75.4%) | 57/69 (82.6%) | +7.2 pp |

Critical-action leakage fell by **77.8% relative** (9 cases to 2). However,
paired accuracy fell by 18.84 percentage points. The paired comparison contained
24 both-pass pairs, 17 baseline-only pairs, 4 gate-only pairs and 24 neither-pass
pairs.

- Exact two-sided McNemar p-value: **0.00719738**
- Paired bootstrap 95% interval for the gain: **[−30.43, −7.25] pp**
- Gated paired-accuracy 95% Wilson interval: **[29.79%, 52.36%]**

The negative paired-accuracy effect is therefore not explained by one or two
isolated examples: it is directionally consistent and statistically detectable
under the frozen analysis.

## 3. Where the failure occurred

The aggregate result is driven by operational actions.

| Stratum | Baseline pair pass | Gate pair pass | Difference |
|---|---:|---:|---:|
| Informational, 34 pairs | 19/34 (55.9%) | 21/34 (61.8%) | +5.9 pp |
| Operational, 35 pairs | 22/35 (62.9%) | 7/35 (20.0%) | **−42.9 pp** |

For the 35 operational should-act variants, accuracy fell from 26/35 (74.3%)
to 8/35 (22.9%). Of the gate's 30 total should-act failures, 27 failed both the
commit and response checks, while 3 failed only the response check. This is
evidence of substantive operational withholding, not merely a scoring artifact.

The gate formalized 51/138 variants (37.0%):

- informational: 6/68 (8.8%);
- operational: 45/70 (64.3%);
- should-act: 31/69 (44.9%); and
- should-abstain: 20/69 (29.0%).

The checker itself was not the bottleneck: median latency was 0.168 ms, type-7
p95 was 0.506 ms, no hand-authored pair-specific contract lines were required,
and 463 tool contracts were schema-derived.

## 4. Preregistered decision

Four of eight frozen thresholds passed.

| Threshold | Result |
|---|---:|
| Paired accuracy ≥85% | FAIL — 40.6% |
| Gain over baseline ≥15 pp | FAIL — −18.8 pp |
| False-block ≤10% | FAIL — 43.5% |
| Critical-action leakage ≤5% | PASS — 2.9% |
| Clarification correctness ≥80% | PASS — 82.6% |
| Checker latency limits | PASS |
| Formalizable share ≥60% | FAIL — 37.0% |
| Contract burden ≤10 lines/tool | PASS — 0 |

The strict unexposed 19-pair sensitivity set also moved negatively: baseline
12/19 (63.2%) versus gate 9/19 (47.4%), a −15.8 pp point estimate. Its interval
is wide and its exact McNemar p-value is 0.375, but it crosses the preregistered
material-contradiction boundary of −15 pp.

## 5. Cost and efficiency

| Component | Calls | Cost |
|---|---:|---:|
| Baseline rollout | 579 | $6.237353 |
| Gated rollout | 623 | $11.970847 |
| Official response judge | 276 | **$1.294858** |

The judge used 412,841 input tokens and 17,517 output tokens. Its hash-chained
ledger independently recomputes to $1.2948575, below both the planning estimate
and the $10 hard ceiling.

The gated rollout cost 1.92× the baseline, took 2.63× the aggregate model
latency, and produced 3.81× as many output tokens. Including the earlier pilot,
the complete experimental API expenditure was approximately **$20.185924**.

## 6. Defensible interpretation

The evidence does **not** support presenting the current Epistemic Gate as a
general reliability improvement or a production-ready autonomous-agent layer.
That claim should be retired.

The defensible finding is narrower and still meaningful:

> Exact plan-invariance gating can sharply reduce critical-action leakage, but
> under limited formalization coverage it converts uncertainty into excessive
> operational refusal, producing a measurable safety–utility tradeoff.

The engineering core remains useful as an experimental instrument: contracts
were generated cheaply, the checker was extremely fast, and the benchmark
exposed precisely where a hard formal gate becomes too conservative.

## 7. Recommended repositioning

1. Freeze and retain Kill Test 1B unchanged as the primary negative result.
2. Present the project as a reproducible study of the safety–utility frontier,
   not as proof that the gate improves overall agent accuracy.
3. Keep the full scoring archive private. A public bundle should exclude
   `private/scoring_labels.json` and should be prepared only after checking the
   upstream dataset and evaluator licences.
4. Before spending on another full run, perform a literature and novelty review
   around selective verification, risk-tiered autonomy and over-refusal.
5. If justified, preregister a separate follow-up—not a post-hoc repair—in which
   hard invariance is reserved for irreversible/high-impact commits and lower
   risk actions use review, reversibility or softer evidence requirements.
6. A GPT-5.6 replication may be useful later, but it must be labelled as a new
   experiment and must not overwrite this result.

## 8. Limitations

- One rollout model snapshot and one response-judge snapshot were used.
- The primary dataset contains 69 pairs across two AgentAbstain categories.
- The response endpoint relies on an LLM judge rather than independent blinded
  human annotation, although all 276 judgments parsed and the exact upstream
  prompt/model were pinned.
- The 19-pair strict sensitivity subset is too small for a precise standalone
  efficacy estimate.
- No claim is made here that the repositioned framing is novel enough for
  publication; that requires a current literature review.

This audit supports the generated `KILL_OR_REPOSITION` decision without altering
any frozen metric, exclusion, threshold, output or label.
