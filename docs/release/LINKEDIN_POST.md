I thought this gate was going to work.

The rule was deliberately strict: before a tool-using agent commits an action, the exact same tool call has to be authorized under every plausible reading of the request. If a counterexample exists, the call is blocked and the system returns either the witness or the smallest clarification it can find.

I built the checker, replaced brute-force world enumeration with Z3, and froze a matched evaluation on 69 AgentAbstain pairs before opening the labels. The full experiment produced 276 scored variants, 1,202 rollout API calls, and a result I could not honestly polish away.

Critical-action leakage fell from 13.0% to 2.9%.

At the same time, false-blocking rose from 17.4% to 43.5%, and paired accuracy fell from 59.4% to 40.6%. That is a drop of 18.8 percentage points (exact McNemar p = 0.0072).

The solver was not the issue. Median checker latency was 0.168 ms. The hard rule itself was the problem: on operational tasks, treating every unresolved plan difference as a reason to stop turned uncertainty into refusal.

I had written the kill criteria before scoring. Four of eight thresholds failed, so the official outcome is `KILL_OR_REPOSITION`. I kept the run unchanged and dropped the original “general reliability improvement” framing.

That negative result is what made the project worth releasing. It is a concrete example of a guardrail reducing dangerous actions while making an agent worse at deciding when it has enough evidence to act.

The public repo includes the checker, Z3 worker, tests, preregistration trail, aggregate evidence, archive audit, technical report, and results deck. Answer-bearing labels and raw provider traces stay private.

Repo: https://github.com/Hc1012/epistemic-gate
Report: https://github.com/Hc1012/epistemic-gate/blob/main/docs/Epistemic_Gate_Technical_Report.pdf

#AIAgents #AISafety #FormalMethods
