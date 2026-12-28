import test from 'node:test';
import assert from 'node:assert/strict';
import { readResearchStream } from '../src/api.js';

const final = { type: 'done', status: 'answered', answer: 'न्याय', citations: [] };
const frame = event => 'data: ' + JSON.stringify(event) + '\r\n\r\n';
function packets(text, width = 1) {
  const data = new TextEncoder().encode(text);
  return new ReadableStream({
    start(controller) {
      for (let i = 0; i < data.length; i += width) controller.enqueue(data.slice(i, i + width));
      controller.close();
    }
  });
}

test('UTF-8 characters, CRLF frame boundaries and coalesced events survive transport chunks', async () => {
  for (const width of [1, 9, 1024]) {
    const events = [];
    const text = ': keep-alive\r\n\r\n' + frame({ type: 'sources', data: [] }) + frame(final);
    assert.deepEqual(await readResearchStream(packets(text, width), e => events.push(e.type)), final);
    assert.deepEqual(events, ['sources']);
  }
});
test('multiline data combines into one event', async () => {
  const text = 'data: {"type":"done",\ndata: "status":"partial","answer":"Excerpt","citations":[]}\n\n';
  assert.equal((await readResearchStream(packets(text))).status, 'partial');
});
test('incomplete streams and malformed responses cannot yield a final answer', async () => {
  for (const text of ['', frame({type:'token',content:'Provisional'}), 'data: nope\n\n',
    frame({type:'done'}), frame({type:'error'}), frame(null)]) {
    await assert.rejects(() => readResearchStream(packets(text)));
  }
});
test('completion releases the connection without waiting for server EOF', async () => {
  let cancelled = false;
  const stream = new ReadableStream({
    start(controller) { controller.enqueue(new TextEncoder().encode(frame(final))); },
    cancel() { cancelled = true; }
  });
  assert.deepEqual(await readResearchStream(stream), final);
  assert.equal(cancelled, true);
});
