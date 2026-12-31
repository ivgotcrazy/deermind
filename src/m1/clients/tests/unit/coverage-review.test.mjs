/** 从整体核对项补建任务时，只预填本版有效教材正文，分开主教学来源和跨章节复用出处。 */
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { build } from 'vite';

const entry = fileURLToPath(
  new URL('../../src/admin/features/materials/modelEditing.ts', import.meta.url),
);
const bundle = await build({
  configFile: false,
  logLevel: 'silent',
  build: { write: false, lib: { entry, formats: ['es'] }, minify: false },
});
const { code } = bundle[0].output[0];
const { approvalGaps, coverageSources, formatEvidence, reviewTitle } = await import(
  'data:text/javascript;base64,' + Buffer.from(code).toString('base64')
);

const node = (node_id, parent_id, node_kind) => ({
  node_id,
  parent_id,
  node_kind,
  content: { text: node_id },
});
const nodes = [
  node('unit', null, 'unit'),
  node('first', 'unit', 'section'),
  node('example', 'first', 'example'),
  node('second', 'unit', 'section'),
  node('group', 'second', 'group'),
  node('case', 'group', 'example'),
  node('method', 'case', 'solution'),
  node('empty', 'second', 'paragraph'),
  node('orphan', null, 'formula'),
];
nodes.find((n) => n.node_id === 'empty').content = null;
assert.deepEqual(
  coverageSources(nodes, ['absent', 'first', 'group', 'case', 'case', 'example', 'method']),
  { chapter_id: 'second', source_nodes: ['case', 'method'], reuse_nodes: ['example'] },
);
assert.equal(coverageSources(nodes, ['empty', 'orphan', 'unit', 'group', 'absent']), undefined);

const original = '核对教学覆盖 · 教材中的其他教学内容';
const names = new Map([
  ['case', '第 4 页 · 表格'],
  ['example', '第 6 页 · 方格图'],
]);
const label = (id) => names.get(id);
assert.equal(reviewTitle(original, ['case', 'method'], label), '核对教学覆盖 · 第 4 页 · 表格');
assert.equal(reviewTitle(original, ['example'], label), '核对教学覆盖 · 第 6 页 · 方格图');
assert.equal(reviewTitle(original, ['absent'], label), original);
assert.equal(reviewTitle('已有具体问题', ['case'], label), '已有具体问题');

const labels = new Map([
  ['n26', '第 4 页 · 表格'],
  ['n6', '第 4 页 · 长'],
]);
assert.equal(
  formatEvidence('教材 n26（含 n6、n999）列出 1÷1/3=1×3。', labels),
  '教材 「第 4 页 · 表格」（含 「第 4 页 · 长」、n999）列出 1÷1/3=1×3。',
);
const formulas = '2n26，n26 × n6，n6=3，$n6$，\\(n26\\)，n26_1，a_n6';
assert.equal(formatEvidence(formulas, labels), formulas);

// 核验要一次指出各问的缺项，选配图和其他小问的解法均不能代替本问必需材料。
const content = {
  structured: true,
  units: [
    {
      key: 'a',
      prompt: '看图计算',
      requires_source_image: true,
      responses: [{ key: 'value', kind: 'free' }],
      solutions: [{ origin: 'teacher', content: '按图列式' }],
    },
    {
      key: 'b',
      prompt: '解释理由',
      responses: [{ key: 'reason', kind: 'free' }],
      answer: '略',
      answer_basis: '说明依据',
    },
  ],
  pictures: [{ unit_key: 'a', usage: 'optional' }],
};
assert.deepEqual(approvalGaps(content), [
  '第 1 问缺少必要配图、参考答案、判定依据',
  '第 2 问缺少参考解法',
]);
content.units[0].answer = '2';
content.units[0].answer_basis = '列式正确';
content.pictures = [{ usage: 'required' }];
content.units[1].solutions = [{ origin: 'teacher', content: '用乘除互逆关系解释' }];
assert.deepEqual(approvalGaps(content), []);
assert.deepEqual(approvalGaps({ ...content, missing_materials: ['需核对表格'] }), ['需核对表格']);
