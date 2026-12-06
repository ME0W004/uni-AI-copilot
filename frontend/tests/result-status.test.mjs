import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import ts from 'typescript';

const source = await readFile(new URL('../src/services/resultStatus.ts', import.meta.url), 'utf8');
const js = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ESNext } }).outputText;
const { resultStatusLabel } = await import(`data:text/javascript;base64,${Buffer.from(js).toString('base64')}`);

test('response states do not present prepared or evidence results as generated answers', () => {
  assert.match(resultStatusLabel('prepared_example'), /آماده/);
  assert.match(resultStatusLabel('evidence_only'), /قطعه/);
  assert.match(resultStatusLabel('no_evidence'), /یافت نشد/);
  assert.match(resultStatusLabel('answered'), /مدل/);
  assert.match(resultStatusLabel('ambiguous'), /مبهم/);
  assert.match(resultStatusLabel('conflict'), /تعارض/);
  assert.match(resultStatusLabel('insufficient_evidence'), /کافی نیست/);
});
