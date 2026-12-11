// 从学生的历史检测回看缺题提示，并替换同一响应的缺口字段验证新题单。
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

async function run() {
  const env = process.env;
  const origin = env.M1_TEST_DOMAIN_ORIGIN;
  const activity = env.M1_TEST_GAP_ACTIVITY;
  const title = env.M1_TEST_EVIDENCE_TARGET;
  assert(origin && activity && title);
  const browser = await chromium.launch({ executablePath: env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1500, height: 940 } });
    await page.goto(origin + '/student/');
    await page.getByLabel('账号', { exact: true }).fill(env.M1_STUDENT_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(env.M1_STUDENT_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    const picker = page.getByRole('button', { name: '切换学习空间', exact: true });
    if (!(await picker.innerText()).includes(title)) {
      await picker.click();
      await page.getByRole('listitem').filter({ hasText: title }).getByRole('button').click();
    }
    const history = page.locator('[data-activity="' + activity + '"] .activity-name');
    const card = page.getByRole('region', { name: '检测题单', exact: true });
    await history.click();
    await card.getByText('2 项缺题。', { exact: true }).waitFor();
    assert.equal(await card.getByRole('listitem').count(), 1);
    assert.match(await card.innerText(), /暂时没有满足本项达标要求和范围的新题/);
    assert.doesNotMatch(await card.innerText(), /理解|迁移/);
    await page.getByRole('button', { name: '回到当前学习', exact: true }).click();
    const gaps = ['理解 · 缺题。暂未找到符合要求的新题。', '迁移 · 缺题。可用题目已用于本题单。'];
    await page.route('**/conversation?**', async (route) => {
      const query = new URL(route.request().url()).searchParams;
      if (query.get('view') !== 'messages' || query.get('activity_ref') !== activity) {
        return route.continue();
      }
      const response = await route.fetch();
      const result = await response.json();
      for (const message of result.items) {
        for (const part of message.parts) {
          if (part.type === 'detection_plan') part.gaps = gaps;
        }
      }
      await route.fulfill({ response, json: result });
    });
    await history.click();
    await card.getByText(gaps[1], { exact: true }).waitFor();
    assert.deepEqual(await card.getByRole('listitem').allTextContents(), gaps);
    console.log('历史缺题提示保留数量；新题单清楚区分理解与迁移。');
  } finally {
    await browser.close();
  }
}

run().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
