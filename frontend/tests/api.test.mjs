import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import ts from 'typescript';

const source = await readFile(new URL('../src/services/api.ts', import.meta.url), 'utf8');
const js = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ESNext } }).outputText;
const { sendQuery } = await import(`data:text/javascript;base64,${Buffer.from(js).toString('base64')}`);

test('HTTP failures are not turned into prepared answers', async () => {
  const original = globalThis.fetch;
  try {
    globalThis.fetch = async () => new Response('', { status: 503 });
    await assert.rejects(sendQuery({ query: 'test' }));
    globalThis.fetch = async () => { throw new TypeError('offline'); };
    await assert.rejects(sendQuery({ query: 'test' }));
  } finally { globalThis.fetch = original; }
});

test('a malformed successful response is rejected', async () => {
  const original = globalThis.fetch;
  try {
    globalThis.fetch = async () => Response.json({ answer: 'incomplete' });
    await assert.rejects(sendQuery({ query: 'test' }));
  } finally { globalThis.fetch = original; }
});

test('model quota failures are shown explicitly', async () => {
  const original = globalThis.fetch;
  try {
    globalThis.fetch = async () => Response.json({ detail: 'model_quota' }, { status: 503 });
    await assert.rejects(sendQuery({ query: 'test', mode: 'generate' }), /سهمیه/);
  } finally { globalThis.fetch = original; }
});
