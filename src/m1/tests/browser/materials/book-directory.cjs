// 用两个固定教材版本走查章节目录。仅长目录及重复归属使用浏览器内补充样例。
const assert = require('node:assert/strict');
const { randomUUID } = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

async function walk(page) {
  const env = process.env;
  const single = env.M1_TEST_STUDY_SPACE,
    multi = env.M1_TEST_BOOK_MULTI_SPACE;
  const origin = env.M1_TEST_DOMAIN_ORIGIN,
    output = env.M1_TEST_DOMAIN_BROWSER_EVIDENCE;
  assert.ok(single && multi && origin && output);
  await fs.mkdir(output, { recursive: true });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  const signIn = await page.request.post(origin + '/api/m1/auth/sign-in', {
    headers: { Origin: origin },
    data: {
      login_identifier: env.M1_TEST_DOMAIN_STUDENT_LOGIN,
      password: env.M1_TEST_DOMAIN_STUDENT_PASSWORD,
    },
  });
  assert.ok(signIn.ok());
  const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
  const bookUrl = (id) => origin + '/api/m1/learning-spaces/' + id + '/book';
  const readBook = async (id) => {
    const response = await page.request.get(bookUrl(id), {
      headers: { 'X-Expected-Session': session.session_id },
    });
    assert.equal(response.status(), 200);
    return response.json();
  };
  const pane = page.locator('.reader-pane'),
    reader = pane.locator('.book-reader');
  const directory = reader.getByRole('region', { name: '章节目录' });
  const btn = (name, root = reader) => root.getByRole('button', { name, exact: true });
  const row = (id) => directory.locator('[data-section="' + id + '"]');
  const source = (id) => row(id).getByRole('button', { name: /，(原件)?第 / });
  const taskLink = (id) => row(id).getByRole('button', { name: /，(目标任务|可选学习)/ });
  const enter = async (id) => {
    await page.goto(origin + '/student/?space=' + id);
    await btn('章节目录').click();
    await directory.waitFor();
  };
  async function resize(width) {
    const grip = await page.getByRole('separator', { name: '调整教材宽度' }).boundingBox();
    const y = grip.y + grip.height / 2;
    await page.mouse.move(grip.x + grip.width / 2, y);
    await page.mouse.down();
    await page.mouse.move(page.viewportSize().width - width, y, { steps: 14 });
    await page.mouse.up();
  }
  const shot = (name) =>
    pane.screenshot({ path: path.join(output, name + '.png'), animations: 'disabled' });
  const singleBook = await readBook(single);
  const leaf = singleBook.extraction.entries[0].chapter_id;
  const branch = singleBook.tree.nodes.find((n) => n.node_kind === 'unit');
  await enter(single);
  await resize(540);
  assert.equal(await directory.getByRole('listitem').count(), 2);
  assert.equal(await row(branch.node_id).getByRole('button', { expanded: true }).count(), 1);
  assert.ok((await row(leaf).innerText()).includes('暂无达标结论'));
  const parentText = await row(branch.node_id).locator('.branch span').last().boundingBox();
  const childText = await row(leaf).locator('.leaf-title').boundingBox();
  assert.ok(childText.x > parentText.x + 4, '子节名称应在上级名称右侧');
  await shot('目录-单章');
  const targetNode = singleBook.tree.nodes.find((n) => n.node_id === leaf);
  const physicalIndex = singleBook.tree.pages.findIndex((p) =>
    targetNode.covered_page_ids.includes(p.page_id),
  );
  const physical = singleBook.tree.pages[physicalIndex];
  const pageLabel = physical.printed
    ? '第 ' + physical.printed + ' 页'
    : '原件第 ' + (physicalIndex + 1) + ' 页';
  assert.ok((await source(leaf).innerText()).includes(pageLabel));
  await source(leaf).click();
  await reader.getByAltText('所选教材原页').evaluate((img) => img.decode());
  assert.ok(
    (await reader.getByRole('combobox', { name: '教材原页' }).innerText()).includes(physical.name),
  );
  await btn('‹ 返回章节目录').click();
  assert.ok(await source(leaf).evaluate((el) => el === document.activeElement));
  await taskLink(leaf).click();
  assert.equal(await reader.locator('.task-row').count(), 1);
  await btn('‹ 返回章节目录').click();
  assert.ok(await taskLink(leaf).evaluate((el) => el === document.activeElement));
  await row(branch.node_id).getByRole('button', { expanded: true }).click();
  assert.equal(await directory.getByRole('listitem').count(), 1);
  assert.ok((await taskLink(branch.node_id).innerText()).includes('目标任务 1 项'));
  await btn('原始教材').click();
  await btn('章节目录').click();
  assert.equal(await directory.getByRole('listitem').count(), 1);

  await enter(multi);
  const multiBook = await readBook(multi);
  const chapters = multiBook.tree.nodes
    .filter((n) => n.node_kind === 'chapter')
    .sort((a, b) => a.sibling_order - b.sibling_order);
  assert.equal(chapters.length, 2);
  assert.ok((await taskLink(chapters[0].node_id).innerText()).includes('目标任务 2 项'));
  assert.ok((await taskLink(chapters[1].node_id).innerText()).includes('目标任务 1 项'));
  await shot('目录-多章');
  await resize(305);
  const width = (await pane.boundingBox()).width;
  assert.ok(width <= 310);
  for (const chapter of chapters) {
    const item = row(chapter.node_id);
    const name = await item.locator('.leaf-title').boundingBox();
    const label = await item.locator('.page-label').boundingBox();
    assert.ok(label.y >= name.y + name.height - 1);
    assert.ok(await item.evaluate((el) => el.scrollWidth <= el.clientWidth));
  }
  await shot('目录-窄栏');
  await source(chapters[1].node_id).click();
  await reader.getByAltText('所选教材原页').evaluate((img) => img.decode());
  await btn('‹ 返回章节目录').click();
  await taskLink(chapters[1].node_id).click();
  assert.equal(await reader.locator('.task-row').count(), 1);
  await btn('‹ 返回章节目录').click();

  // 为两个章分别补子节，同一任务关联不同节，以验证父级去重及长目录返回。
  const main = multiBook.extraction.entries.find((t) => t.chapter_id === chapters[0].node_id);
  const optional = multiBook.extraction.entries.find((t) => t.name === '检验计算结果是否合理');
  assert.ok(optional);
  const children = [];
  let optionalSection;
  for (const chapter of chapters) {
    for (let i = 1; i <= 12; i++) {
      const id = randomUUID();
      multiBook.tree.nodes.push({
        ...chapter,
        node_id: id,
        parent_id: chapter.node_id,
        node_kind: 'section',
        sibling_order: i,
        content: { text: '练习 ' + i },
      });
      if (chapter === chapters[0]) {
        children.push(id);
        multiBook.extraction.entries.push({ ...main, chapter_id: id, source_nodes: [id] });
      } else if (i === 1) {
        optionalSection = id;
        multiBook.extraction.entries.push({ ...optional, chapter_id: id, source_nodes: [id] });
      }
    }
  }
  await page.route(bookUrl(multi), (route) => route.fulfill({ json: multiBook }));
  await enter(multi);
  assert.equal(await directory.getByRole('listitem').count(), 2);
  await row(chapters[0].node_id).getByRole('button', { expanded: false }).press('Enter');
  assert.equal(await directory.getByRole('listitem').count(), 14);
  assert.ok((await taskLink(chapters[0].node_id).innerText()).includes('目标任务 2 项'));
  const last = taskLink(children.at(-1));
  await last.scrollIntoViewIfNeeded();
  const scroll = () => page.locator('.reader-content').evaluate((el) => el.scrollTop);
  const offset = await scroll();
  assert.ok(offset > 0);
  await last.click();
  await btn('‹ 返回章节目录').click();
  assert.ok(await last.evaluate((el) => el === document.activeElement));
  assert.ok(Math.abs((await scroll()) - offset) < 2);
  assert.equal(await directory.getByRole('listitem').count(), 14);
  await row(chapters[1].node_id).getByRole('button', { expanded: false }).click();
  assert.match(await taskLink(optionalSection).innerText(), /可选学习/);
  await taskLink(optionalSection).click();
  await btn('显示本节全部任务').click();
  assert.equal(await reader.locator('.task-row').count(), 1);
  assert.match(await reader.locator('.task-row').innerText(), /检验计算结果是否合理/);

  // 两个实际验收目标均未达标。替换评价查询来检查有结论与尚无结论的区别。
  const goalUrl = origin + '/api/m1/learning-spaces/' + single + '/goal';
  await page.route(goalUrl, async (route) => {
    const response = await route.fetch();
    const goal = await response.json();
    goal.evaluation_processing = null;
    for (const item of goal.current.result.items) item.attainment = 'met';
    await route.fulfill({ json: goal });
  });
  await enter(single);
  await row(leaf).getByText('1 项已达标').waitFor();
  assert.deepEqual(errors, []);
  console.log(
    JSON.stringify({
      single,
      multi,
      printedOrOriginal: pageLabel,
      narrowWidth: width,
      longDirectoryOffset: offset,
    }),
  );
}
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 900 },
      reducedMotion: 'reduce',
    });
    page.setDefaultTimeout(15000);
    await walk(page);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
