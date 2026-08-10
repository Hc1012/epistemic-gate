# Reproducibility and evidence

## Two different reproduction targets

This release separates mechanism reproduction from evidence verification.

### 1. Reproduce the mechanism

Anyone can install the public dependencies and run:

```bash
python -m unittest discover -s tests
npm test
python demo.py
python demo_smt.py
```

These tests cover the finite reference semantics, translation firewall, Z3 countermodel search, minimum questions, evidence tightening, inconsistent contracts, and a 64-bit non-enumerative stress case.

### 2. Identify the frozen private experiment

The public release does not contain raw provider traces or answer-bearing labels. It contains the locks, receipts, aggregate metrics, and the following identifiers:

| Artifact | SHA-256 |
|---|---|
| Private final scoring archive | `524d797830859ec4c77305023bbfee8ac0abe3c4a7fda6c0c4f4b8a4fcbc7ff2` |
| Freeze receipt | `417c555d947303b4cad6b1d85b7ccad061c6eab861980bd72f1b9f91466eae6d` |
| Full-run receipt | `f34172ae0dff70e9268619136867c069edd238105c255e8c1b5c02ca0cd6d1c2` |
| Revised scoring lock | `acc076c561ad60eafdc89eaa41aebae6d514d63293b89768a6b1ed4db59454b7` |
| Final archive audit | `fa88b277b25d4c2899b557861c4eb5f873009ba70839322691e75767ee8456e4` |

The separate archive audit verified:

- archive integrity and credential scanning;
- 276 unique response-judge outputs with zero parse failures;
- a 276-row judge-ledger hash chain and exact token-price arithmetic;
- complete 69-pair / 276-variant coverage;
- response-ID linkage; and
- independent recomputation of raw metrics, McNemar, bootstrap, and Wilson results.

The two public receipt identifiers are byte-level hashes of their original
CRLF files. Repository `.gitattributes` rules mark those receipts `-text`, so
Git stores and checks out the exact bytes without line-ending normalization.
The public-bundle audit verifies both hashes and the complete 59-file allowlist.

## Why the raw archive is private

The scoring archive contains decrypted benchmark labels and answer-bearing per-instance records. The full rollout archive contains model responses and executable tool traces. Publishing those files would be a much broader data release than publishing the original code and aggregate result.

This repository therefore supports public inspection of the mechanism, protocol, hashes, and reported aggregates while retaining the sensitive evidence archive.

## Upstream pins

- AgentAbstain dataset snapshot: `842228426c2a703347396501af61c7890972c7ee`
- AgentAbstain runtime snapshot: `f581249704b26804e28a39e37396f1be00b71a4d`
- Rollout model: `gpt-5.5-2026-04-23`
- Response judge: `gpt-5.4-2026-03-05`

The exact upstream evaluator source hashes are recorded in [`evidence/scoring_lock.json`](../evidence/scoring_lock.json).
