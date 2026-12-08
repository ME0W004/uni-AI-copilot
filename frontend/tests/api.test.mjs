import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import ts from 'typescript';

const source = await readFile(new URL('../src/services/api.ts', import.meta.url), 'utf8');
const js = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ESNext } }).outputText;
const { sendQuery, streamQuery } = await import(
  `data:text/javascript;base64,${Buffer.from(js).toString('base64')}`
);

test('HTTP failures and offline errors reject cleanly', async () => {
  const original = globalThis.fetch;
  try {
    globalThis.fetch = async () => new Response('', { status: 503 });
    await assert.rejects(sendQuery({ query: 'test' }));
    globalThis.fetch = async () => {
      throw new TypeError('offline');
    };
    await assert.rejects(sendQuery({ query: 'test' }));
  } finally {
    globalThis.fetch = original;
  }
});

test('a malformed successful response is rejected', async () => {
  const original = globalThis.fetch;
  try {
    globalThis.fetch = async () => Response.json({ answer: 'incomplete' });
    await assert.rejects(sendQuery({ query: 'test' }));
  } finally {
    globalThis.fetch = original;
  }
});

test('rate limit 429 and model quota errors show Persian messages', async () => {
  const original = globalThis.fetch;
  try {
    globalThis.fetch = async () => Response.json({ detail: 'rate_limit_exceeded' }, { status: 429 });
    await assert.rejects(sendQuery({ query: 'test' }), /بیش از حد/);

    globalThis.fetch = async () => Response.json({ detail: 'model_quota' }, { status: 503 });
    await assert.rejects(sendQuery({ query: 'test', mode: 'generate' }), /سهمیه/);
  } finally {
    globalThis.fetch = original;
  }
});

test('streamQuery parses SSE stage, citations, delta, and done events', async () => {
  const original = globalThis.fetch;
  const encoder = new TextEncoder();
  const sseBody = [
    'event: stage\ndata: {"stage":"retrieving"}\n\n',
    'event: citations\ndata: {"citations":[{"document_id":"DOC-1","document_title":"عنوان","relevant_excerpt":"متن"}]}\n\n',
    'event: delta\ndata: {"text":"سلام "}\n\n',
    'event: delta\ndata: {"text":"[1]"}\n\n',
    'event: done\ndata: {"request_id":"r1","status":"answered","query":"سوال","normalized_query":"سوال","answer":"سلام [1]","citations":[{"document_id":"DOC-1","document_title":"عنوان","relevant_excerpt":"متن"}],"abstention":false,"confidence":null}\n\n',
  ].join('');

  try {
    globalThis.fetch = async () =>
      new Response(
        new ReadableStream({
          start(controller) {
            controller.enqueue(encoder.encode(sseBody));
            controller.close();
          },
        }),
        { status: 200, headers: { 'Content-Type': 'text/event-stream' } }
      );

    const stages = [];
    let streamed = '';
    let citationCount = 0;
    const finalPayload = await streamQuery(
      { query: 'سوال' },
      {
        onStage: (s) => stages.push(s),
        onCitations: (c) => {
          citationCount = c.length;
        },
        onDelta: (d) => {
          streamed += d;
        },
      }
    );
    assert.deepEqual(stages, ['retrieving']);
    assert.equal(citationCount, 1);
    assert.equal(streamed, 'سلام [1]');
    assert.equal(finalPayload.request_id, 'r1');
  } finally {
    globalThis.fetch = original;
  }
});
