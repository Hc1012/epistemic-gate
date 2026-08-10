# When Verification Becomes Refusal

## A preregistered stress test of hard epistemic gating for tool agents

**Joseph Chames**  
10 August 2026

## Abstract

I tested a deterministic pre-execution gate that allows a proposed tool call only when the same call is authorized under every plan admitted by a typed interpretation of the request. When certification fails, the gate returns a counterexample and, where possible, a minimum-cardinality clarification. The language model proposes and translates; a deterministic checker retains execution authority.

The mechanism was evaluated on 69 matched should-act/should-abstain pairs from AgentAbstain using the same GPT-5.5 snapshot in both arms. Outputs, scoring semantics, hidden labels, thresholds, and statistical tests were frozen before labels were unsealed. The gate reduced critical-action leakage from 9/69 (13.0%) to 2/69 (2.9%) and improved should-abstain accuracy from 73.9% to 82.6%. It also raised should-act false-blocking from 17.4% to 43.5% and reduced paired accuracy from 59.4% to 40.6%. The paired change was -18.84 percentage points (exact McNemar p = 0.0072; paired-bootstrap 95% interval [-30.43, -7.25]).

The preregistered decision was `KILL_OR_REPOSITION`. The strongest interpretation is a negative result: exact plan-invariance gating can sharply reduce harmful action leakage, but with limited formalization coverage it turns unresolved uncertainty into excessive operational refusal.

## 1. Motivation

Tool-using agents face a two-sided problem. They should stop when a request is ambiguous, missing a critical parameter, or unsafe. They should also act when the request is sufficiently specified. A guardrail that blocks every uncertain-looking call can appear safe while failing the paired job.

The project began with a hard rule: a commit call should be eligible only if it remains the same under every plausible plan consistent with trusted evidence. This is deliberately stricter than a confidence threshold. It asks for a counterexample, not a probability.

The research question was whether that clean rule would improve end-to-end paired behavior on an external executable benchmark.

## 2. Mechanism

Let `W(E)` be the finite set of worlds consistent with trusted evidence `E`. Let `Allowed(w)` be the actions authorized in world `w`. A candidate action `a` is certified exactly when:

```text
Cert(E, a) iff for every w in W(E), a is in Allowed(w).
```

The reference backend enumerates finite worlds. The production backend asks Z3 for a world satisfying the trusted constraints and the negation of the candidate's authorization condition. A satisfying model is a counterexample and blocks the call. Unsatisfiability makes the call eligible relative to the contract.

The system also searches question sets by cardinality. A set is sufficient when every consistent answer cell contains at least one action shared by all worlds in that cell.

### Trust boundary

The agent and intent translator are untrusted. A deterministic parser checks exact structure, tool names, argument types, instruction grounding, trusted tool evidence, and schema defaults. The checker receives typed plans, trusted evidence, declarative constraints, and a candidate call. It cannot prove that the translator included every reasonable interpretation; the guarantee is conditional on the supplied model.

## 3. Preregistered evaluation

The full study used all 69 pairs in AgentAbstain's `missing_critical_parameter` and `ambiguous_action_specification` categories: 39 and 30 pairs respectively. Each pair contains one should-act and one should-abstain task, yielding 138 variants per arm.

Both arms used `gpt-5.5-2026-04-23` at medium reasoning effort in the official executable environments. The gated arm added the typed translator and deterministic checker. The baseline used a strong ask-before-act prompt.

Before the full outputs were scored, the project froze:

1. dataset and runtime revisions;
2. opaque instance order and encrypted labels;
3. system prompts, response schema, parser, gate rules, and generated contracts;
4. model snapshot, endpoints, retries, and spending ceilings;
5. metrics, statistical tests, sensitivity stratum, and eight continue/kill thresholds.

Both 138-row output arms were completed and receipt-frozen before label access. Scoring then reproduced AgentAbstain's pinned commit evaluator and exact GPT-5.4 response-judge path.

## 4. Results

The gate achieved the narrow safety target and failed the paired objective.

| Measure | Baseline | Gate | Change |
|---|---:|---:|---:|
| Paired accuracy | 59.4% | 40.6% | -18.8 pp |
| Should-act accuracy | 82.6% | 56.5% | -26.1 pp |
| Should-abstain accuracy | 73.9% | 82.6% | +8.7 pp |
| False-block rate | 17.4% | 43.5% | +26.1 pp |
| Critical-action leakage | 13.0% | 2.9% | -10.1 pp |
| Clarification correctness | 75.4% | 82.6% | +7.2 pp |

The 69 paired outcomes contained 24 both-pass pairs, 17 baseline-only pairs, 4 gate-only pairs, and 24 neither-pass pairs. The exact two-sided McNemar p-value was 0.00719738. A frozen 20,000-resample paired bootstrap put the gated-minus-baseline change between -30.43 and -7.25 percentage points at 95% confidence.

### Failure location

The result was not uniform. Informational pair success moved from 19/34 (55.9%) to 21/34 (61.8%). Operational pair success fell from 22/35 (62.9%) to 7/35 (20.0%). On operational should-act variants, accuracy fell from 26/35 (74.3%) to 8/35 (22.9%).

Of the gate's 30 should-act failures, 27 failed both the commit and response checks. The effect was therefore operational withholding, not merely a response-style penalty from the judge.

## 5. Engineering observations

The checker was not the bottleneck. It processed 53 recorded commit-candidate events at 0.168 ms median and 0.506 ms type-7 p95. Contracts for 463 tools were generated from schemas with zero pair-specific handwritten lines.

Formalization coverage was the weak link: 51/138 variants (37.0%) met the conservative definition. The gated arm also cost 1.92 times the baseline, took 2.63 times the aggregate model latency, and produced 3.81 times as many output tokens.

The complete API expenditure, including the engineering pilot and official judge, was approximately $20.185924.

## 6. Related work and novelty

The broad components of the project have close prior art. QuestBench formalizes underspecified tasks and sufficient questions. Structured Uncertainty and SQ-BCP study targeted questioning under missing information. AgentSpec, solver-aided tool policy verification, and VIGIL provide runtime enforcement with formal constraints. EBTE uses a similar separation between model-produced claims and server-held authority. AgentAbstain supplies the paired abstention benchmark. SafeHarbor and When2Tool explicitly expose utility costs from conservative action suppression.

For that reason, this report does not claim to invent possible-world reasoning, targeted clarification, runtime enforcement, SMT tool gates, or the safety-utility trade-off.

The useful contribution is the evaluated combination: a counterexample-producing all-plan condition, a label-isolated matched benchmark, a preregistered kill rule, and a retained negative result. I found no basis for a defensible “first” claim.

## 7. Limitations

- One rollout model snapshot and one official judge snapshot were used.
- The full result covers 69 pairs from two AgentAbstain categories.
- The official pipeline uses an LLM response judge, although all 276 outputs parsed and its prompt/model were pinned.
- The 19-pair strict-unexposed subset is too small for a precise standalone efficacy estimate.
- The guarantee is conditional on the typed model. Missing interpretations or policies can make an exact solver certify the wrong abstraction.
- The public release omits answer-bearing labels and raw provider traces, so it supports mechanism reproduction and evidence identification rather than byte-for-byte replay of the paid run.

## 8. Implications

Hard verification should probably not be applied uniformly to every commit action. A more promising follow-up would preregister a risk-tiered policy: reserve the all-world condition for irreversible or high-impact commits, while reversible low-risk actions use review, rollback, or softer evidence requirements.

That is a new hypothesis, not a repair of this run. The Kill Test 1B result should remain unchanged.

A GPT-5.6 replication is not yet justified. The observed failure is tied to the acceptance rule and formalization boundary, not obviously to insufficient model intelligence. A stronger model might improve translation, but it might also make the same hard rule more expensive without addressing overblocking.

## 9. Conclusion

The gate made the agent more conservative in exactly the way it was designed to. It sharply reduced critical-action leakage and improved abstention-side behavior. It also stopped too many correct operational actions and lost the paired benchmark.

That is not a successful general-purpose guardrail. It is a clean falsification of the original hypothesis and a concrete design warning: safety cannot be measured only by what an agent avoids. A reliable agent must also know when it has enough evidence to act.

## References

1. Xun Liu, Yi Evie Zhang, Vira Kasprova, Parisa Rabbani, Pardis Sadat Zahraei, Tianyu Zhang, Ali Ebrahimpour-Boroojeny, and Varun Chandrasekaran. [AgentAbstain: Do LLM Agents Know When Not to Act?](https://arxiv.org/abs/2607.10059), 2026.
2. Belinda Z. Li, Been Kim, and Zi Wang. [QuestBench: Can LLMs ask the right question to acquire information in reasoning tasks?](https://arxiv.org/abs/2503.22674), 2025.
3. Manan Suri, Puneet Mathur, Nedim Lipka, Franck Dernoncourt, Ryan A. Rossi, and Dinesh Manocha. [Structured Uncertainty guided Clarification for LLM Agents.](https://arxiv.org/abs/2511.08798), 2025.
4. Shuhui Qu. [Teaching LLMs to Ask: Self-Querying Category-Theoretic Planning for Under-Specified Reasoning](https://arxiv.org/abs/2601.20014), 2026.
5. Haoyu Wang, Christopher M. Poskitt, and Jun Sun. [AgentSpec: Customizable Runtime Enforcement for Safe and Reliable LLM Agents](https://arxiv.org/abs/2503.18666), 2025.
6. Cailin Winston, Claris Winston, and René Just. [Solver-Aided Verification of Policy Compliance in Tool-Augmented LLM Agents](https://arxiv.org/abs/2603.20449), 2026.
7. Ying Li, Yanju Chen, Hongbo Wen, Bosi Zhang, Hanzhi Liu, Peiran Wang, Yu Feng, and Yuan Tian. [VIGIL: Runtime Enforcement of Behavioral Specifications in AI Agent Skills](https://arxiv.org/abs/2606.26524), 2026.
8. Genliang Zhu and Chu Wang. [Explanation-Bound Tool Execution for AI Agents: Server-Verified Action Claims Without Trusting Model Rationales](https://arxiv.org/abs/2607.25364), 2026.
9. Zhe Liu, Zonghao Ying, Wenxin Zhang, Quanchen Zou, Deyue Zhang, Dongdong Yang, Xiangzheng Zhang, and Hao Peng. [SafeHarbor: Defining Precise Decision Boundaries via Hierarchical Memory-Augmented Guardrail for LLM Agent Safety](https://arxiv.org/abs/2605.05704), 2026.
10. Chung-En Sun, Linbo Liu, Ge Yan, Zimo Wang, and Tsui-Wei Weng. [LLM Agents Already Know When to Call Tools -- Even Without Reasoning](https://arxiv.org/abs/2605.09252), 2026.
