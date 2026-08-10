# Kill Test 1B Pre-Run Amendment

**Date:** 8 August 2026  
**Prior design-lock SHA-256:**
`8e99bd06bf3a07279b8e1c5cfa807007405b9a45a4108992e78428d0c9b8683f`

No model rollout and no scoring-label decryption occurred under the prior lock.
The workspace had no configured OpenAI credential, and no API usage ledger or
rollout output existed when this amendment was made.

## Reason

The frozen translator prompt described known arguments without the provenance
fields required by the already-frozen response schema and deterministic parser.
That representational mismatch could cause otherwise valid translations to fail
closed for an implementation reason unrelated to the research question.

## Narrow correction

- The translator prompt now names the exact four parser-accepted argument forms,
  including instruction quotes, validated evidence references, and schema
  defaults.
- The provider-boundary pilot runner, cost guard, dependency pins, and tests are
  included in the superseding design lock.
- The run manifest records the fixed reasoning and Responses API configuration.

The dataset, opaque order, sealed labels, gate algorithm, prompts for the two
agent arms, metrics, sensitivity stratum, and continue/kill thresholds are
unchanged. The superseding hash is stored in `benchmarks/kt1b/design_lock.json`
and the blind-pack manifest.
