/** 仅以本地响应驱动正式识别客户端，核对勾选、修订和重试，不上传任何照片。 */
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';
import { createSSRApp, watch } from 'vue';
import { renderToString } from 'vue/server-renderer';

const server = await createServer({
  root: fileURLToPath(new URL('../../', import.meta.url)),
  configFile: false,
  optimizeDeps: { noDiscovery: true },
  server: { middlewareMode: true, hmr: false, watch: null },
});
const original = globalThis.fetch;
const originalTimeout = AbortSignal.timeout;
try {
  const { eligible, useRecognition } = await server.ssrLoadModule(
    '/src/student/features/mistakes/useRecognition.ts',
  );
  const first = {
    candidate_id: 'one',
    revision: 2,
    state: 'ready',
    scope_decision: 'in_course',
    gaps: [],
    card: { stem: 'm' },
  };
  const pending = { ...first, candidate_id: 'two', scope_decision: 'uncertain' };
  assert.equal(eligible(first), true);
  assert.equal(eligible(pending), true);
  for (const change of [
    { state: 'confirmed' },
    { state: 'failed' },
    { state: 'running' },
    { gaps: ['缺图'] },
    { card: null },
    { scope_decision: 'outside' },
  ])
    assert.equal(eligible({ ...first, ...change }), false);

  const batch = { batch_id: 'batch', state: 'open', candidates: [first, pending] };
  const jobs = [{ work_id: 'job', state: 'completed', issues: [] }];
  const confirms = [];
  const registrations = [];
  const uploads = [];
  let accepted = 0;
  let recognitions = 0;
  let shown = 0;
  // 仅缩短测试里的请求时限，让首次上传在未收到响应的情况下超时。
  AbortSignal.timeout = () => originalTimeout(80);
  globalThis.fetch = async (path, request) => {
    assert.equal(request.headers['X-Study-Page'], 'tab');
    assert.equal(request.headers['X-Expected-Session'], 'session');
    request.signal.throwIfAborted();
    if (path.endsWith('/images')) {
      registrations.push(JSON.parse(request.body));
      return Response.json({ image_id: 'original', uploaded: false });
    }
    if (request.method === 'PUT') {
      uploads.push({ path, file: request.body });
      if (uploads.length === 1)
        return new Promise((_, reject) =>
          request.signal.addEventListener('abort', () => reject(request.signal.reason), {
            once: true,
          }),
        );
      return Response.json({ image_id: 'original', uploaded: true });
    }
    if (path.endsWith('/recognitions')) {
      recognitions++;
      return Response.json(jobs[0], { status: 202 });
    }
    if (path.endsWith('/confirm')) {
      confirms.push(JSON.parse(request.body));
      if (confirms.length === 1) throw new Error('测试断网');
      return Response.json({
        results: [
          { candidate_id: 'one', revision: 2, status: 'added' },
          { candidate_id: 'two', revision: 2, status: 'failed' },
        ],
      });
    }
    return Response.json({ ...batch, jobs });
  };
  let upload;
  const app = createSSRApp({
    setup() {
      upload = useRecognition(
        'scope',
        { session_id: 'session', csrf_token: 'csrf' },
        () => assert.fail('unexpected busy'),
        () => shown++,
      );
      return () => null;
    },
  });
  app.provide('study-page', { 'X-Study-Page': 'tab' });
  await renderToString(app);
  const idle = () =>
    new Promise((resolve, reject) => {
      const stop = watch(upload.busy, (busy) => {
        if (busy) return;
        clearTimeout(timeout);
        stop();
        resolve();
      });
      const timeout = setTimeout(() => {
        stop();
        reject(new Error('未收到识别或收录结果'));
      }, 8000);
    });
  const file = new File(['image'], 'image.jpg', { type: 'image/jpeg' });
  upload.recognize(file, () => accepted++);
  await idle();
  assert.match(upload.error.value, /超时/);
  assert.equal(accepted, 0);
  assert.equal(recognitions, 0);
  assert.equal(uploads.length, 1);
  upload.retry.value();
  await idle();
  assert.equal(accepted, 1);
  assert.equal(registrations.length, 2);
  assert.deepEqual(registrations[0], registrations[1]);
  assert.equal(uploads.length, 2);
  assert.deepEqual(uploads[0], uploads[1]);
  assert.equal(uploads[1].file, file);
  assert.equal(recognitions, 1);
  assert.equal(upload.chosen.value.length, 0);
  upload.selected.value.set('one', 1);
  assert.equal(upload.chosen.value.length, 0);
  upload.selected.value.set('one', 2);
  upload.selected.value.set('two', 2);
  upload.confirm();
  await idle();
  upload.retry.value();
  await idle();
  assert.equal(shown, 1);
  assert.deepEqual(confirms[0], confirms[1]);
  assert.deepEqual(confirms[0].selected, [
    { candidate_id: 'one', revision: 2 },
    { candidate_id: 'two', revision: 2 },
  ]);
  assert.deepEqual(
    upload.chosen.value.map((q) => q.candidate_id),
    ['two'],
  );
  await upload.close();
  assert.equal(upload.chosen.value.length, 0);
} finally {
  globalThis.fetch = original;
  AbortSignal.timeout = originalTimeout;
  await server.close();
}
