import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import ts from 'typescript';

const source = await readFile(new URL('../src/services/resultStatus.ts', import.meta.url), 'utf8');
const js = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ESNext } }).outputText;
const { resultStatusLabel, qualityTierLabel, categoryLabel } = await import(
  `data:text/javascript;base64,${Buffer.from(js).toString('base64')}`
);

test('response status, quality tier, and category labels are truthful in Persian', () => {
  assert.match(resultStatusLabel('answered'), /مستند/);
  assert.match(resultStatusLabel('degraded_evidence_only'), /مدل موقتاً/);
  assert.match(resultStatusLabel('evidence_only'), /بخش‌های مرتبط/);
  assert.match(resultStatusLabel('insufficient_evidence'), /کافی یافت نشد/);
  assert.match(resultStatusLabel('ambiguous'), /جزئیات/);
  assert.match(resultStatusLabel('conflict'), /تعارض/);

  assert.match(qualityTierLabel('verified'), /بازبینی‌شده/);
  assert.match(qualityTierLabel('ocr_auto'), /OCR/);
  assert.match(categoryLabel('regulations'), /آیین‌نامه‌ها/);
});
