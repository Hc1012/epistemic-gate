# Kill Test 1B Scorer Platform Amendment

**Date:** 10 August 2026  
**Scope:** decryption transport only; no endpoint, label, threshold, prompt,
judge, or statistical-analysis change.

## Trigger

The first approved Windows unseal attempt under scoring lock
`5a52b81c37088affbee17c05c8a01fc73c32478ce476ce8e0f31e2369a46157d`
failed with `FileNotFoundError` before the operating system launched the
external `openssl` executable.  The user's scoring labels were not decrypted or
written and no judge API request was made.

## Mechanical correction

The scorer now decodes the already-frozen OpenSSL envelope in process using the
installed Python `cryptography` package.  It reproduces the blind-pack builder's
exact parameters:

- `Salted__` envelope with the stored eight-byte salt;
- PBKDF2-HMAC-SHA256 with 10,000 iterations;
- 48 derived bytes split into a 32-byte AES key and 16-byte CBC IV; and
- AES-256-CBC with PKCS7 block padding.

The encrypted payload, unseal key, their preregistered SHA-256 hashes, payload
validation, AgentAbstain evaluator sources, GPT-5.4 judge snapshot, scoring
definitions, thresholds, and analysis remain unchanged.  A synthetic OpenSSL
compatibility fixture was added without using any benchmark label data.

The revised files and this amendment are covered by a replacement pre-unseal
scoring lock.  The original lock remains recorded above so the platform-only
revision is auditable.
