/** 题卡和后台预览均须展示真实表格，题干不能启用任意 HTML 或链接。 */
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import vue from '@vitejs/plugin-vue';
import { createServer } from 'vite';
import { h } from 'vue';
import { renderToString } from 'vue/server-renderer';

const server = await createServer({
  root: fileURLToPath(new URL('../../', import.meta.url)),
  configFile: false,
  plugins: [vue()],
  optimizeDeps: { noDiscovery: true },
  server: { middlewareMode: true, hmr: false, watch: null },
});
try {
  const { default: Text } = await server.ssrLoadModule('/src/shared/QuestionText.vue');
  const render = (text) => renderToString(h(Text, { text }));
  const card = await render(
    '填表\n\n| 宽 | 长 |\n| --- | --- |\n| 1/3 |  |\n\n| 甲 | 乙 |\n| --- | --- |\n| ★ | ○ |',
  );
  assert.equal(card.match(/<table>/g)?.length, 2);
  assert.equal(card.match(/<td>/g)?.length, 4);
  assert.match(card, /<mfrac>/);
  assert.match(card, /<td>★<\/td>/);
  assert.doesNotMatch(card, /---/);
  const unsafe = await render(
    '| 甲 | 乙 |\n| --- | --- |\n| <img src=x> | [链接](https://example.com) |',
  );
  assert.doesNotMatch(unsafe, /<img|<a\b/);
  assert.match(unsafe, /&lt;img/);
  assert.match(await render('第一行\n___  |  ___'), /第一行\n___ {2}\| {2}___/);
  const feedback = await render(
    '除以 6 等于乘 $\\frac{1}{6}$：$\\frac{2}{5}\\times\\frac{1}{6}=\\frac{1}{15}$。',
  );
  assert.equal(feedback.match(/<mfrac>/g)?.length, 4);
  assert.doesNotMatch(feedback, /\$/);
  // 模型在 JSON 中少写一个反斜杠，解码后出现换页符。同一条反馈可能同时含两种编码。
  const normal = '图一是 $\\frac{5}{10}$，除以 5 得 $\\frac{1}{10}$。';
  const mixedEscapes = '图一是 $\frac{5}{10}$，除以 5 得 $\\frac{1}{10}$。';
  assert.equal(await render(mixedEscapes), await render(normal));
  const { readTutorText } = await server.ssrLoadModule(
    '/src/student/features/conversation/tutorMarkdown.ts',
  );
  assert.deepEqual(readTutorText(mixedEscapes), readTutorText(normal));
  assert.match(await render('价格 $5，找回 $1。'), /价格 \$5，找回 \$1。/);

  // 同一设问的列举只改变阅读布局，不能改变提交结构。
  const { default: Delivery } = await server.ssrLoadModule('/src/shared/DeliveredQuestion.vue');
  // 错题本只读原题不含作答，检测历史仍需标记当时未填写的空位。
  const blankCard = {
    question_type: 'fill',
    stem: '',
    questions: [
      { key: 'q1', prompt: '1/2 ÷ 2 = {{r1}}', responses: [{ key: 'r1', kind: 'blank' }] },
    ],
  };
  const blank = (original) =>
    renderToString(
      h(Delivery, {
        card: blankCard,
        button: 'button',
        field: 'textarea',
        readonly: true,
        original,
        submitted: original ? undefined : [],
      }),
    );
  const original = await blank(true);
  assert.match(original, /aria-label="第 1 空"/);
  assert.doesNotMatch(original, /未填写|\{\{r1\}\}|<input|<textarea|提交作答/);
  assert.match(await blank(false), /未填写/);

  const delivery = (prompts, submitted) =>
    renderToString(
      h(Delivery, {
        card: {
          stem: '请阅读推导。',
          question_type: 'solution',
          questions: prompts.map((prompt, i) => ({
            key: String(i + 1),
            prompt,
            responses: [{ key: 'value', kind: 'free' }],
          })),
        },
        button: 'button',
        field: 'textarea',
        readonly: !!submitted,
        submitted,
      }),
    );
  const grouped = await delivery([
    '说明依据：为什么能得到 2/3；为什么两边同乘；为什么能代入。再说明：有何条件？',
  ]);
  assert.equal(grouped.match(/<li\b/g)?.length, 3);
  assert.equal(grouped.match(/<textarea\b/g)?.length, 1);
  assert.match(grouped, /<mfrac>/);
  assert.match(grouped, /再说明：有何条件/);
  const list = await delivery(['解释原因：\n- 先看 2/3\n- 再看 <img src=x>\n最后写出结论。']);
  assert.equal(list.match(/<li\b/g)?.length, 2);
  assert.doesNotMatch(list, /<img/);
  assert.match(list, /最后写出结论/);
  const single = await delivery(['填一填：1/2；2/3；3/4。你的发现是什么？为什么？']);
  assert.doesNotMatch(single, /<li\b/);
  assert.equal(single.match(/<textarea\b/g)?.length, 1);
  const questions = ['求甲的数量。', '根据上一问求乙的数量。'];
  const multi = await delivery(questions);
  assert.equal(multi.match(/<textarea\b/g)?.length, 2);
  assert.match(
    multi,
    /求甲的数量。[\s\S]*第 1 问作答[\s\S]*根据上一问求乙的数量。[\s\S]*第 2 问作答/,
  );
  const done = await delivery(questions, [
    { unit_key: '2', responses: [{ key: 'value', value: [{ type: 'text', value: '24' }] }] },
    { unit_key: '1', responses: [{ key: 'value', value: null }] },
  ]);
  assert.match(done, /求甲的数量。[\s\S]*未作答[\s\S]*根据上一问求乙的数量。[\s\S]*24/);
  assert.doesNotMatch(done, /<textarea\b/);

  const { classify, missingResponses, answerCapacity, confirmedAnswer } =
    await server.ssrLoadModule('/src/shared/questionResponses.ts');
  assert.equal(classify([{ responses: [] }]), null);
  const kinds = ['blank', 'boolean', 'single', 'multiple', 'free'];
  for (let mask = 1; mask < 32; mask++) {
    const responses = kinds.filter((_, i) => mask & (1 << i)).map((kind) => ({ kind }));
    const expected = { 1: 'fill', 2: 'judge', 4: 'choice', 8: 'choice', 12: 'choice' }[mask];
    assert.equal(classify([{ responses }]), expected ?? 'solution');
  }
  const mixed = {
    unit_key: 'u',
    responses: [false, '0', null, null].map((value, i) => ({ key: 'r' + i, value })),
    image_ids: ['photo'],
    image_targets: { photo: ['r2'] },
  };
  assert.deepEqual(missingResponses([mixed]), [{ unit_key: 'u', response_key: 'r3' }]);
  assert.deepEqual(missingResponses([{ ...mixed, image_targets: {} }]), []);
  const draft = Array.from({ length: 100 }, (_, i) => ({
    unit_key: String(i).padStart(36, '0'),
    responses: [{ key: 'r'.repeat(36), value: false }],
    image_ids: [],
    image_targets: {},
  }));
  assert.equal(answerCapacity([], draft).bytes, 24000 - 16157);
  for (const row of draft.slice(1)) row.responses[0].value = null;
  assert.equal(answerCapacity([], draft).bytes, 24000 - 26613);

  // 与服务端共用同一双空样例。未传照片字段时，计量、签名仍须包括默认值。
  const use = { owner: 'interaction', type: 'task_use', id: 'abc' };
  const two = {
    unit_key: 'q',
    responses: [
      { key: 'a', value: '0' },
      { key: 'b', value: null },
    ],
  };
  const defaults = { ...two, image_ids: [], image_targets: {} };
  const signed = await confirmedAnswer(use, [two]);
  assert.deepEqual(signed, await confirmedAnswer(use, [defaults]));
  assert.equal(
    signed.confirmed_digest,
    'c2214a14bf77e3d50eb65a0238e1c287a43fac765cb0461810ec009cbb934eed',
  );
  assert.equal(answerCapacity([], [two]).bytes, 24000 - Buffer.byteLength(JSON.stringify(signed)));
  assert.deepEqual(answerCapacity([], [two]), answerCapacity([], [defaults]));
  const { default: Blanks } = await server.ssrLoadModule('/src/shared/BlankPrompt.vue');
  for (const whole of [false, true]) {
    const html = await renderToString(
      h(Blanks, {
        input: 'input',
        question: {
          prompt: '{{a}}、{{b}}',
          responses: ['a', 'b'].map((key) => ({ key, kind: 'blank' })),
        },
        part: {
          responses: ['a', 'b'].map((key) => ({ key, value: null })),
          image_ids: ['photo'],
          image_targets: whole ? {} : { photo: ['a'] },
        },
        disabled: true,
        readonly: true,
      }),
    );
    assert.match(html, /data-response="a"[^>]*>见照片/);
    assert.match(html, whole ? /data-response="b"[^>]*>见照片/ : /data-response="b"[^>]*>未填写/);
  }
} finally {
  await server.close();
}
