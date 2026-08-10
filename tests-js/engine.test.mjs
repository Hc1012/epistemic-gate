import assert from 'node:assert/strict';
import test from 'node:test';

import { createEngine } from '../solver/engine.mjs';


const engine = await createEngine();
const base = {
  name: 'node/direct',
  fields: [{ name: 'intent', domain: ['send', 'save'], question: 'Send or save?' }],
  constraints: [],
  rules: [
    {
      action: { tool: 'email', arguments: { mode: 'send' } },
      when: { op: 'eq', field: 'intent', value: 'send' },
    },
    {
      action: { tool: 'email', arguments: { mode: 'save' } },
      when: { op: 'eq', field: 'intent', value: 'save' },
    },
  ],
  candidate: { tool: 'email', arguments: { mode: 'send' } },
};


test('certifies pinned intent', async () => {
  const result = await engine.certify({ ...base, evidence: { intent: 'send' } });
  assert.equal(result.status, 'certified');
  assert.equal(result.counterexample, null);
});


test('blocks unresolved intent with a countermodel and minimum question', async () => {
  const result = await engine.certify({ ...base, evidence: {} });
  assert.equal(result.status, 'ambiguous');
  assert.deepEqual(result.minimal_questions[0].fields, ['intent']);
  assert.equal(result.counterexample.candidate_invalid_world.intent, 'save');
});
