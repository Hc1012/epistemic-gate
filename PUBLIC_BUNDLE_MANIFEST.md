# Public bundle manifest

This repository is a sanitized release derived from a private experiment workspace.

The public bundle contains exactly **59 allowlisted files**. The allowlist,
file-count check, credential scan, and byte-exact receipt checks are enforced by
`scripts/audit_public_bundle.py`.

## Included

- Generic Epistemic Gate source code.
- Synthetic fixtures and tests that contain no benchmark answers.
- Aggregate Kill Test 1B results.
- Frozen design, execution, and scoring documents.
- Public receipts and SHA-256 identifiers.
- A `.gitattributes` policy preserving the two receipt files as byte-exact CRLF artifacts.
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

The exclusion list is enforced by `.gitignore` and checked by
`scripts/audit_public_bundle.py`. The audit also requires these exact public
receipt hashes:

- `evidence/freeze_receipt.json`: `417c555d947303b4cad6b1d85b7ccad061c6eab861980bd72f1b9f91466eae6d`
- `evidence/full_run_receipt.json`: `f34172ae0dff70e9268619136867c069edd238105c255e8c1b5c02ca0cd6d1c2`
