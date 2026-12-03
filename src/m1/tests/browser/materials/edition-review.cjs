// 在实际三栏中核对出处与处理结果。只有显式指定的验收副本才允许写入。
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

async function run() {
  const {
    M1_REVIEW_BOOK: book,
    M1_REVIEW_EDITION: model,
    M1_REVIEW_WRITABLE_EDITION: fixture,
  } = process.env;
  assert(book && model);
  const origin = process.env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5184';
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const context = await browser.newContext({ viewport: { width: 1550, height: 960 } });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    const editionPath = '/api/m1/textbooks/' + book + '/editions/' + model;
    await page.goto(origin + '/admin/');
    await page.getByLabel('账号', { exact: true }).fill(process.env.M1_ADMIN_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(process.env.M1_ADMIN_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    await page.getByRole('navigation', { name: '管理功能' }).waitFor();
    const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
    const read = async (id) => {
      const response = await page.request.get(origin + editionPath.replace(model, id), {
        headers: { 'X-Expected-Session': session.session_id },
      });
      assert(response.ok(), '读取教材版本失败 ' + response.status());
      return response.json();
    };
    const version = () => read(model);
    const url = origin + '/admin/?textbook=' + book + '&extraction=' + model + '#textbooks';
    await page.goto(url);
    const before = await version();
    const subject = before.reviews.find((r) => r.title === '课本上的提问是否应列为必学知识？');
    const pending = before.reviews.filter((r) => r.kind !== 'note' && !r.resolution).length;
    assert(subject && subject.node_ids.length && subject.task_keys.length === 1 && pending > 0);
    const task = before.teaching.tasks.find((t) => t.key === subject.task_keys[0]);
    const tree = await read(before.tree_id);
    const target = tree.nodes.find((n) => n.node_id === subject.node_ids[0]);
    const folio = tree.pages.find((p) => p.page_id === target.covered_page_ids[0]);
    const openList = async () =>
      page.getByRole('button', { name: '待核对 ' + pending + ' 项', exact: true }).click();
    const panel = page.getByRole('region', { name: '草稿核对', exact: true });
    const openDetail = async () =>
      panel.getByRole('listitem').filter({ hasText: subject.title }).getByRole('button').click();
    await page.getByRole('tab', { name: '知识', exact: true }).waitFor();
    assert.equal(await page.getByText(subject.detail, { exact: true }).count(), 0);
    await openList();
    await openDetail();
    await panel.getByRole('heading', { name: subject.title }).waitFor();
    await page
      .locator('[role="treeitem"].is-current > .el-tree-node__content')
      .filter({ hasText: target.content.text })
      .first()
      .waitFor();
    const left = page.locator('.book-columns > section').first();
    assert((await left.innerText()).includes('书页 ' + folio.printed));
    await page.waitForFunction(() => {
      const tree = document.querySelector('[role="tree"]');
      const row = tree?.querySelector('.is-current > .el-tree-node__content');
      if (!row) return false;
      const box = row.getBoundingClientRect();
      const center = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
      return center && row.contains(center);
    });
    if (process.env.M1_REVIEW_SCREENSHOT) {
      await left.locator('img').waitFor();
      await page.screenshot({ path: process.env.M1_REVIEW_SCREENSHOT });
    }
    await panel.getByRole('button', { name: task.name, exact: true }).click();
    const drawer = page.getByRole('dialog', { name: task.name, exact: true });
    await drawer.waitFor();
    await page.keyboard.press('Escape');
    await drawer.waitFor({ state: 'hidden' });
    await panel.getByRole('button', { name: '‹ 返回核对清单' }).click();
    const item = before.reviews.find((r) => r.kind === 'item' && r.title.includes('鸡'));
    assert(item);
    await panel.getByRole('listitem').filter({ hasText: item.title }).getByRole('button').click();
    const popup = context.waitForEvent('page');
    await panel.getByRole('link', { name: /在课程题库核对原题/ }).click();
    const bank = await popup;
    const candidates = bank.getByRole('dialog', { name: '从教材核对原题' });
    await candidates
      .getByText(/鸭、鹅的孵化期/)
      .first()
      .waitFor();
    assert.equal(await candidates.getByText(/长颈鹿/).count(), 0);
    await bank.close();
    await page.getByRole('button', { name: '领域模型', exact: true }).click();
    const row = page.getByRole('row').filter({
      has: page.getByRole('button', {
        name: '第一单元 分数除法 · v' + before.number,
        exact: true,
      }),
    });
    await row.getByRole('button', { name: '去核对', exact: true }).click();
    await openDetail();
    if (model === fixture) {
      async function write(action) {
        const received = page.waitForResponse(
          (r) => r.url().endsWith(editionPath) && r.request().method() === 'POST',
        );
        await action();
        const response = await received;
        assert(response.ok(), await response.text());
      }
      await panel.getByRole('button', { name: '保留现状…' }).click();
      await panel.getByLabel('保留理由').fill('验收副本：验证保留理由随版回读。');
      await write(() => panel.getByRole('button', { name: '保留并完成核对' }).click());
      await panel.getByText('已保留现状', { exact: true }).waitFor();
      await page.reload();
      await page.getByRole('button', { name: '待核对 ' + (pending - 1) + ' 项' }).click();
      await panel.getByRole('button', { name: '已处理 1', exact: true }).click();
      await openDetail();
      await panel.getByText('验收副本：验证保留理由随版回读。', { exact: true }).waitFor();
      await panel.getByRole('button', { name: '重新打开', exact: true }).click();
      await panel.getByLabel('重新核对的原因').fill('验收副本：根据原页复核。');
      await write(() => panel.getByRole('button', { name: '确认重新打开' }).click());
      await panel.getByRole('button', { name: '移出这组知识和任务' }).click();
      await write(() => panel.getByRole('button', { name: '确认移出并完成核对' }).click());
      const after = await version();
      const reviewed = after.reviews.find((r) => r.key === subject.key);
      assert(reviewed.resolution === 'resolved' && reviewed.reviewed_at && reviewed.reviewed_by);
      assert(!after.teaching.tasks.some((t) => t.key === task.key));
      assert(!after.teaching.knowledge.some((k) => k.key === task.knowledge_key));
      assert.equal(after.reviews.filter((r) => r.resolution).length, 1);
    } else {
      assert.equal((await version()).revision, before.revision);
      // 模拟后来增加的内容树，已分享的旧版链接必须继续指向原来的模型。
      const newer = '11111111-1111-4111-a111-000000000001';
      const lists = (url) =>
        url.pathname === editionPath.replace('/' + model, '') &&
        url.searchParams.has('include_generation');
      await page.route(lists, async (route) => {
        const response = await route.fetch();
        const rows = await response.json();
        const old = rows.find((r) => r.edition_id === before.tree_id);
        assert(old);
        await route.fulfill({
          response,
          json: [{ ...old, edition_id: newer, number: old.number + 1 }, ...rows],
        });
      });
      await page.reload();
      await openList();
      await openDetail();
      await panel.getByRole('heading', { name: subject.title }).waitFor();
      await page.goto(url.replace(model, newer));
      await page.getByRole('alert').filter({ hasText: '指定的领域模型版本无法打开' }).waitFor();
      assert.equal(await page.getByRole('button', { name: /^待核对 .* 项$/ }).count(), 0);
    }
    assert.deepEqual(errors, []);
    console.log(
      JSON.stringify({ model, folio: folio.printed, pending, writeTest: fixture === model }),
    );
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
