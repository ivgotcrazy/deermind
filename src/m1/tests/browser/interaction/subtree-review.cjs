// 在已有「线段图」验收活动中，验证目录折叠时的完整回看。使用合成账号登录并保存本机截图，复用已有聊天记录。
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

async function review(page) {
  const env = process.env;
  const origin = env.M1_TEST_DOMAIN_ORIGIN;
  const scope = env.M1_TEST_STUDY_SPACE;
  const out = env.M1_TEST_DOMAIN_BROWSER_EVIDENCE;
  assert.ok(origin && scope && out);
  const root = origin + '/api/m1';
  const base = root + '/learning-spaces/' + scope;
  const login = await page.request.post(root + '/auth/sign-in', {
    headers: { Origin: origin },
    data: {
      login_identifier: env.M1_TEST_DOMAIN_STUDENT_LOGIN,
      password: env.M1_TEST_DOMAIN_STUDENT_PASSWORD,
    },
  });
  assert.ok(login.ok());
  const session = await (await page.request.get(root + '/auth/session')).json();
  const headers = { 'X-Expected-Session': session.session_id };
  async function get(route) {
    const response = await page.request.get(base + route, { headers });
    assert.equal(response.status(), 200, route);
    return response.json();
  }
  const found = await get('/activity-history?activity_type=question_answer&limit=100');
  const chart = found.items.find((item) => item.name === '三种花的数量柱状图比较');
  assert.ok(chart, '需要真实柱状图验收活动');
  const lineage = (
    await get('/conversation?view=activity_path&activity_ref=' + chart.activity_ref.activity_id)
  ).items;
  const index = lineage.findIndex((item) => item.name === '线段图');
  assert.ok(index >= 0 && lineage.length >= index + 3);
  const selected = lineage[index];
  const aid = selected.activity_ref.activity_id;
  const figureId = lineage[index + 1].activity_ref.activity_id;
  const read = (id, extra = '') => get('/conversation?view=messages&activity_ref=' + id + extra);

  await page.goto(origin + '/student/?space=' + scope);
  const history = page.getByRole('complementary', { name: '活动目录' });
  await history.locator('.activity-open').first().waitFor();
  const row = (id) => history.locator('li[data-activity="' + id + '"] > .activity');
  for (const item of lineage.slice(0, index)) {
    const arrow = row(item.activity_ref.activity_id).locator('.tree-toggle');
    if ((await arrow.getAttribute('aria-expanded')) !== 'true') await arrow.click();
  }
  const toggle = row(aid).locator('.tree-toggle');
  if ((await toggle.getAttribute('aria-expanded')) === 'true') await toggle.click();
  assert.equal(await row(figureId).count(), 0);
  await row(aid).locator('.activity-open').click();
  const chat = page.getByRole('region', { name: '学习对话' });
  await chat.locator('.history-notice').waitFor();
  const all = (await read(aid, '&limit=100')).items;
  assert.equal(all[0].role, 'student');
  assert.match(all[0].parts[0].text, /什么是线段图/);
  const first = '#study-message-' + all[0].message_id;
  await chat.locator(first).waitFor();
  assert.equal(await chat.locator('article').first().getAttribute('id'), first.slice(1));
  assert.ok(await chat.locator('.chat-content').evaluate((el) => el.scrollTop < 2));

  const expectedOwners = new Set(lineage.slice(index).map((a) => a.activity_ref.activity_id));
  const owners = new Set(all.map((m) => m.activity_ref.activity_id));
  assert.deepEqual(owners, expectedOwners);
  // 用全空间记录独立核对这棵子树，避免页面和子树接口同时漏掉一条消息却仍通过。
  const stream = await get(
    '/conversation?view=messages&limit=100&after_seq=' + (all[0].message_seq - 1),
  );
  const inBranch = stream.items.filter((m) => expectedOwners.has(m.activity_ref?.activity_id));
  assert.deepEqual(
    all.map((m) => m.message_id),
    inBranch.map((m) => m.message_id),
  );
  assert.equal(new Set(all.map((m) => m.message_id)).size, all.length);
  assert.ok(all.every((m, i) => i === 0 || m.message_seq > all[i - 1].message_seq));
  const ids = [];
  let cursor;
  let upper;
  do {
    const chunk = await read(
      aid,
      '&limit=2' + (cursor ? '&cursor=' + encodeURIComponent(cursor) : ''),
    );
    upper ??= chunk.upper_seq;
    assert.equal(chunk.upper_seq, upper);
    ids.push(...chunk.items.map((m) => m.message_id));
    cursor = chunk.next_cursor;
  } while (cursor);
  assert.deepEqual(
    ids,
    all.map((m) => m.message_id),
  );
  assert.deepEqual(
    await chat.locator('article').evaluateAll((els) => els.map((el) => el.id)),
    ids.map((id) => 'study-message-' + id),
  );
  const notices = await chat.locator('.history-transition').allTextContents();
  for (const item of lineage.slice(index)) {
    assert.ok(
      notices.some((notice) => notice.includes(item.name)),
      '缺少活动提示 ' + item.name,
    );
  }
  const leaf = (await read(chart.activity_ref.activity_id)).items;
  assert.ok(
    leaf.length && leaf.every((m) => m.activity_ref.activity_id === chart.activity_ref.activity_id),
  );

  await fs.mkdir(out, { recursive: true });
  for (const [name, graphic] of [
    ['四等分讲解', '.fraction'],
    ['柱状图', '[data-chart="bar"] svg'],
  ]) {
    const graph = chat.locator(graphic).first();
    await graph.scrollIntoViewIfNeeded();
    assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
    await page.screenshot({ path: path.join(out, name + '.png') });
  }
  await chat.getByRole('button', { name: '回到当前学习' }).click();
  await chat.locator('.history-notice').waitFor({ state: 'hidden' });
  console.log(
    JSON.stringify({
      activity: selected.name,
      first: all[0].message_seq,
      last: all.at(-1).message_seq,
      count: all.length,
      owners: [...owners],
      pageSize: 2,
      upper,
    }),
  );
}
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    await review(await browser.newPage({ viewport: { width: 1440, height: 900 } }));
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
