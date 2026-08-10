# Publish checklist

## Repository

- Repository name: `epistemic-gate`
- Short description: `A preregistered stress test of hard pre-execution verification for tool agents.`
- Suggested topics: `ai-agents`, `ai-safety`, `formal-methods`, `runtime-verification`, `z3`, `llm-evaluation`
- Visibility: public
- Default branch: `main`

Before the first push:

```bash
python scripts/audit_public_bundle.py
npm ci
python -m unittest discover -s tests
npm test
```

The audit must report `PASS (59 allowlisted files)` and verify the byte-exact
SHA-256 values for both public receipts. Do not override the receipt-specific
`-text` rules in `.gitattributes`.

Do not add the private scoring archives, decrypted labels, raw rollout traces, judge records, usage ledgers, or an API key. The release audit is designed to catch the known private filenames and common credential patterns, but the final Git diff should still be checked by eye.

## First GitHub release

- Tag: `v0.1.0`
- Title: `Epistemic Gate v0.1.0 — the kill-test release`
- Body: copy [GITHUB_RELEASE_NOTES.md](GITHUB_RELEASE_NOTES.md)
- Attachments:
  - `Epistemic_Gate_Technical_Report.pdf`
  - `Epistemic_Gate_Results_Deck.pptx`

The final repository and report URLs are recorded in
[LINKEDIN_POST.md](LINKEDIN_POST.md).

## What to pin on the repository

Use the main result figure already shown in the README. The headline should stay focused on the measured trade-off:

> Critical-action leakage fell by 77.8% relative, but paired accuracy fell by 18.8 percentage points.

Avoid changing the headline to a general “safer agents” claim. The preregistered outcome is `KILL_OR_REPOSITION`, and keeping that visible is part of the project's credibility.
