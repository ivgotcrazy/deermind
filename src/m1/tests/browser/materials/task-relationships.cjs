// 用真实的工作台抽屉和隔离的内存草稿检查多任务编辑。无需账号，不连接教材或集群。
const assert = require('node:assert/strict');
const path = require('node:path');
const { mkdtempSync, rmSync } = require('node:fs');
const { tmpdir } = require('node:os');
const { createRequire } = require('node:module');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '../../../clients');
const client = createRequire(path.join(root, 'package.json'));
const load = (name) => import(pathToFileURL(client.resolve(name)));
const button = (scope, name) => scope.getByRole('button', { name, exact: true });

const fixture = `
  import { createApp, h, ref } from 'vue';
  import 'element-plus/dist/index.css';
  import { ElButton as Action, ElSelect as Choice } from 'element-plus';
  import Disclosure from '/src/admin/components/AdminDisclosure.vue';
  import { clientControls } from '/src/shared/ui/clientControls';
  import Editor from '/src/admin/features/materials/TeachingTaskEditor.vue';
  const nodes = ['第一单元','分组示例'].map((text,i) => ({
    node_id: String(i), node_kind:i ? 'paragraph':'unit', parent_id:i?'0':null,
    content:{text}, covered_page_ids:[], sibling_order:i
  }));
  const knowledge = ['份数','计算法则'].map((name,i)=>({
    name,key:'k'+i,meaning:'含义',applicability:'适用条件'
  }));
  const tasks = ['解释份数','求份数','法则计算','综合应用'].map((name,i)=>({
    name,key:'t'+i,task_type:i===3?'composite':'knowledge',
    chapter_id:'0',source_nodes:['1'],knowledge_key:i===3?null:i===2?'k1':'k0',
    description:'描述'+name, expected_output:'',completion_conditions:'算对',
    requirements:[{id:'r',text:'算对'}], assessment_requirements:{understanding:null, transfer:null}
  }));
  tasks[3].related_knowledge=[{knowledge_key:'k0',reason:'辨认份数',source_nodes:['1']}];
  tasks[3].prerequisites=[{task_key:'t0',reason:'解释分组',source_nodes:['1']}];
  const edition=ref({status:'draft',teaching:{knowledge,tasks},reviews:[
    {key:'r',kind:'model',title:'检查任务差异',detail:'对比表现',task_keys:['t0','t1'],node_ids:['1']}
  ]});
  window.model=edition;
  window.writes=0;
  createApp({render:()=>h(Editor,{tree:{nodes,pages:[]},edition:edition.value,session:{},
    saveReview:async command=>{
      if(command.review_key!=='single') throw Error('不可直接关闭联合核对');
      window.removed=command.teaching.tasks.map(t=>t.key);
    },
    save:async teaching=>{
      if(window.rejectSave) throw Error('模拟保存失败');
      edition.value={...edition.value,teaching:JSON.parse(JSON.stringify(teaching))};
      window.writes++;
    }
  })}).provide(clientControls,{ Action, Choice, Disclosure }).mount('#app');
`;

async function check(page) {
  const drawer = page.locator('.task-drawer');
  const list = page.locator('.knowledge-list');
  await page.getByRole('tab', { name: '任务', exact: true }).click();
  await button(page, '新增知识与首项任务').click();
  await button(drawer, '取消').click();
  await drawer.waitFor({ state: 'hidden' });
  await page.getByRole('tab', { name: '知识', exact: true }).click();
  assert.equal(await page.evaluate(() => window.writes), 0);
  await button(list, '份数').click();
  await drawer
    .getByRole('button', { name: /待核对/ })
    .first()
    .click();
  await button(drawer, '返回上一项').click();
  await drawer.getByRole('heading', { name: '直接考查 · 2' }).waitFor();
  await drawer.getByRole('heading', { name: '教学中运用 · 1' }).waitFor();
  await button(drawer, '解释份数').click();
  const relations = drawer.locator('.relationships');
  await relations.getByText(/将此项作为前置的任务/).click();
  await button(relations, '综合应用').click();
  await button(relations, '解释份数').waitFor();
  await relations
    .getByRole('button', { name: /分组示例/ })
    .first()
    .click();
  const original = page.getByRole('dialog', { name: '对照教材原页' });
  await original.waitFor();
  await page.keyboard.press('Escape');
  await original.waitFor({ state: 'hidden' });
  await button(drawer, '返回上一项').click();
  await button(drawer, '删除').click();
  await drawer.getByRole('alert').filter({ hasText: '综合应用' }).waitFor();
  await button(drawer, '返回上一项').click();
  await button(drawer, '求份数').click();
  await button(relations, '份数').click();
  await button(drawer, '返回上一项').click();
  await button(drawer, '检查任务差异').click();
  assert.equal(await button(drawer, '移出这项任务').count(), 0);
  await button(drawer, '编辑').click();
  await relations.getByText('综合任务', { exact: true }).click();
  await button(relations, '移除直接考查关系').click();
  await relations.getByText('知识任务', { exact: true }).click();
  async function choose(label, name, multiple = true) {
    const field = drawer.getByRole('combobox', { name: label, exact: true });
    await field.press('ArrowDown');
    const menu = page.locator('#' + (await field.getAttribute('aria-controls')));
    await menu.getByRole('option', { name, exact: typeof name === 'string' }).click();
    if (multiple) await page.keyboard.press('Escape');
  }
  await choose('核心知识', '份数', false);
  await choose('关联知识', '计算法则');
  await button(drawer, '保存草稿').click();
  await drawer.getByText('请填写教学理由。').waitFor();
  const reason = drawer.getByLabel('关联知识教学理由');
  await reason.fill('运用乘倒数');
  await drawer.getByText('请至少选择一处教材依据。').waitFor();
  await choose('关联知识教材依据', /分组示例/);
  await choose('核心知识', '计算法则', false);
  await drawer.getByText(/调整后剩 1 项/).waitFor();
  await drawer.getByText(/调整后共 2 项/).waitFor();
  await button(drawer, '保存草稿').click();
  await drawer.getByRole('alert').filter({ hasText: '不能重复关联' }).waitFor();
  assert.equal(await reason.inputValue(), '运用乘倒数');
  await choose('核心知识', '份数', false);
  await choose('前置任务', '法则计算');
  await drawer.getByLabel('前置任务教学理由').fill('需要先会计算');
  await choose('前置任务教材依据', /分组示例/);
  await page.evaluate(() => (window.rejectSave = true));
  await button(drawer, '保存草稿').click();
  await drawer.getByText('模拟保存失败').waitFor();
  assert.equal(await reason.inputValue(), '运用乘倒数');
  assert.equal(await page.evaluate(() => window.writes), 0);
  await page.evaluate(() => (window.rejectSave = false));
  await button(drawer, '保存草稿').click();
  await drawer.getByText('运用乘倒数', { exact: true }).waitFor();
  const task = await page.evaluate(() => window.model.value.teaching.tasks[1]);
  assert.deepEqual(task.related_knowledge, [
    { knowledge_key: 'k1', reason: '运用乘倒数', source_nodes: ['1'] },
  ]);
  assert.deepEqual(task.prerequisites, [
    { task_key: 't2', reason: '需要先会计算', source_nodes: ['1'] },
  ]);
  await page.evaluate(() => {
    window.model.value.reviews.push({
      key: 'single',
      kind: 'model',
      title: '核对份数范围',
      detail: '只核对这一项',
      task_keys: ['t1'],
      node_ids: ['1'],
    });
  });
  await button(drawer, '核对份数范围').click();
  await button(drawer, '移出这项任务').click();
  await button(drawer, '确认移出并完成核对').click();
  await page.waitForFunction(() => window.removed);
  assert.deepEqual(await page.evaluate(() => window.removed), ['t0', 't2', 't3']);
  await button(drawer, '删除').click();
  const confirm = page.getByRole('dialog', { name: '确认删除' });
  await button(confirm, '删除').click();
  await page.waitForFunction(() => window.writes === 2);
  const saved = await page.evaluate(() => window.model.value.teaching);
  assert.deepEqual(
    saved.tasks.map((t) => t.key),
    ['t0', 't2', 't3'],
  );
  assert.deepEqual(
    saved.knowledge.map((k) => k.key),
    ['k0', 'k1'],
  );
  await drawer.waitFor({ state: 'hidden' });
  await button(list, '计算法则').click();
  await button(drawer, '法则计算').click();
  await button(drawer, '删除').click();
  await drawer.getByRole('alert').filter({ hasText: '最后一项' }).waitFor();
  await button(drawer, '返回上一项').click();
  await button(drawer, '添加知识任务').click();
  await drawer.getByLabel('任务名称', { exact: true }).fill('取消编辑');
  await button(drawer, '取消').click();
  assert.equal(await page.evaluate(() => window.writes), 2);
  await button(drawer, '添加知识任务').click();
  await drawer.getByLabel('任务名称', { exact: true }).fill('辨认错误');
  await drawer.getByLabel('任务描述', { exact: true }).fill('找出关键步骤的错误并改正。');
  await drawer.getByLabel('要求 1', { exact: true }).fill('指出错误并写出正确步骤。');
  await choose('任务来源', '分组示例');
  for (const name of ['理解', '迁移']) {
    await drawer
      .getByRole('radiogroup', { name: name + '评估方式' })
      .getByText('不单独评估', { exact: true })
      .click();
  }
  await button(drawer, '保存草稿').click();
  await drawer.getByRole('heading', { name: '直接考查 · 2' }).waitFor();
  await button(drawer, '辨认错误').click();
  await button(drawer, '编辑').click();
  await choose('核心知识', '份数', false);
  await button(drawer, '保存草稿').click();
  await page.waitForFunction(() => window.writes === 4);
  const rebound = await page.evaluate(() => window.model.value.teaching.tasks);
  assert.deepEqual(
    rebound.map((t) => [t.name, t.knowledge_key]),
    [
      ['解释份数', 'k0'],
      ['法则计算', 'k1'],
      ['综合应用', null],
      ['辨认错误', 'k0'],
    ],
  );
  await button(drawer, '返回上一项').click();
  await drawer.getByRole('heading', { name: '直接考查 · 1' }).waitFor();
  await page.setViewportSize({ width: 320, height: 660 });
  await page.evaluate(() => (window.model.value.status = 'published'));
  assert.equal(await button(drawer, '添加知识任务').count(), 0);
  assert.equal(await button(drawer, '编辑').count(), 0);
  await button(drawer, '法则计算').click();
  assert.equal(await button(drawer, '删除').count(), 0);
  assert.ok(
    await drawer.locator('.el-drawer__body').evaluate((el) => el.scrollWidth <= el.clientWidth + 1),
  );
}

async function run() {
  const { createServer } = await load('vite');
  const vue = (await load('@vitejs/plugin-vue')).default;
  const cacheDir = mkdtempSync(path.join(tmpdir(), 'm1-editor-'));
  const server = await createServer({
    root,
    cacheDir,
    configFile: false,
    plugins: [vue()],
    server: { host: '127.0.0.1', port: 0, hmr: false },
    optimizeDeps: { noDiscovery: true, include: ['vue', 'element-plus'] },
  });
  let browser;
  try {
    await server.listen();
    browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
    const page = await browser.newPage({ viewport: { width: 1280, height: 820 } });
    page.setDefaultTimeout(15000);
    const errors = [];
    page.on('pageerror', (error) => {
      errors.push(error.message);
      console.error(error.message);
    });
    const html = await server.transformIndexHtml(
      '/fixture.html',
      '<div id="app"></div><script type="module">' + fixture + '</script>',
    );
    await page.route('**/fixture.html', (route) =>
      route.fulfill({ contentType: 'text/html', body: html }),
    );
    await page.goto(server.resolvedUrls.local[0] + 'fixture.html', { timeout: 180000 });
    try {
      await check(page);
    } catch (e) {
      console.error((await page.locator('body').innerText()).slice(-900));
      throw e;
    }
    assert.deepEqual(errors, []);
    console.log('PASS task relationships');
  } finally {
    await browser?.close();
    await server.close();
    rmSync(cacheDir, { force: true, recursive: true });
  }
}
run().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
