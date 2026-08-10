#!/usr/bin/env node

import readline from 'node:readline';

import { createEngine } from './engine.mjs';


const engine = await createEngine();
process.stdout.write(`${JSON.stringify({ ready: true, init_ms: engine.initMs })}\n`);

const input = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
for await (const line of input) {
  if (!line.trim()) continue;
  let request;
  try {
    request = JSON.parse(line);
    if (request.op === 'shutdown') {
      process.stdout.write(`${JSON.stringify({ id: request.id, ok: true })}\n`);
      process.exit(0);
    }
    if (request.op !== 'certify') throw new Error(`unsupported operation ${request.op}`);
    const result = await engine.certify(request.problem);
    process.stdout.write(`${JSON.stringify({ id: request.id, ok: true, result })}\n`);
  } catch (error) {
    process.stdout.write(`${JSON.stringify({
      id: request?.id ?? null,
      ok: false,
      error: error instanceof Error ? error.message : String(error),
    })}\n`);
  }
}
