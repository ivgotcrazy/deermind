// 两个已发布的学习空间：单任务并有未完成评价，以及两章三项目标、一个可选任务。
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

async function resizeReader(page, width) {
  const bar = await page.getByRole('separator', { name: '调整教材宽度' }).boundingBox();
  const y = bar.y + bar.height / 2;
  await page.mouse.move(bar.x + bar.width / 2, y);
  await page.mouse.down();
  await page.mouse.move(page.viewportSize().width - width, y, { steps: 15 });
  await page.mouse.up();
}

async function run(page) {
  const env = process.env;
  const origin = env.M1_TEST_DOMAIN_ORIGIN;
  const evidence = env.M1_TEST_DOMAIN_BROWSER_EVIDENCE;
  const single = env.M1_TEST_STUDY_SPACE,
    multi = env.M1_TEST_BOOK_MULTI_SPACE;
  assert.ok(origin && evidence && single && multi && single !== multi);
  await fs.mkdir(evidence, { recursive: true });
  const errors = [];
  page.on('pageerror', (err) => errors.push(err.message));
  const login = await page.request.post(origin + '/api/m1/auth/sign-in', {
    headers: { Origin: origin },
    data: {
      login_identifier: env.M1_TEST_DOMAIN_STUDENT_LOGIN,
      password: env.M1_TEST_DOMAIN_STUDENT_PASSWORD,
    },
  });
  assert.ok(login.ok(), '学生登录失败');
  const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
  const base = (id) => origin + '/api/m1/learning-spaces/' + id;
  const get = async (id, suffix) => {
    const r = await page.request.get(base(id) + suffix, {
      headers: { 'X-Expected-Session': session.session_id },
    });
    assert.ok(r.ok(), suffix);
    return r.json();
  };
  const pane = page.locator('.reader-pane');
  const reader = pane.locator('.book-reader');
  const toggle = reader.getByRole('checkbox', { name: '只看目标要求' });
  const trigger = reader.getByRole('combobox', { name: '学习状态' });
  const overview = reader.getByRole('region', { name: '学习概览' });
  const tasks = reader.locator('.task-row');
  const visit = async (id) => {
    await page.goto(origin + '/student/?space=' + id);
    await toggle.waitFor();
  };
  const shot = (name) =>
    pane.screenshot({ path: path.join(evidence, name + '.png'), animations: 'disabled' });
  const status = (label) => page.getByRole('option', { name: new RegExp('^' + label) });

  await visit(single);
  await resizeReader(page, 560);
  assert.equal(await toggle.isChecked(), true);
  assert.equal(await tasks.count(), 1);
  const checkBounds = await toggle.boundingBox(),
    triggerBounds = await trigger.boundingBox();
  assert.ok(
    triggerBounds.width < 210 &&
      Math.abs(
        triggerBounds.y + triggerBounds.height / 2 - (checkBounds.y + checkBounds.height / 2),
      ) < 8,
    '宽栏筛选使用一行',
  );
  assert.equal(await overview.locator('progress').count(), 0);
  await shot('01-single');
  const evaluation = await get(single, '/goal');
  assert.equal(evaluation.evaluation_processing, 'failed');
  assert.ok(evaluation.current?.current_state_applied);
  await overview.getByText('本次评价未完成，当前显示上次结果。').waitFor();
  await tasks.first().click();
  await reader.locator('.book-detail').waitFor();
  await reader.getByText('本次评价未完成，当前显示上次结果。').waitFor();
  await shot('03-incomplete');

  await visit(multi);
  await resizeReader(page, 560);
  assert.equal(await tasks.count(), 3);
  assert.equal(await reader.locator('.task-group').count(), 2);
  assert.equal(await overview.locator('progress').getAttribute('max'), '3');
  const firstChapter = reader.getByRole('button', { name: '分率与单位量', exact: true });
  await firstChapter.waitFor();
  await shot('02-chapters');
  await toggle.click();
  assert.equal(await tasks.count(), 4);
  await trigger.click();
  await status('全部').filter({ hasText: '4' }).waitFor();
  await status('可选学习').filter({ hasText: '1' }).click();
  assert.equal(await tasks.count(), 1);
  await toggle.click();
  assert.equal(await tasks.count(), 3);
  assert.match(await trigger.innerText(), /全部/);
  await toggle.click();
  await trigger.click();
  await status('暂无达标结论').click();
  assert.equal(await tasks.count(), 3);
  await firstChapter.click();
  assert.equal(await toggle.isChecked(), false);
  assert.match(await trigger.innerText(), /暂无达标结论/);
  assert.equal(await tasks.count(), 2);
  await reader.getByRole('button', { name: '看本章原页 ↗' }).click();
  await reader.getByAltText('所选教材原页').evaluate((img) => img.decode());
  const originalPage = reader.getByRole('combobox', { name: '教材原页' });
  const sourcePage = await originalPage.innerText();
  await reader.getByRole('button', { name: '下一页' }).click();
  const pageLabel = await originalPage.innerText();
  assert.notEqual(pageLabel, sourcePage);
  await reader.getByRole('button', { name: '任务列表', exact: true }).click();
  await reader.getByRole('button', { name: '原始教材', exact: true }).click();
  assert.equal(await originalPage.innerText(), pageLabel);
  await reader.getByRole('button', { name: '任务列表', exact: true }).click();
  await reader.getByRole('button', { name: '全书', exact: true }).click();

  await resizeReader(page, 305);
  const bounds = await reader.boundingBox();
  assert.ok(bounds.width < 350, JSON.stringify(bounds));
  const row = tasks.first();
  const title = await row.locator('.task-name').boundingBox();
  const state = await row.locator('.task-state').boundingBox();
  assert.ok(state.y >= title.y + title.height - 1);
  assert.ok(await reader.evaluate((el) => el.scrollWidth <= el.clientWidth));
  await trigger.click();
  const menu = page.getByRole('listbox');
  await status('全部').waitFor();
  const popup = await menu.evaluate((el) => {
    const b = el.getBoundingClientRect(),
      style = getComputedStyle(el);
    return {
      left: b.left,
      right: b.right,
      background: style.backgroundColor,
      border: style.borderTopWidth,
      hits: el.contains(document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2)),
    };
  });
  const panel = await pane.boundingBox();
  assert.ok(
    popup.left >= panel.x && popup.right <= panel.x + panel.width + 1,
    JSON.stringify(popup),
  );
  assert.equal(popup.background, 'rgb(255, 255, 255)');
  assert.equal(popup.border, '1px');
  assert.ok(popup.hits);
  await shot('04-narrow-menu');
  await page.keyboard.press('Escape');
  await menu.waitFor({ state: 'hidden' });
  assert.ok(await trigger.evaluate((el) => document.activeElement === el));
  await trigger.click();
  await status('已达标').click();
  await reader.getByText('当前范围和筛选下没有任务。').waitFor();
  await trigger.click();
  await status('全部').click();
  assert.equal(await tasks.count(), 4);

  // 仅补测服务器暂时没有的故障组合；上面四个走查场景均用真实 HTTP 响应。
  const goalUrl = base(single) + '/goal';
  let response = { json: { ...evaluation, current: null, evaluation_processing: 'failed' } };
  await page.route(goalUrl, (route) => route.fulfill(response));
  await visit(single);
  await overview.getByText('本次评价未完成，暂时无法判断是否达标。').waitFor();
  response = {
    json: { ...evaluation, current: null, pending: true, evaluation_processing: 'pending' },
  };
  await visit(single);
  await overview.getByText('评价更新中。').waitFor();
  response = {
    status: 503,
    json: { error: { code: 'unavailable', message: '读取失败', issues: [], retryable: true } },
  };
  await visit(single);
  await overview.getByRole('alert').waitFor();
  await toggle.click();
  await page.unroute(goalUrl);
  await overview.getByRole('button', { name: '重试读取' }).click();
  await overview.getByText('本次评价未完成，当前显示上次结果。').waitFor();
  assert.equal(await toggle.isChecked(), false);
  assert.deepEqual(errors, []);
  console.log(
    JSON.stringify(
      {
        single,
        multi,
        chapters: 2,
        required: 3,
        optional: 1,
        narrowWidth: bounds.width,
        popup,
        extraStates: ['failed_without_result', 'pending', 'read_retry'],
      },
      null,
      2,
    ),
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
    await run(page);
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
