// 从实际草稿的任务列表检查逐项应答、原页定位，以及早期版本的空状态。
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

async function run() {
  const env = process.env;
  const origin = env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5184';
  const book = env.M1_REVIEW_BOOK,
    id = env.M1_REVIEW_EDITION;
  assert(book && id);
  const browser = await chromium.launch({ executablePath: env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1480, height: 1040 } });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(origin + '/admin/');
    await page.getByLabel('账号', { exact: true }).fill(env.M1_ADMIN_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(env.M1_ADMIN_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    await page.getByRole('navigation', { name: '管理功能' }).waitFor();
    const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
    const read = async (version) => {
      const res = await page.request.get(
        origin + '/api/m1/textbooks/' + book + '/editions/' + version,
        { headers: { 'X-Expected-Session': session.session_id } },
      );
      assert(res.ok());
      return res.json();
    };
    const model = await read(id);
    await page.goto(origin + '/admin/?textbook=' + book + '&extraction=' + id + '#textbooks');
    const knowledge = page.getByRole('list', { name: '知识列表' });
    await knowledge.waitFor();
    assert.equal(await knowledge.getByText(/待核对/).count(), 0);
    await page.getByRole('tab', { name: '任务', exact: true }).click();
    const report = model.task_admission;
    if (env.M1_EXPECT_LEGACY === '1') {
      assert(!report);
      await page.locator('.task-row').first().getByRole('button').first().click();
      await page.getByRole('tab', { name: '提炼依据', exact: true }).click();
      await page.getByText('此版本未记录逐条任务提炼依据').waitFor();
      assert.deepEqual(errors, []);
      console.log('旧版空状态通过，版本', model.number);
      return;
    }
    const tree = await read(model.tree_id);
    const nodes = new Set(tree.nodes.map((n) => n.node_id));
    const codes = report.criteria.map((c) => c.code);
    assert.equal(new Set(codes).size, 12);
    assert.deepEqual(
      new Set(model.teaching.tasks.map((t) => t.key)),
      new Set(report.decisions.map((d) => d.task.key)),
    );
    for (const d of report.decisions) {
      for (const round of ['extraction', 'review']) {
        assert.deepEqual(
          d[round].map((a) => a.code),
          codes,
        );
        for (const a of d[round]) {
          assert(a.reason && a.node_ids.every((id) => nodes.has(id)));
          if (!a.node_ids.length) assert.equal(a.verdict, 'uncertain');
        }
      }
      if (d.disputed_codes.length) {
        const ticket = model.reviews.find(
          (r) => r.task_keys.includes(d.task.key) && r.task_criteria?.length,
        );
        assert.deepEqual(ticket?.task_criteria, d.disputed_codes);
      }
    }
    const sample =
      report.decisions.find((d) => d.disputed_codes.includes('E2')) ??
      report.decisions.find((d) => d.disputed_codes.length) ??
      report.decisions[0];
    const row = page
      .locator('.task-row')
      .filter({ has: page.getByRole('button', { name: sample.task.name, exact: true }) });
    await row.getByRole('button', { name: sample.task.name, exact: true }).click();
    await page.getByRole('heading', { name: '任务描述', exact: true }).waitFor();
    await page.getByRole('tab', { name: '提炼依据 · 12' }).click();
    const proof = page.getByRole('region', { name: '任务提炼依据' });
    const details = proof.getByRole('button', { name: '查看全部 12 条判据' });
    assert.equal(await details.getAttribute('aria-expanded'), 'false');
    await details.click();
    const groups = [...new Set(report.criteria.map((c) => c.group))];
    const labels = { pass: '符合', fail: '不符合', uncertain: '待核对', na: '不适用' };
    for (const [round, label] of [
      ['extraction', '首轮提炼'],
      ['review', '独立复核'],
    ]) {
      await proof.getByText(label, { exact: true }).click();
      for (const group of groups) {
        const name = group + ' · 3';
        await proof.getByRole('tab', { name }).click();
        const panel = proof.getByRole('tabpanel', { name });
        const rows = panel.getByRole('article');
        assert.equal(await rows.count(), 3);
        for (const [i, c] of report.criteria.filter((c) => c.group === group).entries()) {
          assert((await rows.nth(i).getByRole('heading').innerText()).includes(c.title));
          const answer = sample[round].find((a) => a.code === c.code);
          assert.equal(await rows.nth(i).locator('.verdict').innerText(), labels[answer.verdict]);
          assert.equal(await rows.nth(i).getByRole('button').count(), answer.node_ids.length);
        }
      }
    }
    await proof.getByRole('tab', { name: '达标要求 · 3' }).click();
    const visible = proof.getByRole('tabpanel', { name: '达标要求 · 3' });
    if (env.M1_TASK_SCREENSHOT)
      await page.locator('.el-drawer:visible').screenshot({ path: env.M1_TASK_SCREENSHOT });
    await visible.getByRole('button').first().click();
    const original = page.getByRole('dialog', { name: '对照教材原页' });
    await original.locator('img').first().waitFor();
    await page.keyboard.press('Escape');
    await original.waitFor({ state: 'hidden' });
    await visible.waitFor();
    if (sample.disputed_codes.length) {
      await page.keyboard.press('Escape');
      await proof.waitFor({ state: 'hidden' });
      await row.getByRole('button', { name: /待核对/ }).click();
      await proof.waitFor();
      const issue = model.reviews.find(
        (r) => r.task_keys.includes(sample.task.key) && r.task_criteria?.length,
      );
      await page
        .locator('[data-review-key="' + issue.key + '"]')
        .getByText(issue.detail, { exact: true })
        .waitFor();
    }
    assert.equal((await read(id)).revision, model.revision);
    assert.deepEqual(errors, []);
    console.log(
      '任务详情、两轮逐项判断、原页回看通过',
      model.number,
      report.decisions.length,
      sample.task.name,
    );
  } finally {
    await browser.close();
  }
}
run().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
