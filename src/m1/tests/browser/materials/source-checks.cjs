// 原页核对的集群走查。只有显式指定的操作副本会被编辑。
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

async function run() {
  const book = process.env.M1_REVIEW_BOOK;
  const id = process.env.M1_REVIEW_EDITION;
  const writable = process.env.M1_REVIEW_WRITABLE_EDITION === id;
  assert(book && id);
  const origin = process.env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5184';
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1510, height: 930 } });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(origin + '/admin/');
    await page.getByLabel('账号', { exact: true }).fill(process.env.M1_ADMIN_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(process.env.M1_ADMIN_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    await page.getByRole('navigation', { name: '管理功能' }).waitFor();
    const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
    const path = '/api/m1/textbooks/' + book + '/editions/' + id;
    async function read() {
      const response = await page.request.get(origin + path, {
        headers: { 'X-Expected-Session': session.session_id },
      });
      assert(response.ok(), '未能读取教材内容');
      return response.json();
    }
    const before = await read();
    assert(before.status === 'draft' && before.source_checks?.length);
    const headers = { 'X-Expected-Session': session.session_id };
    const courses = await (
      await page.request.get(origin + '/api/m1/course-catalog', { headers })
    ).json();
    const course = courses.find((c) => c.textbook_id === book);
    assert(course);
    const domains = await (await page.request.get(origin + '/api/m1/domains', { headers })).json();
    const domain = domains.items.find((d) => d.object_ref.object_id === course.domain_id);
    assert(domain);
    await page
      .getByRole('navigation', { name: '管理功能' })
      .getByRole('button', { name: '领域管理' })
      .click();
    await page.getByRole('button', { name: domain.name, exact: true }).click();
    await page.getByRole('button', { name: course.name, exact: true }).click();
    const versionsTab = page
      .getByRole('navigation', { name: '教材详情视图' })
      .getByRole('button', { name: '教材内容', exact: true });
    await versionsTab.click();
    const row = page.getByRole('row').filter({
      has: page.getByRole('button', { name: new RegExp(' · v' + before.number + '$') }),
    });
    const panel = page.getByRole('tree', { name: '教材内容' });
    const pending = before.source_checks.filter(
      (c) => !c.resolution && !['text', 'figure', 'not_required'].includes(c.state),
    );
    assert(pending.length);
    await row
      .getByRole('button', { name: '待核对 ' + pending.length + ' 项', exact: true })
      .waitFor();
    const direct = origin + '/admin/?textbook=' + book + '&tree=' + id + '#textbooks';
    const item = (check) => panel.locator('[data-check-key="' + check.key + '"]');
    for (const name of [new RegExp(' · v' + before.number + '$'), '去核对', /待核对/]) {
      await row.getByRole('button', { name, exact: true }).click();
      await item(pending[0]).locator('.check-detail').waitFor();
      assert((await panel.locator('[data-node-id]:visible').count()) > 1);
      assert.equal(
        await panel.locator('[data-node-id]:visible').count(),
        await panel.locator('.node-kind:visible').count(),
      );
      await versionsTab.click();
    }
    const anchor = pending.find((c) => c.node_id);
    if (anchor) {
      const addressed = new URL(direct);
      addressed.searchParams.set('node', anchor.node_id);
      await page.goto(addressed.href);
      await panel.waitFor();
      assert.equal(await panel.locator('.check-detail:visible').count(), 0);
    }
    await page.goto(direct);
    await item(pending[0]).locator('.check-detail').waitFor();
    // 从收起的路径逐条导航，页码及未绑定节点都须可辨。
    const expanded = async (check) => {
      for (let i = 0; i <= pending.length; i++) {
        if (await item(check).locator('.check-detail').isVisible()) return;
        const next = page.getByRole('button', { name: /^(?:下一处核对|下一项待核对|定位待核对)/ });
        await next.click();
      }
      assert.fail('没能从树中定位核对项 ' + check.key);
    };
    async function save(button) {
      const response = page.waitForResponse(
        (r) => r.url().endsWith(path) && r.request().method() === 'POST',
      );
      await button.click();
      assert((await response).ok(), '处理核对项失败');
    }
    for (const candidate of pending) {
      await expanded(candidate);
      const detail = item(candidate).locator('.check-detail');
      await detail.getByText('可能的问题', { exact: true }).waitFor();
      await detail.getByText('请核对', { exact: true }).waitFor();
      assert.equal(await detail.locator('.source-notes:visible').count(), 0);
      await detail.getByRole('button', { name: '展开原页依据' }).click();
      const text = await detail.innerText();
      assert(text.includes(candidate.evidence) && text.includes(candidate.location));
      if (candidate.figure_box && candidate.evidence.startsWith('现有裁图可能截断原图'))
        assert(text.includes('若只少了装饰'));
      else if (candidate.instruction) assert(text.includes(candidate.instruction));
      await detail.getByRole('button', { name: '收起原页依据' }).click();
      await item(candidate).getByRole('button', { name: '对照原页' }).click();
      const source = before.pages.find((p) => p.page_id === candidate.page_id);
      assert(
        (await page.locator('.original-view .page-choice').innerText()).includes(
          '书页 ' + source.printed,
        ),
      );
      if (!candidate.node_id)
        await item(candidate)
          .getByText(/未定位到节点/)
          .waitFor();
    }
    const check = pending.find((c) => c.node_id) ?? pending[0];
    await expanded(check);
    await item(check).getByRole('button', { name: '对照原页' }).click();
    const printed = before.pages.find((p) => p.page_id === check.page_id).printed;
    assert(
      (await page.locator('.original-view .page-choice').innerText()).includes('书页 ' + printed),
    );
    await page.getByAltText('所选教材原页').evaluate((image) => image.decode());
    // 视口内必须同时看得到疑点标题和正文开头，只有操作按钮可见不能算成功定位。
    await page.waitForFunction(
      (key) => {
        const card = document.querySelector('[data-check-key="' + window.CSS.escape(key) + '"]');
        const tree = card?.closest('[role="tree"]');
        if (!card || !tree) return false;
        const box = tree.getBoundingClientRect();
        const heading = card.querySelector('.check-toggle')?.getBoundingClientRect();
        const fact = card.querySelector('.check-detail p')?.getBoundingClientRect();
        return heading && fact && heading.top >= box.top - 1 && fact.bottom <= box.bottom + 1;
      },
      check.key,
      { timeout: 3500 },
    );
    if (check.figure_box) {
      const mark = page.locator('.original-view .reference-mark');
      const left = await mark.evaluate((el) => {
        const img = el.parentElement.querySelector('img').getBoundingClientRect();
        return Math.round((1000 * (el.getBoundingClientRect().left - img.left)) / img.width);
      });
      assert.equal(left, check.figure_box[0]);
      const fits = await mark.evaluate((el) => {
        const pane = el.closest('.original-view');
        const top = pane.querySelector('.paging').getBoundingClientRect().bottom;
        const bottom = pane.getBoundingClientRect().bottom;
        const rect = el.getBoundingClientRect();
        return rect.top >= top - 1 && (rect.height > bottom - top || rect.bottom <= bottom + 1);
      });
      assert(fits, '核对区域应自动滚动到翻页栏下方的可见范围');
    }
    if (process.env.M1_REVIEW_SCREENSHOT)
      await page.screenshot({ path: process.env.M1_REVIEW_SCREENSHOT });
    await page.setViewportSize({ width: 1050, height: 850 });
    const card = item(check);
    await card.getByRole('button', { name: '展开原页依据' }).click();
    assert(await card.evaluate((el) => el.scrollWidth <= el.clientWidth + 1));
    // 侧栏在 900px 折叠，略高于断点才能测到不足 300px 的双栏卡片。
    await page.setViewportSize({ width: 920, height: 850 });
    assert(
      await card.evaluate((el) => el.clientWidth < 300 && el.scrollWidth <= el.clientWidth + 1),
    );
    await card.getByRole('button', { name: '收起原页依据' }).click();
    await page.setViewportSize({ width: 1510, height: 930 });
    await page.getByRole('button', { name: '显示已核对记录' }).click();
    await item(check).locator('.check-detail').waitFor();
    if (writable) {
      assert(
        before.base_edition_id && before.source_checks.some((c) => c.key === 'missing-question'),
      );
      await expanded(check);
      await save(item(check).getByRole('button', { name: '标记原内容正确' }));
      await item(check).getByText('已保留', { exact: true }).waitFor();
      await save(item(check).getByRole('button', { name: '重新核对' }));
      await item(check).getByRole('button', { name: '编辑节点' }).click();
      const editor = page.locator('.node-editor');
      await editor.getByLabel('目录短标题').fill('孵化期的数量关系');
      await save(editor.getByRole('button', { name: '保存并完成核对' }));
      await item(check).getByText('已校正', { exact: true }).waitFor();
      const missing = before.source_checks.find((c) => c.key === 'missing-question');
      await expanded(missing);
      await item(missing).getByRole('button', { name: '补内容节点' }).click();
      await editor
        .locator('.el-form-item')
        .filter({ has: page.getByText('类型', { exact: true }) })
        .locator('.el-select__wrapper')
        .click();
      await page.getByRole('option', { name: '练习', exact: true }).click();
      await editor.getByLabel('目录短标题').fill('长颈鹿的饮水量');
      await editor.getByLabel('正文', { exact: true }).fill(missing.fact);
      await save(editor.getByRole('button', { name: '保存并完成核对' }));
      await item(missing).getByText('已校正', { exact: true }).waitFor();
      await page.reload();
      const after = await read();
      for (const c of after.source_checks)
        assert(c.resolution === 'resolved' && c.reviewed_at && c.reviewed_by);
      const target = after.nodes.find(
        (n) => n.node_id === after.source_checks.find((c) => c.key === missing.key).node_id,
      );
      assert(
        target.content.text === missing.fact && target.covered_page_ids.includes(missing.page_id),
      );
      await panel.waitFor();
      assert.equal(await panel.locator('.check-badge').count(), 0);
      await page.getByRole('button', { name: '显示已核对记录' }).click();
    } else {
      assert.equal((await read()).revision, before.revision);
    }
    assert.deepEqual(errors, []);
    console.log(
      JSON.stringify({
        edition: before.number,
        pages: before.pages.length,
        pending: pending.length,
        writable,
      }),
    );
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
