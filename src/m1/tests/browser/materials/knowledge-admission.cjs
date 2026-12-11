// 只读回放同一版真实草稿，检查十三项判断及其原页入口。
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

async function run() {
  const env = process.env;
  const book = env.M1_REVIEW_BOOK;
  const id = env.M1_REVIEW_EDITION;
  assert(book && id);
  const origin = env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5184';
  const browser = await chromium.launch({ executablePath: env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1500, height: 960 } });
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
    const tree = await read(model.tree_id);
    const sources = new Set(tree.nodes.map((n) => n.node_id));
    const audit = model.knowledge_admission;
    const included = audit.decisions.filter((r) => r.outcome === 'include');
    assert.deepEqual(
      new Set(included.map((r) => r.knowledge.key)),
      new Set(model.teaching.knowledge.map((k) => k.key)),
    );
    const codes = audit.criteria.map((r) => r.code);
    assert.equal(new Set(codes).size, 13);
    for (const record of audit.decisions)
      for (const round of ['extraction', 'review']) {
        assert.deepEqual(
          record[round].map((c) => c.code),
          codes,
        );
        for (const c of record[round]) {
          assert(c.reason && c.node_ids.every((n) => sources.has(n)));
          if (record.outcome === 'include') assert(c.node_ids.length);
        }
      }
    await page.goto(origin + '/admin/?textbook=' + book + '&extraction=' + id + '#textbooks');
    const k = included[0].knowledge;
    await page
      .getByRole('list', { name: '知识列表' })
      .getByRole('button', { name: k.name, exact: true })
      .click();
    const proof = page.getByRole('region', { name: '知识入选依据' });
    const details = proof.getByRole('button', { name: '查看全部 13 条判据' });
    assert.equal(await details.getAttribute('aria-expanded'), 'false');
    await details.click();
    for (const round of ['首轮提炼', '独立复核']) {
      await proof.getByText(round, { exact: true }).click();
      for (const [group, count] of [
        ['定义', 4],
        ['范围', 4],
        ['规则', 5],
      ]) {
        await proof.getByRole('tab', { name: group + ' · ' + count }).click();
        assert.equal(
          await proof
            .getByRole('tabpanel', { name: group + ' · ' + count })
            .getByRole('article')
            .count(),
          count,
        );
      }
    }
    await proof.getByRole('tab', { name: '范围 · 4' }).click();
    const panel = proof.getByRole('tabpanel', { name: '范围 · 4' });
    await panel.getByRole('button').first().click();
    const original = page.getByRole('dialog', { name: '对照教材原页' });
    await original.locator('img').first().waitFor();
    await page.keyboard.press('Escape');
    await original.waitFor({ state: 'hidden' });
    await page.keyboard.press('Escape');
    await proof.waitFor({ state: 'hidden' });
    assert(included.every((r) => !/八折|折扣/.test(r.knowledge.name)));
    const discount = audit.decisions.find(
      (r) => r.outcome === 'exclude' && /八折|折扣/.test(r.knowledge.name),
    );
    if (env.M1_KC_REQUIRE_DISCOUNT === '1') assert(discount, '该版应保留折扣前提的排除理由');
    const rejected =
      discount ||
      audit.decisions.find(
        (r) =>
          r.outcome === 'exclude' && r.review.some((c) => c.code === 'S3' && c.verdict === 'fail'),
      );
    assert(rejected, '第一单元应至少有一个可追溯的前提知识反例');
    await page.getByRole('button', { name: /查看未入选候选/ }).click();
    await page.getByRole('button', { name: rejected.knowledge.name, exact: true }).click();
    await proof.getByText('已排除', { exact: true }).waitFor();
    const boundary = proof
      .getByRole('tabpanel', { name: '范围 · 4' })
      .getByRole('article')
      .filter({ has: page.getByRole('heading', { name: /S3.*前提知识边界/ }) });
    await boundary.getByText('不符合', { exact: true }).waitFor();
    assert((await boundary.getByRole('button').count()) > 0);
    assert.doesNotMatch(await boundary.innerText(), /\bn\d+\b|\bu\d+_k_/);
    if (env.M1_KC_SCREENSHOT) await page.screenshot({ path: env.M1_KC_SCREENSHOT });
    const merged = audit.decisions.find((r) => r.outcome === 'merge');
    if (merged) {
      const target = included.find((r) => r.knowledge.key === merged.merge_key);
      assert(target);
      await page.getByRole('button', { name: /返回候选列表/ }).click();
      await page.getByRole('button', { name: merged.knowledge.name, exact: true }).click();
      await proof.getByText('已合并', { exact: true }).waitFor();
      await proof.getByText('并入《' + target.knowledge.name + '》', { exact: true }).waitFor();
    }
    assert.equal((await read(id)).revision, model.revision);
    assert.deepEqual(errors, []);
    console.log(
      '通过：两轮 × 13 条、教材原页、排除依据「' +
        rejected.knowledge.name +
        '」；草稿 v' +
        model.number +
        ' 修订号 ' +
        model.revision +
        '。',
    );
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
