// 登录已部署的课程，按同一版教材与领域模型核对三个页面。只读，不触发提炼或发布。
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const env = process.env;
const origin = env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5184';
const book = env.M1_REVIEW_BOOK;
const id = env.M1_REVIEW_EDITION;

async function inspect(page) {
  const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
  async function read(version) {
    const response = await page.request.get(
      origin + '/api/m1/textbooks/' + book + '/editions/' + version,
      { headers: { 'X-Expected-Session': session.session_id } },
    );
    assert(response.ok());
    return response.json();
  }
  const model = await read(id);
  const tree = await read(model.tree_id);
  assert.equal(model.status, 'published');
  await page.goto(origin + '/admin/?textbook=' + book + '&extraction=' + id + '#textbooks');
  const list = page.locator('.model-list'),
    detail = page.locator('.model-panel');
  for (const [kind, label] of [
    ['knowledge', '知识'],
    ['tasks', '任务'],
  ]) {
    const items = model.teaching[kind];
    await list
      .getByRole('tab', { name: new RegExp('^' + label + '\\s*' + items.length + '$') })
      .click();
    const rows = list.locator('li');
    assert.equal(await rows.count(), items.length);
    for (const [i, item] of items.entries()) {
      await rows.nth(i).getByRole('button').first().click();
      assert.equal((await detail.locator('h2').innerText()).trim(), item.name);
      assert.equal(await detail.getByRole('button', { name: '编辑', exact: true }).count(), 0);
      await detail.getByRole('tab', { name: /^提炼依据/ }).click();
      const report = kind === 'knowledge' ? model.knowledge_admission : model.task_admission;
      const record = report?.decisions.find((d) => (d.knowledge ?? d.task).key === item.key);
      if (record) {
        const panel = detail.locator('.kc-proof:visible');
        const expand = panel.getByRole('button', { name: /查看全部.*条判据/ });
        if (await expand.isVisible()) await expand.click();
        for (const [round, title] of [
          ['extraction', '首轮提炼'],
          ['review', '独立复核'],
        ]) {
          await panel.getByText(title, { exact: true }).click();
          const displayed = await panel
            .locator('.criterion')
            .evaluateAll((nodes) =>
              nodes.map((n) => [
                n.querySelector('h4').innerText.trim().split(' · ')[0],
                n.querySelector('.verdict').dataset.result,
              ]),
            );
          assert.equal(displayed.length, report.criteria.length);
          assert.deepEqual(
            new Map(displayed),
            new Map(record[round].map((a) => [a.code, a.verdict])),
          );
        }
      } else assert.match(await detail.innerText(), /没有自动提炼|未记录/);
      await detail.getByRole('tab', { name: '教材出处' }).click();
      await detail
        .getByRole('tab', { name: kind === 'knowledge' ? '知识详情' : '任务定义' })
        .click();
    }
  }
  const nav = page.getByRole('navigation', { name: '教材详情视图' });
  await nav.getByRole('button', { name: '教材解析' }).click();
  const original = page.locator('.page-pane');
  await page.getByRole('tree').first().waitFor();
  assert.equal(
    await page
      .locator('.tree-pane')
      .getByText(tree.nodes.length + ' 个节点', { exact: true })
      .count(),
    1,
  );
  await original.locator('img').evaluate((img) => img.decode());
  await page.getByRole('button', { name: '专注核对' }).click();
  await page.keyboard.press('Escape');
  await nav.getByRole('button', { name: '教材原件' }).click();
  const reader = page.locator('.reader');
  await reader.locator('.paper-area img').waitFor();
  assert(await reader.getByRole('button', { name: '上一页' }).isDisabled());
  assert(await page.getByRole('button', { name: '删除教材', exact: true }).isDisabled());
  if (await reader.getByRole('button', { name: '下一页' }).isEnabled()) {
    await page.keyboard.press('ArrowRight');
    assert.equal(await reader.locator('.paging input').inputValue(), '2');
  }
  const bank = nav.getByRole('button', { name: '课程题库' });
  await bank.click();
  const first = page.locator('.bank-title').first();
  await first.waitFor();
  const search = page.getByPlaceholder('搜索题名或题干');
  const pager = page.getByRole('navigation', { name: '表格分页' });
  const total = Number(await page.locator('.states button:first-child small').innerText());
  await pager.locator('.el-select').click();
  await page.getByRole('option', { name: '20条/页', exact: true }).click();
  assert.equal(await page.locator('.bank-title').count(), Math.min(total, 20));
  if (total > 20) await pager.locator('.btn-next').click();
  await page
    .locator('.el-select')
    .filter({ has: page.getByRole('combobox', { name: '题目状态筛选' }) })
    .click();
  await page.getByRole('option', { name: '待核验', exact: true }).click();
  const active = page.locator('.states [aria-pressed=true]');
  assert.match(await active.innerText(), /待核验/);
  assert.equal(await pager.locator('li.is-active').innerText(), '1');
  assert.equal(
    await page.locator('.bank-title').count(),
    Math.min(Number(await active.locator('small').innerText()), 20),
  );
  await page.getByRole('button', { name: '重置', exact: true }).click();
  const keyword = (await first.innerText()).slice(0, 2);
  await search.fill(keyword);
  await nav.getByRole('button', { name: '教材内容' }).click();
  await bank.click();
  assert.equal(await search.inputValue(), keyword);
  await search.clear();
  await first.click();
  const dialog = page.locator('.bank-review-dialog');
  const count = Number(await page.locator('.bank .states button:first-child small').innerText());
  assert(count > 0);
  for (let i = 0; i < count; i++) {
    assert((await dialog.locator('.review-title').innerText()).trim());
    await dialog.getByRole('tab', { name: '学生预览' }).click();
    await dialog.getByRole('tab', { name: '题目内容' }).click();
    const next = dialog.getByRole('button', { name: '下一题' });
    if (i < count - 1) await next.click();
    else assert(await next.isDisabled());
  }
  await page.keyboard.press('Escape');
  await dialog.waitFor({ state: 'hidden' });
  assert.equal((await read(id)).revision, model.revision);
  console.log('课程工作区通过', model.number, tree.nodes.length, count);
}
async function run() {
  assert(book && id, '指定真实教材和已发布模型版本');
  const browser = await chromium.launch({ executablePath: env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(origin + '/admin/');
    await page.getByLabel('账号', { exact: true }).fill(env.M1_ADMIN_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(env.M1_ADMIN_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    await page.getByRole('navigation', { name: '管理功能' }).waitFor();
    await inspect(page);
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
