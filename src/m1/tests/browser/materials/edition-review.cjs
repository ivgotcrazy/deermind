// 在实际三栏中核对出处与处理结果。只有显式指定的验收副本才允许写入。
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

// 标题与详情会按本版原页格式化，用核对项自身的身份定位，再检查展开内容。
async function openReview(scope, key) {
  const card = scope.locator('[data-review-key="' + key + '"]');
  const toggle = card.locator('.review-title');
  if ((await toggle.getAttribute('aria-expanded')) !== 'true') await toggle.click();
  const detail = card.locator('p.detail');
  await detail.waitFor({ state: 'visible' });
  assert((await detail.innerText()).trim(), '核对说明不可为空');
  return card;
}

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
    const pending = before.reviews.filter((r) => r.kind !== 'note' && !r.resolution);
    // 即便没有任何任务入选，也必须能找到整体缺口。这里只打开补建草稿，取消后不可写入。
    const global = pending.filter(
      (r) => !(r.task_keys || []).some((k) => before.teaching.tasks.some((t) => t.key === k)),
    );
    if (global.length) {
      const toggle = page.getByRole('button', { name: /模型整体待核对/ });
      for (const name of ['任务', '知识']) {
        await page.getByRole('tab', { name, exact: true }).click();
        await toggle.waitFor();
      }
      await toggle.click();
      const group = page.getByRole('region', { name: '模型整体事项' });
      const tree = await read(before.tree_id);
      for (const review of global) {
        const item = await openReview(group, review.key);
        if (review.kind === 'item')
          await item.getByRole('link', { name: /查看这处原文的题目/ }).waitFor();
        if (!review.title.startsWith('核对教学覆盖') || review.kind !== 'model') {
          assert.equal(await item.getByRole('button', { name: /补建/ }).count(), 0);
          continue;
        }
        const hasSource = tree.nodes.some(
          (n) =>
            review.node_ids.includes(n.node_id) &&
            Object.keys(n.content ?? {}).length &&
            !['book', 'unit', 'chapter', 'section', 'group', 'heading'].includes(n.node_kind),
        );
        if (before.status === 'draft' && !review.task_keys.length && hasSource) {
          for (const name of ['补建知识任务', '补建综合任务']) {
            await item.getByRole('button', { name }).click();
            const form = page.locator('.task-drawer');
            await form.getByLabel('任务描述', { exact: true }).waitFor();
            await form.getByRole('button', { name: '取消', exact: true }).click();
            await form.waitFor({ state: 'hidden' });
          }
        }
      }
      await toggle.click();
      assert.equal((await version()).revision, before.revision);
      assert.deepEqual(errors, []);
    }
    const task = before.teaching.tasks.find((t) =>
      pending.some((r) => r.task_keys?.includes(t.key)),
    );
    if (!task) {
      assert(!fixture, '写入验收需要一个带核对项的任务');
      const first = before.teaching.tasks[0];
      if (!first && global.length) {
        console.log(JSON.stringify({ model, globalReviews: global.length, tasks: 0 }));
        return;
      }
      assert(first);
      await page.getByRole('tab', { name: '任务', exact: true }).click();
      await page
        .locator('[data-task-key="' + first.key + '"]')
        .getByRole('button', { name: first.name, exact: true })
        .click();
      const detail = page.getByRole('dialog', { name: first.name, exact: true });
      await detail.getByRole('heading', { name: '完成要求' }).waitFor();
      const sources = detail.locator('.sources .el-collapse-item__header').first();
      if (await sources.count()) {
        await sources.click();
        const source = detail.locator('.source-row button').first();
        await source.click();
        const original = page.getByRole('dialog', { name: '对照教材原页' });
        await original.locator('img').evaluate((img) => img.decode());
        await page.keyboard.press('Escape');
        await original.waitFor({ state: 'hidden' });
      }
      if (process.env.M1_REVIEW_SCREENSHOT) {
        await detail.locator('.el-drawer__body').evaluate((body) => body.scrollTo(0, 0));
        await detail.screenshot({ path: process.env.M1_REVIEW_SCREENSHOT });
      }
      assert.equal((await version()).revision, before.revision);
      assert.deepEqual(errors, []);
      console.log(JSON.stringify({ model, pending: pending.length, taskWithReview: false }));
      return;
    }
    const subject = pending.find((r) => r.task_keys?.includes(task.key));
    await page.getByRole('tab', { name: '任务', exact: true }).click();
    await page.getByText('只看待核对', { exact: true }).click();
    assert(await page.getByRole('checkbox', { name: '只看待核对' }).isChecked());
    const row = page.locator('[data-task-key="' + task.key + '"]');
    await row.getByRole('button', { name: /待核对/ }).click();
    const drawer = page.getByRole('dialog', { name: task.name, exact: true });
    const card = await openReview(drawer, subject.key);
    await drawer.getByRole('heading', { name: '任务描述' }).waitFor();
    await drawer.getByRole('heading', { name: '完成要求' }).waitFor();
    if (subject.node_ids?.length) {
      await card
        .getByRole('button', { name: /对照原页/ })
        .first()
        .click();
      const original = page.getByRole('dialog', { name: '对照教材原页' });
      await original.locator('img').evaluate((img) => img.decode());
      await page.keyboard.press('Escape');
      await original.waitFor({ state: 'hidden' });
      assert(await card.isVisible());
    }
    if (process.env.M1_REVIEW_SCREENSHOT) {
      await drawer.screenshot({
        path: process.env.M1_REVIEW_SCREENSHOT.replace(/\.png$/, '-review.png'),
      });
      await drawer.locator('.el-drawer__body').evaluate((body) => body.scrollTo(0, 0));
      await drawer.screenshot({ path: process.env.M1_REVIEW_SCREENSHOT });
    }
    if (model === fixture) {
      const decide = async (name) => {
        const save = page.waitForResponse(
          (r) => r.url().endsWith(editionPath) && r.request().method() === 'POST',
        );
        await card.getByRole('button', { name, exact: true }).click();
        assert((await save).ok());
      };
      await card.getByRole('button', { name: '保留现状…' }).click();
      await card.getByLabel('保留理由').fill('走查：已核实教材出处。');
      await decide('保留并完成核对');
      await card.getByRole('button', { name: '重新打开', exact: true }).click();
      await card.getByLabel('重新核对的原因').fill('走查：恢复草稿原有待核对状态。');
      await decide('确认重新打开');
      assert.equal((await version()).reviews.find((r) => r.key === subject.key).resolution, null);
    } else assert.equal((await version()).revision, before.revision);
    await page.keyboard.press('Escape');
    await drawer.waitFor({ state: 'hidden' });
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ model, pending: pending.length, writeTest: fixture === model }));
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
