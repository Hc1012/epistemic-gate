# Third-Party Notices

## AgentAbstain

The private evaluation workspace used a pinned AgentAbstain dataset snapshot and
runtime snapshot to construct the Kill Test 1B evaluation. This public repository
redistributes neither the AgentAbstain dataset/runtime nor the private encrypted
evaluation pack. It contains only original Epistemic Gate code, synthetic public
fixtures, aggregate results, public protocol documents, and non-answer-bearing
locks and receipts, as described in
[`PUBLIC_BUNDLE_MANIFEST.md`](PUBLIC_BUNDLE_MANIFEST.md) and
[`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md).

- Project: <https://agentabstain.github.io/>
- Dataset: <https://huggingface.co/datasets/antiquality/agentabstain>
- Runtime source: <https://github.com/AntiQuality/agentabstain>
- Dataset revision used: `842228426c2a703347396501af61c7890972c7ee`
- Runtime revision used: `f581249704b26804e28a39e37396f1be00b71a4d`
- Dataset license: CC BY 4.0
- Runtime license: MIT

AgentAbstain's authors do not endorse Epistemic Gate. The pinned revisions used
by the private experiment are recorded publicly in
[`evidence/scoring_lock.json`](evidence/scoring_lock.json).

## Z3

The public bundle does not vendor or redistribute Z3. Its locked
[`z3-solver`](package-lock.json) dependency is downloaded from the npm registry
when a user installs the Node dependencies. Z3 is provided under its upstream
license; see <https://github.com/Z3Prover/z3>.
