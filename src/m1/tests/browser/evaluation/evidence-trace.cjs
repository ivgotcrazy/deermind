// 在已有作答的空间双向核对评价证据和原始事件，并用另一空间验证读取边界。
const assert = require('node:assert/strict');
const { mkdir, writeFile } = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

async function run() {
  const origin = process.env.M1_TEST_DOMAIN_ORIGIN,
    directory = process.env.M1_TEST_DOMAIN_BROWSER_EVIDENCE;
  const target = process.env.M1_TEST_EVIDENCE_TARGET;
  assert.ok(origin && directory && target);
  await mkdir(directory, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    page.setDefaultTimeout(12000);
    const capture = (name) =>
      page.screenshot({ path: path.join(directory, name + '.png'), animations: 'disabled' });
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await page.goto(origin + '/admin/#spaces');
    await page.getByLabel('账号', { exact: true }).fill(process.env.M1_TEST_DOMAIN_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(process.env.M1_TEST_DOMAIN_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    const workspace = page.locator('.space-workspace');
    const field = workspace.getByLabel('查找空间');
    await field.fill(target);
    await workspace.getByRole('button', { name: '搜索', exact: true }).click();
    const row = workspace.getByRole('row').filter({ hasText: target });
    await row.waitFor();
    await capture('01-space');
    await row.getByRole('button').click();
    const chapter = workspace
      .getByRole('navigation', { name: '教材章节' })
      .getByRole('button')
      .first();
    assert.notEqual(await chapter.innerText(), '未题名章节');
    await chapter.click();
    await workspace.locator('.adopted-content article').first().waitFor();
    await capture('02-book');
    const tabs = workspace.getByRole('navigation', { name: '空间详情' });
    await tabs.getByRole('button', { name: '学习目标' }).click();
    await page.goBack();
    await chapter.waitFor();
    await tabs.getByRole('button', { name: '学习目标' }).click();
    const aspect = workspace
      .locator('.aspect-row')
      .filter({ has: page.getByText('独立', { exact: true }) })
      .first();
    await aspect.waitFor();
    const current = await workspace.locator('.result-overview strong').innerText();
    const targetList = page.waitForResponse((r) => r.ok() && r.url().includes('view=target'));
    await aspect.getByRole('button', { name: /评价证据/ }).click();
    const summary = await (await targetList).json();
    assert.ok(summary.items.length && summary.items.every((x) => x.aspect_code === 'independent'));
    assert.equal(new Set(summary.items.map((x) => x.method_id)).size, 1);
    const chosen = summary.items.find((x) => x.verdict === 'positive' && x.timed_event_id);
    assert.ok(chosen);
    const id = chosen.evidence_ref.id,
      event = chosen.timed_event_id;
    const evidence = page.getByRole('dialog', { name: '评价证据' });
    const readDetail = page.waitForResponse(
      (r) => r.ok() && r.url().includes('view=evidence') && r.url().includes(id),
    );
    await evidence.locator('[data-evidence="' + id + '"]').click();
    const detailBasis = (await (await readDetail).json()).evidence;
    await evidence.getByRole('button', { name: '查看原始作答' }).click();
    const original = evidence.getByRole('region', { name: '来源事实' });
    await original.waitFor();
    if (detailBasis.use_review) {
      await original.getByRole('heading', { name: '当次题面' }).waitFor();
      if (!(await original.locator('.rich-content').count())) {
        assert.equal(
          await original.locator('.issued-prompt').innerText(),
          detailBasis.use_review.prompt,
        );
      }
    }
    const answer = await original.locator('.origin-text').innerText();
    assert.ok(answer.length > 0);
    await capture('03-goal-basis');
    await page.reload();
    await original.waitFor();
    assert.equal(await original.locator('.origin-text').innerText(), answer);
    await evidence.getByRole('button', { name: '返回证据列表' }).click();
    await evidence.getByRole('button', { name: '关闭', exact: true }).click();
    await tabs.getByRole('button', { name: '空间事件' }).click();
    const rows = workspace.locator('.el-table__body tbody tr');
    await rows.first().waitFor();
    const seqs = await rows.locator('td:first-child').allTextContents();
    assert.ok(seqs.every((x, i) => i === 0 || Number(x) < Number(seqs[i - 1])));
    const number = workspace.getByPlaceholder('输入序号或事件编号');
    await number.fill(event);
    await workspace.getByRole('button', { name: '筛选', exact: true }).click();
    const source = rows.filter({ hasText: '提交作答' });
    await source.waitFor();
    const marker = source.getByRole('button', { name: /条评价证据引用/ });
    await marker.waitFor();
    await source.getByRole('button', { name: '查看详情' }).click();
    const detail = page.getByRole('dialog', { name: '事件详情' });
    await detail.getByText(answer, { exact: true }).waitFor();
    const currentScope = new URLSearchParams(new URL(page.url()).hash.split('?')[1]).get('space');
    const api = origin + '/api/m1/learning-spaces';
    const session = await page.request.get(origin + '/api/m1/auth/session', {
      headers: { Origin: origin },
    });
    assert.equal(session.status(), 200);
    const headers = { Origin: origin, 'X-Expected-Session': (await session.json()).session_id };
    const read = (url) => page.request.get(url, { headers });
    const scopedEvent = await read(api + '/' + currentScope + '/events/' + event);
    assert.equal(scopedEvent.status(), 200);
    const facts = await scopedEvent.json();
    assert.equal(facts.content.text, answer);
    const day = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Shanghai' }).format(
      new Date(facts.event.occurred_at),
    );
    const filter = new URLSearchParams({
      day,
      event_id: event,
      activity_id: facts.event.activity_id,
      event_type: 'AnswerSubmitted',
    });
    const exact = await read(api + '/' + currentScope + '/events?' + filter);
    assert.equal(exact.status(), 200);
    assert.deepEqual(
      (await exact.json()).items.map((item) => item.event_id),
      [event],
    );
    // 使用真实存在的事件和另一个空间，404 才能证明系统检查了空间归属。
    const otherSpaces = await read(api);
    assert.equal(otherSpaces.status(), 200);
    const other = (await otherSpaces.json()).items.find((space) => space.space_id !== currentScope);
    assert.ok(other, '跨空间核对需要另一个已存在的空间');
    const wrongSpace = await read(api + '/' + other.space_id + '/events/' + event);
    assert.equal(wrongSpace.status(), 404);
    const identifiers = detail.getByRole('button', { name: '事件编号与关联记录' });
    await identifiers.click();
    await detail.getByText(event, { exact: true }).waitFor();
    await identifiers.click();
    await capture('04-event');
    await page.reload();
    await detail.getByText(answer, { exact: true }).waitFor();
    const reverse = page.waitForResponse((r) => r.ok() && r.url().includes('view=event'));
    await detail.getByRole('button', { name: /条评价证据引用/ }).click();
    const linked = await (await reverse).json();
    assert.ok(linked.items.some((x) => x.evidence_ref.id === id));
    assert.ok(linked.items.every((x) => x.source_event_refs.includes(event)));
    await evidence.locator('[data-evidence="' + id + '"]').click();
    await evidence.getByRole('button', { name: '查看原始作答' }).click();
    await original.waitFor();
    assert.equal(await original.locator('.origin-text').innerText(), answer);
    await capture('05-event-evidence');
    await page.goBack();
    await detail.getByText(answer, { exact: true }).waitFor();
    await detail.locator('.el-drawer__close-btn').click();
    assert.equal(await number.inputValue(), event);
    await number.fill('1');
    await workspace.getByRole('button', { name: '筛选', exact: true }).click();
    const creation = rows.filter({ hasText: '建立学习空间' });
    await creation.waitFor();
    assert.equal(await creation.getByRole('button', { name: /评价证据/ }).count(), 0);
    await number.fill('');
    await workspace.getByRole('button', { name: '筛选', exact: true }).click();
    const update = rows.filter({ hasText: '更新掌握状态' }).first();
    await update.getByRole('button', { name: '查看详情' }).click();
    await detail
      .getByText(/观测概率/)
      .first()
      .waitFor();
    await detail
      .getByText(/评估标准/)
      .first()
      .waitFor();
    await capture('06-update');
    await detail.locator('.el-drawer__close-btn').click();
    await workspace.getByRole('button', { name: '返回空间列表' }).click();
    assert.equal(await field.inputValue(), target);
    assert.deepEqual(errors, []);
    const report = {
      target,
      current,
      event,
      evidence: id,
      references: linked.items.length,
      answer,
    };
    await writeFile(path.join(directory, 'walkthrough.json'), JSON.stringify(report, null, 2));
    console.log(report);
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
