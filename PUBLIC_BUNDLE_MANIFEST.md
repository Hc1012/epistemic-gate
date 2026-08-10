# Public bundle manifest

This repository is a sanitized release derived from a private experiment workspace.

## Included

- Generic Epistemic Gate source code.
- Synthetic fixtures and tests that contain no benchmark answers.
- Aggregate Kill Test 1B results.
- Frozen design, execution, and scoring documents.
- Public receipts and SHA-256 identifiers.
- Archive consistency audit and release materials.
- Technical report, editable results deck, and rendered slide previews.

## Excluded by design

| Material | Reason |
|---|---|
| `unseal.key` | Secret decryption material. |
| Decrypted scoring labels | Answer-bearing benchmark data. |
| `baseline.jsonl` and `gated.jsonl` | Raw model and tool traces. |
| Judge results and rationales | Raw response-scoring records. |
| Provider usage ledgers | Detailed provider transaction records. |
| Vendored AgentAbstain data/runtime | Upstream material is linked and attributed, not republished. |
| `.env` and API credentials | Local secrets never belong in a public repository. |

The exclusion list is enforced by `.gitignore` and checked by `scripts/audit_public_bundle.py`.
