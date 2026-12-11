// 用固定的到期建议核对已部署学生页，拦截复测提交以避免产生真实检测与评价。
const assert = require('node:assert/strict');
const { randomUUID } = require('node:crypto');
const { chromium } = require('playwright');

async function run() {
  const origin = process.env.M1_TEST_DOMAIN_ORIGIN ?? 'http://127.0.0.1:5184';
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    const space = {
      space_id: randomUUID(),
      target_title: '第一单元复测验证',
      textbook_title: '分数除法',
      application_version: 1,
    };
    const suggestion = {
      request_id: randomUUID(),
      goal_item_id: randomUUID(),
      aspect_code: 'transfer',
      title: '求整体量',
    };
    const received = [];
    await page.route('**/api/m1/**', async (route) => {
      const url = new URL(route.request().url());
      const resource = url.pathname.split('/').at(-1);
      let json;
      if (resource === 'session') {
        json = {
          session_id: 'retest-fixture',
          csrf_token: 'test',
          expires_at: new Date(Date.now() + 3600000).toISOString(),
          account: {
            account_id: 'student',
            role: 'student',
            display_name: '复测验收',
            usage_gaps: [],
          },
        };
      } else if (resource === 'workspace') {
        json = { space, adoption: { snapshot: { chapters: [], items: [] } } };
      } else if (resource === 'goal') {
        json = { pending: false, current: null, retest: suggestion };
      } else if (resource === 'conversation' && url.searchParams.get('view') === 'current') {
        json = {
          current: { current_activity: null, path: [], allowed_actions: [], latest_message_seq: 0 },
        };
      } else if (resource === 'detection-plans') {
        received.push(route.request().postDataJSON());
        return route.fulfill({ status: 202, json: { request_ref: suggestion.request_id } });
      } else if (resource === 'book') {
        return route.fulfill({ status: 404, json: {} });
      } else {
        json = { items: [], next_cursor: null, recent_space_id: null };
      }
      await route.fulfill({ json });
    });
    await page.goto(origin + '/student/?space=' + space.space_id);
    const offer = page.locator('.retest-offer');
    const start = offer.getByRole('button', { name: '开始复测' });
    await start.waitFor();
    assert.match(await offer.innerText(), /求整体量/);
    assert.match(await offer.innerText(), /迁移/);
    await offer.getByRole('button', { name: '明天再说' }).click();
    await offer.waitFor({ state: 'hidden' });
    await page.reload();
    await page.getByRole('button', { name: '切换学习空间' }).waitFor();
    assert.equal(await offer.isVisible(), false);
    assert.equal(received.length, 0);
    await page.clock.setFixedTime(new Date(Date.now() + 86401000));
    await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
    await start.click();
    await offer.waitFor({ state: 'hidden' });
    assert.deepEqual(received, [
      {
        request_id: suggestion.request_id,
        goal_item_id: suggestion.goal_item_id,
        aspect_code: 'transfer',
      },
    ]);
    assert.doesNotMatch(await page.locator('body').innerText(), /收到未声明的响应/);
    console.log('复测建议可延后、刷新保留、到期恢复；点击后仅提交一次指定任务与方面。');
  } finally {
    await browser.close();
  }
}

run().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
