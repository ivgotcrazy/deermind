// 用指定教材草稿验证目录、题内原图和原页联动，全程只读。
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

(async () => {
  const book = process.env.M1_REVIEW_BOOK,
    tree = process.env.M1_REVIEW_TREE;
  assert(book && tree, '须指定教材和教材内容草稿。');
  const origin = process.env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5184';
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1520, height: 920 } });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(origin + '/admin/');
    await page.getByLabel('账号', { exact: true }).fill(process.env.M1_ADMIN_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(process.env.M1_ADMIN_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    await page.getByRole('navigation', { name: '管理功能' }).waitFor();
    const url = origin + '/admin/?' + new URLSearchParams({ textbook: book, tree }) + '#textbooks';
    await page.goto(url);
    const scope = page.getByRole('tree', { name: '教材内容' });
    const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
    const response = await page.request.get(
      origin + '/api/m1/textbooks/' + book + '/editions/' + tree,
      { headers: { 'X-Expected-Session': session.session_id } },
    );
    assert(response.ok());
    const edition = await response.json();
    const ordered = edition.nodes.toSorted((a, b) => a.sibling_order - b.sibling_order);
    const onPage = (p) =>
      ordered.filter(
        (n) =>
          n.covered_page_ids.length === 1 &&
          n.covered_page_ids[0] === edition.pages.find((x) => x.printed === p).page_id,
      );
    const examples = onPage('2').filter((n) => n.node_kind === 'example');
    assert.equal(examples.length, 2);
    const label = (n) => scope.locator('[data-node-id="' + n.node_id + '"]');
    const dialog = page.getByRole('dialog');
    for (const ex of examples) {
      await label(ex).click();
      await dialog.getByRole('heading', { name: ex.content.short_title }).waitFor();
      const methods = ordered.filter(
        (n) => n.parent_id === ex.node_id && n.node_kind === 'solution',
      );
      assert.equal(methods.length, 2);
      for (const method of methods) {
        const part = dialog.locator('[data-part-id="' + method.node_id + '"]');
        await part.getByText(method.content.text, { exact: true }).waitFor();
        await part.locator('figure img').evaluate((img) => img.decode());
        assert.equal(await label(method).count(), 0);
      }
      if (process.env.M1_TREE_SCREENSHOT && ex === examples[0])
        await page.screenshot({ path: process.env.M1_TREE_SCREENSHOT });
      await dialog.getByRole('button', { name: '查看第 2 页原件' }).click();
      await page.getByLabel('所选节点的原图位置').waitFor();
    }
    const practice = onPage('3').find(
      (n) => n.node_kind === 'exercise' && n.content?.text === '练一练',
    );
    const group = label(practice).locator('..');
    await group.locator('.el-tree-node__expand-icon').click();
    const sub = ordered.filter((n) => n.parent_id === practice.node_id);
    assert.equal(sub.length, 4);
    for (const item of sub) await label(item).waitFor();
    await label(sub[0]).click();
    await dialog.locator('figure img').nth(1).waitFor();
    assert.equal(await dialog.locator('figure img').count(), 2);
    await dialog.getByRole('button', { name: '查看第 3 页原件' }).click();
    assert((await page.locator('.original-view .page-choice').innerText()).includes('书页 3'));
    for (const [folio, kind] of [
      ['5', 'formula'],
      ['7', 'example'],
    ]) {
      const ref = onPage(folio).find((n) => n.node_kind === kind && n.content?.short_title);
      assert(ref);
      await page.goto(url.replace('#', '&node=' + ref.node_id + '#'));
      const current = scope.locator('.is-current > .el-tree-node__content').first();
      await current.click();
      await dialog.locator('[data-part-id="' + ref.node_id + '"]').waitFor();
      await dialog
        .locator('figure img')
        .first()
        .evaluate((img) => img.decode());
      await page.keyboard.press('Escape');
    }
    assert.deepEqual(errors, []);
    console.log('两道折纸例题、两种原解、四道练习、两张小问图、板书和跳绳例题通过。');
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
