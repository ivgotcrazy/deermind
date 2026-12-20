// 使用两个独立浏览器上下文，在管理端与学生端核对同一已发布教材版本。
const assert = require('node:assert/strict');
const path = require('node:path');
const { readFileSync, mkdirSync } = require('node:fs');
const { chromium } = require('playwright');

const env = process.env;
const origin = env.M1_TEST_DOMAIN_ORIGIN ?? 'http://127.0.0.1:5184';
const manifest =
  env.M1_TEST_EDITION_MANIFEST ??
  path.join(__dirname, '../../../deploy/environments/local-wsl/evidence/book-models/review.json');
const fixed = JSON.parse(readFileSync(manifest, 'utf8'));
const screenshots =
  env.M1_TEST_EDITION_SCREENSHOTS ?? path.join(__dirname, '../../../.artifacts/edition-navigation');
mkdirSync(screenshots, { recursive: true });

async function login(page, route, who) {
  await page.goto(origin + route);
  await page.getByLabel('账号', { exact: true }).fill(env['M1_' + who + '_LOGIN']);
  await page.getByLabel('密码', { exact: true }).fill(env['M1_' + who + '_PASSWORD']);
  await page.getByRole('button', { name: '登录', exact: true }).click();
}

// 两张版本表共用列宽合同，拉宽窗口时备注获得空间，按钮列维持原宽。
async function checkEditionColumns(page) {
  const original = page.viewportSize();
  const table = page.locator('.edition-versions');
  let narrow;
  for (const width of [1120, 1600]) {
    await page.setViewportSize({ width, height: original.height });
    await page.waitForFunction((w) => window.innerWidth === w, width);
    await page.evaluate(
      () =>
        new Promise((resolve) =>
          window.requestAnimationFrame(() => window.requestAnimationFrame(resolve)),
        ),
    );
    const size = async (name) =>
      (await table.getByRole('columnheader', { name, exact: true }).boundingBox()).width;
    assert.equal(Math.round(await size('操作')), 128);
    const status = await size('状态');
    if (narrow !== undefined) assert.ok(status > narrow + 250);
    narrow = status;
  }
  await page.setViewportSize(original);
}

async function imageReady(page) {
  await page.waitForFunction(
    () => document.querySelector('.paper-area img,.original-view img')?.naturalWidth > 100,
  );
}

async function checkPublishedKnowledge(page, scope, snapshot) {
  const model = snapshot.teaching;
  const legacy = Array.isArray(model);
  const concept = legacy ? model.flatMap((task) => task.direct_knowledge)[0] : model.knowledge[0];
  const task = legacy
    ? model.find((item) => item.direct_knowledge.includes(concept))
    : model.tasks.find((item) => item.knowledge_key === concept.key);
  const panel = legacy ? scope.getByRole('tabpanel', { name: '知识', exact: true }) : scope;
  assert.equal(await panel.getByText(concept.meaning, { exact: true }).count(), 0);
  await panel
    .getByRole('list', { name: '知识列表' })
    .getByRole('button', { name: concept.name, exact: true })
    .click();
  const detail = page.getByRole('dialog', { name: concept.name, exact: true });
  await detail.getByText(concept.meaning, { exact: true }).waitFor();
  await detail.getByText(task.name, { exact: true }).waitFor();
  assert.equal(await detail.getByRole('textbox').count(), 0);
  await page.keyboard.press('Escape');
  await detail.waitFor({ state: 'hidden' });
}

async function admin(browser) {
  const page = await browser.newPage({ viewport: { width: 1029, height: 543 } });
  await login(page, '/admin/', 'ADMIN');
  const menu = page.getByRole('navigation', { name: '管理功能' });
  await menu.getByRole('button', { name: '领域管理' }).click();
  const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
  const headers = { 'X-Expected-Session': session.session_id };
  const domains = await (await page.request.get(origin + '/api/m1/domains', { headers })).json();
  const domainName = domains.items.find((d) => d.object_ref.object_id === fixed.domain).name;
  const courses = await (
    await page.request.get(origin + '/api/m1/course-catalog', { headers })
  ).json();
  const course = courses.find((c) => c.textbook_id === fixed.textbook);
  assert.ok(course, '验收教材应已绑定课程');
  await page.getByRole('button', { name: domainName, exact: true }).click();
  await page.getByRole('button', { name: course.name, exact: true }).click();
  assert.equal(await page.getByRole('tab', { name: '课程教材' }).count(), 0);
  const views = page.getByRole('navigation', { name: '教材详情视图' });
  await views.waitFor();
  assert.deepEqual(await views.getByRole('button').allTextContents(), [
    '教材原件',
    '教材解析',
    '教材内容',
    '领域模型',
    '课程题库',
  ]);
  await imageReady(page);
  assert.equal(await page.getByRole('button', { name: '删除原件' }).count(), 0);
  assert.ok(await page.getByRole('button', { name: '删除教材' }).isDisabled());
  await views.getByRole('button', { name: '教材内容', exact: true }).click();
  await page.getByRole('heading', { name: '教材内容版本' }).waitFor();
  await checkEditionColumns(page);
  await page.getByRole('button', { name: '创建教材内容' }).waitFor();
  const content = await (
    await page.request.get(
      origin + '/api/m1/textbooks/' + fixed.textbook + '/editions/' + fixed.tree,
      { headers },
    )
  ).json();
  await page.getByRole('button', { name: new RegExp(' · v' + content.number + '$') }).click();
  const outline = page.getByRole('tree', { name: '教材内容' });
  await outline.getByRole('treeitem').first().waitFor();
  assert.equal(await outline.getByRole('button', { name: '编辑', exact: true }).count(), 0);
  await views.getByRole('button', { name: '领域模型', exact: true }).click();
  await page.getByRole('heading', { name: '领域模型版本' }).waitFor();
  await checkEditionColumns(page);
  const snapshot = await (
    await page.request.get(
      origin + '/api/m1/textbooks/' + fixed.textbook + '/editions/' + fixed.extraction,
      { headers: { 'X-Expected-Session': session.session_id } },
    )
  ).json();
  const published = page.getByRole('row').filter({
    has: page.getByRole('button', { name: new RegExp(' · v' + snapshot.number + '$') }),
  });
  await published.getByRole('button', { name: new RegExp(' · v' + snapshot.number + '$') }).click();
  await checkPublishedKnowledge(page, page, snapshot);
  assert.equal(await views.locator('[aria-pressed="true"]').innerText(), '领域模型');
  await page
    .locator('#admin-path [aria-current="page"]')
    .filter({ hasText: '知识与任务' })
    .waitFor();
  assert.equal(await page.locator('.book-columns').count(), 0);
  await page.screenshot({
    animations: 'disabled',
    path: path.join(screenshots, 'course-model.png'),
  });
  await page.locator('#admin-path').getByRole('button', { name: '领域模型' }).click();
  await page.getByRole('heading', { name: '领域模型版本' }).waitFor();
  await views.getByRole('button', { name: '教材解析', exact: true }).click();
  const area = page.locator('.book-columns');
  await area.waitFor();
  const headings = area.getByRole('heading', { level: 3 });
  assert.deepEqual(await headings.allTextContents(), ['教材原页', '教材内容', '领域模型']);
  for (const size of [
    { width: 1029, height: 635 },
    { width: 1560, height: 980 },
  ]) {
    await page.setViewportSize(size);
    const boxes = await area.locator(':scope > section').evaluateAll((nodes) =>
      nodes.map((n) => {
        const { x, width, height } = n.getBoundingClientRect();
        return { x, width, height };
      }),
    );
    assert.equal(boxes.length, 3);
    boxes.forEach((box, i) => {
      assert.ok(box.width > 215 && box.height >= 330);
      if (i) assert.ok(box.x >= boxes[i - 1].x + boxes[i - 1].width - 1);
    });
  }
  await imageReady(page);
  await checkPublishedKnowledge(page, area, snapshot);
  await page.screenshot({ animations: 'disabled', path: path.join(screenshots, 'admin-book.png') });
  await area.getByRole('tab', { name: '任务', exact: true }).click();
  const title = area.getByRole('button', { name: fixed.task, exact: true });
  await title.click();
  const publishedTask = page.getByRole('dialog', { name: fixed.task });
  await publishedTask.getByText('预期产出', { exact: true }).waitFor();
  assert.equal(await publishedTask.getByRole('textbox').count(), 0);
  await page.keyboard.press('Escape');
  await views.getByRole('button', { name: '领域模型', exact: true }).click();
  await published.getByRole('button', { name: '复制' }).click();
  const responseForCopy = page.waitForResponse(
    (r) => r.url().endsWith('/' + fixed.extraction) && r.request().method() === 'POST',
  );
  await page
    .getByRole('dialog', { name: '复制版本' })
    .getByRole('button', { name: '复制', exact: true })
    .click();
  const copy = await (await responseForCopy).json();
  const copyRow = page
    .getByRole('row')
    .filter({ has: page.getByRole('button', { name: new RegExp(' · v' + copy.number + '$') }) });
  await copyRow.getByRole('button', { name: new RegExp(' · v' + copy.number + '$') }).click();
  await area.getByRole('tab', { name: '任务', exact: true }).click();
  await title.click();
  const editing = page.getByRole('dialog', { name: fixed.task });
  await editing.getByRole('button', { name: '编辑', exact: true }).click();
  const newOutput = '验收草稿：写出对应数量并注明单位。';
  await editing.getByRole('textbox', { name: '预期产出' }).fill(newOutput);
  await editing.getByRole('button', { name: '保存草稿' }).click();
  await editing.waitFor({ state: 'hidden' });
  await title.click();
  await editing.getByText(newOutput, { exact: true }).waitFor();
  await page.keyboard.press('Escape');
  await views.getByRole('button', { name: '领域模型', exact: true }).click();
  await copyRow.getByRole('button', { name: '删除' }).click();
  await page
    .getByRole('dialog', { name: '删除版本' })
    .getByRole('button', { name: '删除', exact: true })
    .click();
  await copyRow.waitFor({ state: 'detached' });
  const response = await page.request.get(
    origin + '/api/m1/textbooks/' + fixed.textbook + '/editions/' + fixed.tree,
    { headers: { 'X-Expected-Session': session.session_id } },
  );
  assert.equal(response.status(), 200);
  const tree = await response.json();
  await views.getByRole('button', { name: '教材内容', exact: true }).click();
  const draft = page.getByRole('row').filter({ hasText: '草稿' }).first();
  if (await draft.count()) {
    await draft.getByRole('button', { name: / · v[0-9]+$/ }).click();
    const outline = area.getByRole('tree');
    const root = outline.locator('.node-label').first();
    const marker = '浏览器走查 ' + Date.now();
    await root.click();
    async function partAction(text, action) {
      const part = page
        .getByRole('dialog')
        .locator('.parts section')
        .filter({ has: page.getByText(text, { exact: true }) });
      await part.getByRole('button', { name: /节点操作/ }).click();
      await page.getByRole('menuitem', { name: action, exact: true }).click();
    }
    async function addNode(label, owner, sibling = false) {
      if (owner) await partAction(owner, '添加');
      else await area.getByRole('button', { name: '添加', exact: true }).click();
      const editor = page.getByRole('dialog', { name: '添加内容节点' });
      if (sibling) await editor.getByText('同级节点', { exact: true }).click();
      await editor.getByRole('textbox', { name: '正文', exact: true }).fill(label);
      await editor.getByRole('button', { name: '保存节点' }).click();
      await editor.waitFor({ state: 'hidden' });
      await outline.getByText(marker, { exact: true }).click();
    }
    await addNode(marker);
    await addNode(marker + ' 子项', marker);
    await addNode(marker + ' 同级项', marker + ' 子项', true);
    await partAction(marker + ' 同级项', '编辑');
    const editor = page.getByRole('dialog', { name: '编辑内容节点' });
    await editor.getByRole('textbox', { name: '正文', exact: true }).fill(marker + ' 已改');
    await editor.getByRole('button', { name: '保存节点' }).click();
    await editor.waitFor({ state: 'hidden' });
    await outline.getByText(marker, { exact: true }).click();
    await partAction(marker, '删除');
    const confirmation = page.getByRole('dialog', { name: '删除内容节点' });
    await confirmation.getByText(/2 个子节点/).waitFor();
    await confirmation.getByRole('button', { name: '取消' }).click();
    await page
      .getByRole('dialog')
      .getByText(marker + ' 已改', { exact: true })
      .waitFor();
    await partAction(marker, '删除');
    await confirmation.getByRole('button', { name: '删除', exact: true }).click();
    await outline.getByText(marker, { exact: true }).waitFor({ state: 'detached' });
  }
  if (process.argv.includes('--course-only')) {
    await page.close();
    return tree;
  }
  const version = snapshot;
  async function selectInScope(index, option) {
    await page.locator('.scope .el-select').nth(index).click();
    await page.getByRole('option', { name: option, exact: true }).click();
  }
  await views.getByRole('button', { name: '领域模型', exact: true }).click();
  await published.getByRole('button', { name: new RegExp(' · v' + snapshot.number + '$') }).click();
  await checkPublishedKnowledge(page, page, version);
  await page.getByRole('tab', { name: '任务', exact: true }).click();
  await page.getByRole('button', { name: fixed.task, exact: true }).click();
  await page.getByRole('dialog').getByText('预期产出', { exact: true }).waitFor();
  await page.screenshot({
    animations: 'disabled',
    path: path.join(screenshots, 'admin-domain.png'),
  });
  await page.keyboard.press('Escape');
  await menu.getByRole('button', { name: '评估管理' }).click();
  await selectInScope(0, domainName);
  await selectInScope(1, course.name);
  await selectInScope(2, '领域模型 v' + version.number);
  const suite = page
    .getByRole('row')
    .filter({ hasText: '课堂标准 3' })
    .filter({ hasText: '已发布' });
  await suite.waitFor();
  assert.equal(
    await page
      .locator('.scope .el-select__input')
      .first()
      .evaluate((el) => getComputedStyle(el).borderTopWidth),
    '0px',
  );
  await page.screenshot({
    animations: 'disabled',
    path: path.join(screenshots, 'admin-assessment-list.png'),
  });
  await suite.getByRole('button', { name: '查看' }).click();
  await page.getByRole('button', { name: '查看判据' }).click();
  const criteria = page.getByRole('dialog');
  await criteria.getByText('可观察的学习表现', { exact: true }).waitFor();
  assert.equal(await criteria.getByRole('button', { name: '保存' }).count(), 0);
  await page.screenshot({
    animations: 'disabled',
    path: path.join(screenshots, 'admin-assessment.png'),
  });
  await page.keyboard.press('Escape');
  await menu.getByRole('button', { name: '目标管理' }).click();
  await page.locator('#target-domain').selectOption(fixed.domain);
  await page.locator('#target-book').selectOption(fixed.textbook);
  await page.getByRole('button', { name: (fixed.goal_name || '验收目标甲') + ' · v1' }).click();
  const selection = page.getByRole('combobox', { name: '领域模型版本' });
  await page.waitForFunction(
    (id) => Array.from(document.querySelectorAll('select')).some((el) => el.value === id),
    fixed.extraction,
  );
  assert.equal(await selection.inputValue(), fixed.extraction);
  if (fixed.assessment)
    await page.waitForFunction(
      (id) => Array.from(document.querySelectorAll('select')).some((el) => el.value === id),
      fixed.assessment,
    );
  await page.screenshot({ animations: 'disabled', path: path.join(screenshots, 'admin-goal.png') });
  await page.close();
  return tree;
}

async function student(browser, tree) {
  const page = await browser.newPage({ viewport: { width: 1560, height: 980 } });
  await login(page, '/student/', 'STUDENT');
  const reader = page.locator('.book-reader');
  await reader.waitFor();
  const currentActivity = page.locator('.dialogue-pane h1');
  const before = await currentActivity.innerText();
  const chapter = tree.nodes.find((n) => n.node_id === fixed.chapter);
  const heading = tree.nodes.find(
    (n) => n.parent_id === fixed.chapter && n.node_kind === 'heading',
  );
  const label = chapter.content?.text || heading?.content?.text || '节';
  await reader.getByRole('button', { name: '章节目录', exact: true }).click();
  const directory = reader.getByRole('region', { name: '章节目录' });
  const second = tree.nodes.find((n) => n.node_id === fixed.source);
  const headings = tree.nodes.filter((n) => ['unit', 'chapter', 'section'].includes(n.node_kind));
  while (await directory.getByRole('button', { name: /^展开 / }).count())
    await directory
      .getByRole('button', { name: /^展开 / })
      .first()
      .click();
  assert.equal(await directory.getByRole('listitem').count(), headings.length);
  assert.equal(await directory.getByText(second.content.text, { exact: true }).count(), 0);
  const branch = directory.getByRole('button', { name: /^收起 / }).first();
  if (await branch.count()) {
    const branchName = (await branch.getAttribute('aria-label')).slice('收起 '.length);
    await branch.click();
    assert.ok((await directory.getByRole('listitem').count()) < headings.length);
    await directory.getByRole('button', { name: '展开 ' + branchName, exact: true }).click();
  }
  const section = directory.locator('[data-section="' + fixed.chapter + '"]');
  await page.screenshot({
    animations: 'disabled',
    path: path.join(screenshots, 'student-chapters.png'),
  });
  await section.getByRole('button', { name: /，(目标任务|可选学习)/ }).click();
  assert.ok((await reader.locator('.breadcrumbs').innerText()).includes(label));
  await reader.getByRole('checkbox', { name: '只看目标要求' }).click();
  await reader.locator('.task-row').filter({ hasText: fixed.task }).click();
  const detail = reader.locator('.book-detail');
  if (fixed.prerequisite) {
    await detail.getByRole('button', { name: fixed.prerequisite + ' ›', exact: true }).click();
    await detail.getByRole('heading', { name: fixed.prerequisite, exact: true }).waitFor();
    await detail.getByRole('button', { name: '‹ 返回上一级' }).click();
    await detail.getByRole('heading', { name: fixed.task, exact: true }).waitFor();
  }
  await page.screenshot({
    animations: 'disabled',
    path: path.join(screenshots, 'student-map.png'),
  });
  await detail.getByRole('button', { name: '‹ 返回上一级' }).click();
  await reader.getByRole('button', { name: '章节目录', exact: true }).click();
  await section.getByRole('button', { name: /，(原件)?第 / }).click();
  const pageSelector = reader.getByRole('combobox', { name: '教材原页' });
  const fitsReader = await reader.locator('.paging').evaluate((bar) => {
    const bounds = bar.getBoundingClientRect();
    return [...bar.querySelectorAll('button')].every((button) => {
      const rect = button.getBoundingClientRect();
      return rect.width > 0 && rect.left >= bounds.left - 1 && rect.right <= bounds.right + 1;
    });
  });
  assert.ok(fitsReader, '选页和两个翻页按钮应完整显示在教材栏内');
  const initialPage = tree.pages.find((item) => item.page_id === chapter.covered_page_ids[0]);
  assert.ok((await pageSelector.innerText()).includes(initialPage.name));
  await pageSelector.click();
  const lastPage = tree.pages.at(-1);
  await page.getByRole('option').filter({ hasText: lastPage.name }).last().click();
  assert.ok((await pageSelector.innerText()).includes(lastPage.name));
  await imageReady(page);
  assert.equal(await currentActivity.innerText(), before);
  await page.screenshot({
    animations: 'disabled',
    path: path.join(screenshots, 'student-original.png'),
  });
  assert.equal(await reader.getByText('引用本页原文', { exact: true }).count(), 0);
  assert.equal(await directory.count(), 0);
  assert.equal(await currentActivity.innerText(), before);
  await page.close();
}

(async () => {
  const browser = await chromium.launch({ executablePath: env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const tree = await admin(browser);
    if (!process.argv.includes('--course-only')) await student(browser, tree);
    console.log('Book navigation passed.');
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
