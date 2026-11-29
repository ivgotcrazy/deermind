// 验证真实学习空间，从目标任务的评价依据回到作答所属活动。
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

// 仅此浏览器替换教材视图，补足实机验收书中没有的跨页和前置关系。
async function checkMissingBranches(context, origin, scope, original, task) {
  const { randomUUID } = require('node:crypto');
  const page = await context.newPage();
  const book = structuredClone(original);
  const main = book.extraction.entries.find(
    (t) => t.task_ref.object_id === task.task_ref.object_id,
  );
  const basePage = book.tree.pages[0],
    secondPage = {
      ...basePage,
      page_id: randomUUID(),
      index: 2,
      printed: '50',
      name: '第50页.png',
    };
  book.tree.pages.push(secondPage);
  const prerequisite = structuredClone(main);
  prerequisite.name = '识别单位量';
  prerequisite.task_ref.object_id = randomUUID();
  prerequisite.method_refs = [{ ...main.method_refs[0], object_id: randomUUID() }];
  prerequisite.method_names = ['辨认整体'];
  prerequisite.prerequisites = [];
  const source = {
    ...book.tree.nodes.find((n) => n.node_id === main.chapter_id),
    node_id: randomUUID(),
    covered_page_ids: [secondPage.page_id],
    content: { text: '补充练习' },
    sibling_order: 500,
  };
  book.tree.nodes.push(source);
  prerequisite.chapter_id = source.node_id;
  prerequisite.source_nodes = [source.node_id];
  book.extraction.entries.push(prerequisite);
  const method = main.method_refs[1];
  main.prerequisites = [
    {
      task_ref: prerequisite.task_ref,
      reason: '先辨认整体',
      applies_to: 'specified',
      method_refs: [method],
    },
  ];
  const def = book.extraction.teaching.tasks.find(
    (t) => t.key === book.model_keys[main.task_ref.object_id],
  );
  const predef = {
    ...structuredClone(def),
    key: 'fixture-unit',
    name: prerequisite.name,
    description: '辨认题目中的整体。',
    chapter_id: source.node_id,
    source_nodes: [source.node_id],
    methods: [{ ...def.methods[0], key: 'fixture-identify', name: '辨认整体', dependencies: [] }],
  };
  book.extraction.teaching.tasks.push(predef);
  book.model_keys[prerequisite.task_ref.object_id] = predef.key;
  book.model_keys[prerequisite.method_refs[0].object_id] = predef.methods[0].key;
  await page.route('**/learning-spaces/' + scope + '/book', (route) =>
    route.fulfill({ json: book }),
  );
  await page.route('**/book/pages/' + secondPage.page_id, async (route) =>
    route.fulfill({
      response: await page.request.get(
        origin + '/api/m1/learning-spaces/' + scope + '/book/pages/' + basePage.page_id,
      ),
    }),
  );
  await page.goto(origin + '/student/?space=' + scope);
  const reader = page.locator('.book-reader');
  const button = (n) => reader.getByRole('button', { name: n, exact: true });
  const filter = reader.getByRole('checkbox', { name: '只看目标要求' });
  await filter.waitFor();
  assert.equal(await reader.locator('.task-row').count(), 1);
  await filter.click();
  assert.equal(await reader.locator('.task-row').count(), 2);
  await reader.locator('.task-row').filter({ hasText: main.name }).click();
  await button(main.method_names[0]).click();
  assert.equal(await button(prerequisite.name + ' ›').count(), 0);
  await button(main.method_names[1]).click();
  await button(prerequisite.name + ' ›').click();
  await reader.getByRole('heading', { name: prerequisite.name, exact: true }).waitFor();
  await button('看教材第 50 页 ↗').click();
  assert.ok((await reader.getByRole('combobox', { name: '教材原页' }).innerText()).includes('50'));
  await button('上一页').click();
  assert.ok(
    (await reader.getByRole('combobox', { name: '教材原页' }).innerText()).includes(basePage.name),
  );

  await button('‹ 返回任务详情').click();
  await button('‹ 返回上一级').click();
  assert.equal(await button(main.method_names[1]).getAttribute('aria-pressed'), 'true');
  await button('在对话中问这项任务').click();
  assert.ok(
    (await page.getByLabel('输入消息', { exact: true }).inputValue()).includes(
      main.method_names[1],
    ),
  );
  await page.close();
}

async function walk(browser) {
  const env = process.env;
  const output = env.M1_TEST_DOMAIN_BROWSER_EVIDENCE;
  await fs.mkdir(output, { recursive: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  const button = (name, root = page) => root.getByRole('button', { name, exact: true });
  const capture = (name) =>
    page.screenshot({ path: path.join(output, name + '.png'), animations: 'disabled' });
  await page.goto(env.M1_TEST_DOMAIN_ORIGIN + '/student/');
  await page.getByLabel('账号', { exact: true }).fill(env.M1_TEST_DOMAIN_STUDENT_LOGIN);
  await page.getByLabel('密码', { exact: true }).fill(env.M1_TEST_DOMAIN_STUDENT_PASSWORD);
  await button('登录').click();
  const switcher = button('切换学习空间');
  await switcher.waitFor();
  const snapshot = await (
    await page.request.get(env.M1_TEST_DOMAIN_ORIGIN + '/api/m1/auth/session')
  ).json();
  const api = async (route, expected = 200) => {
    const r = await page.request.get(env.M1_TEST_DOMAIN_ORIGIN + '/api/m1' + route, {
      headers: { 'X-Expected-Session': snapshot.session_id },
    });
    assert.equal(r.status(), expected, route);
    return r.json();
  };
  const scope = env.M1_TEST_STUDY_SPACE;
  const space = '/learning-spaces/' + scope;
  const adoption = await api(space);
  await page.goto(env.M1_TEST_DOMAIN_ORIGIN + '/student/?space=' + scope);
  await switcher.filter({ hasText: adoption.snapshot.target_title }).waitFor();
  const reader = page.locator('.book-reader');
  if (!(await reader.isVisible())) {
    const expand = button('展开教材');
    if (await expand.isVisible()) await expand.click();
  }
  const toggle = reader.getByRole('checkbox', { name: '只看目标要求' });
  await toggle.waitFor();
  assert.equal(await toggle.isChecked(), true);
  const book = await api(space + '/book'),
    goal = await api(space + '/goal');
  const item = goal.current.result.items.find((i) =>
    i.methods.some((m) => m.aspects.some((a) => a.evidence_refs.length)),
  );
  assert.ok(item, '需要一项已有真实评价依据的目标');
  const method = item.methods.find((m) => m.aspects.some((a) => a.evidence_refs.length));
  const task = book.extraction.entries.find((t) =>
    t.method_refs.some((r) => r.object_id === method.method_ref.object_id),
  );
  const aspect = method.aspects.find((a) => a.evidence_refs.length),
    eid = aspect.evidence_refs[0].id;
  const { evidence } = await api(
    '/evaluation/spaces/' + scope + '/basis?view=evidence&evidence_id=' + eid,
  );
  const activityId = evidence.activity_ref.id;
  const lineage = (await api(space + '/conversation?view=activity_path&activity_ref=' + activityId))
    .items;
  const activity = lineage.at(-1);
  const first = (await api(space + '/conversation?view=messages&activity_ref=' + activityId))
    .items[0];
  assert.ok(first);
  await capture('01-tasks');
  await toggle.click();
  await button('章节目录', reader).click();
  const directory = reader.getByRole('region', { name: '章节目录' });
  while (await directory.getByRole('button', { name: /^展开 / }).count())
    await directory
      .getByRole('button', { name: /^展开 / })
      .first()
      .click();
  const node = book.tree.nodes.find((n) => n.node_id === task.chapter_id);
  const label =
    node.content?.text ||
    book.tree.nodes.find((n) => n.parent_id === node.node_id && n.node_kind === 'heading')?.content
      ?.text;
  await button(label, directory).click();
  await button('打开教材原页', directory).click();
  await reader.getByAltText('所选教材原页').evaluate((i) => i.decode());
  await button('章节目录', reader).click();
  await button('查看本节任务', directory).click();
  assert.equal(await toggle.isChecked(), false, '从章节进入时保留筛选');
  await reader.locator('.task-row').filter({ hasText: task.name }).click();
  const methodIndex = task.method_refs.findIndex(
    (r) => r.object_id === method.method_ref.object_id,
  );
  if (task.method_refs.length > 1) {
    await button(task.method_names[(methodIndex + 1) % task.method_names.length], reader).click();
    await button(task.method_names[methodIndex], reader).click();
  }
  await reader
    .getByRole('button', { name: /^查看依据/ })
    .first()
    .click();
  const review = button('回看活动', reader).first();
  await review.waitFor();
  assert.ok((await reader.locator('.evidence').innerText()).includes(evidence.reason));
  const note = reader.locator('.evidence').first();
  const textWidthShare = (el) => {
    const detail = el.closest('.book-detail');
    const style = getComputedStyle(el);
    return (
      (el.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight)) /
      detail.clientWidth
    );
  };
  assert.ok((await note.evaluate(textWidthShare)) >= 0.9, '证据正文使用至少九成可用宽度');
  await page.waitForFunction(() => {
    const panel = document.querySelector('.reader-content').getBoundingClientRect();
    const note = document.querySelector('.evidence').getBoundingClientRect();
    return note.bottom <= panel.bottom + 1;
  });
  for (const span of evidence.source_spans)
    assert.ok((await note.innerText()).includes(span.quote));
  await capture('04-evidence');
  const input = page.getByLabel('输入消息', { exact: true });
  await input.fill('保留回看前的草稿');
  const chat = page.locator('#study-chat-content');
  const offset = await chat.evaluate((pane) => {
    pane.scrollTop = Math.min(80, pane.scrollHeight - pane.clientHeight);
    return pane.scrollTop;
  });
  const prior = (await api(space + '/conversation?view=current')).current.current_activity;
  await review.click();
  const notice = page.locator('.history-notice');
  await notice.getByText('正在回看 · ' + activity.name, { exact: true }).waitFor();
  await page.waitForFunction(
    (id) => document.querySelector('.message-list article')?.id === 'study-message-' + id,
    first.message_id,
  );
  assert.equal(
    await page.locator('li:has(> .activity.highlighted)').getAttribute('data-activity'),
    activity.activity_ref.activity_id,
  );
  assert.ok(await reader.locator('.evidence').isVisible());
  assert.ok(await page.locator('#study-chat-content').evaluate((el) => el.scrollTop < 3));
  assert.deepEqual(
    (await api(space + '/conversation?view=current')).current.current_activity,
    prior,
  );
  await capture('02-review');
  await button('回到当前学习').click();
  assert.equal(await input.inputValue(), '保留回看前的草稿');
  await page.waitForFunction(
    (y) => Math.abs(document.querySelector('#study-chat-content').scrollTop - y) < 2,
    offset,
  );
  await page.setViewportSize({ width: 390, height: 844 });
  await button('展开教材').click();
  assert.ok((await note.evaluate(textWidthShare)) >= 0.9, '窄屏证据保留完整行宽');
  await capture('05-mobile-evidence');
  await review.click();
  await notice.waitFor();
  await page.locator('#study-message-' + first.message_id).waitFor({ state: 'visible' });
  assert.equal(
    await page.locator('.message-list article').first().getAttribute('id'),
    'study-message-' + first.message_id,
  );
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  await capture('03-mobile');
  await button('展开教材').click();
  await review.waitFor();
  const other = (await api('/learning-spaces')).items.find((s) => s.space_id !== scope);
  if (other) {
    await api(
      '/learning-spaces/' +
        other.space_id +
        '/conversation?view=activity_path&activity_ref=' +
        activityId,
      404,
    );
    await api(
      '/evaluation/spaces/' + other.space_id + '/basis?view=evidence&evidence_id=' + eid,
      404,
    );
  }
  await checkMissingBranches(page.context(), env.M1_TEST_DOMAIN_ORIGIN, scope, book, task);
  assert.deepEqual(errors, []);
  console.log(
    JSON.stringify({
      scope,
      goal: adoption.snapshot.target_title,
      task: task.name,
      eid,
      activity: activity.name,
      first: first.message_id,
      methods: task.method_names,
      parents: lineage.length,
      desktop: true,
      phone: true,
    }),
  );
  await page.close();
}
(async () => {
  const b = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    await walk(b);
  } finally {
    await b.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
