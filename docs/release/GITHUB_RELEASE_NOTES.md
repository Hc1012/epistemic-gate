# Epistemic Gate v0.1.0 - the kill-test release

This is the first public release of Epistemic Gate, a deterministic pre-execution checker for tool-using agents under explicit uncertainty.

The release includes the runnable checker, Z3/WASM worker, synthetic tests, preregistration trail, aggregate AgentAbstain results, archive audit, technical report, and results deck. It does not include decrypted labels, raw model/tool traces, provider ledgers, or the unseal key.

## The result

On 69 matched AgentAbstain pairs:

- critical-action leakage fell from 13.0% to 2.9%;
- paired accuracy fell from 59.4% to 40.6%;
- false-blocking rose from 17.4% to 43.5%;
- exact McNemar `p = 0.0072`;
- the preregistered decision was `KILL_OR_REPOSITION`.

The gate worked as a conservative safety mechanism and failed as a general reliability improvement. The failure was concentrated in operational actions, where pair success fell from 62.9% to 20.0%.

## Included

- finite reference semantics and typed contracts;
- persistent Z3 counterexample worker;
- minimum-cardinality clarification search;
- translation and evidence firewall;
- public Python and Node tests;
- frozen protocol, locks, receipts, and aggregate metrics;
- a current novelty review and final archive audit;
- the technical report and editable eight-slide results deck.

## Verification

```bash
python -m unittest discover -s tests
npm test
python demo.py
python demo_smt.py
```

## Positioning

This release does not claim that runtime verification, possible-world reasoning, or safety-utility trade-offs are new. It documents a specific hard condition, a preregistered attempt to validate it, and the point where it failed in an end-to-end agent benchmark.
