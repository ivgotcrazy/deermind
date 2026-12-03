// 从已实际作答的课程空间验证整体任务、证据和来源活动之间的学生导航。
const assert = require('node:assert/strict');
const path = require('node:path');
const { readFileSync, mkdirSync } = require('node:fs');
const { chromium } = require('playwright');

async function walk() {
  const env = process.env;
  const manifest =
    env.M1_TEST_COURSE_REVIEW ??
    path.join(
      __dirname,
      '../../../deploy/environments/local-wsl/evidence/course-item-bank/review.json',
    );
  const fixed = JSON.parse(readFileSync(manifest, 'utf8'));
  const output =
    env.M1_TEST_COURSE_SCREENSHOTS ??
    path.join(__dirname, '../../../.artifacts/course-bank', fixed.extraction);
  mkdirSync(output, { recursive: true });
  const origin = env.M1_TEST_DOMAIN_ORIGIN ?? 'http://127.0.0.1:5184';
  const browser = await chromium.launch({ executablePath: env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1560, height: 900 } });
    await page.goto(origin + '/student/');
    await page.getByLabel('账号', { exact: true }).fill(env.M1_STUDENT_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(env.M1_STUDENT_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    const picker = page.getByRole('button', { name: '切换学习空间', exact: true });
    await picker.waitFor();
    if (!(await picker.innerText()).includes(fixed.title)) {
      await picker.click();
      const dialog = page.getByRole('dialog');
      const space = dialog.getByRole('listitem').filter({ hasText: fixed.title });
      await space.getByRole('button', { name: /进入空间|继续学习/ }).click();
    }
    const expand = page.getByRole('button', { name: '展开教材', exact: true });
    if (await expand.isVisible()) await expand.click();
    const reader = page.locator('.book-reader');
    await reader.getByRole('button', { name: '任务列表', exact: true }).click();
    await reader
      .getByRole('button', { name: new RegExp(fixed.title) })
      .first()
      .click();
    await reader.getByRole('heading', { name: '本任务的达标要求', exact: true }).waitFor();
    assert.equal(await reader.getByRole('heading', { name: '本方法的达标要求' }).count(), 0);
    await reader
      .getByRole('button', { name: /查看依据/ })
      .first()
      .click();
    const activity = reader.getByRole('button', { name: '回看活动', exact: true }).first();
    await activity.waitFor();
    await page.screenshot({ path: path.join(output, 'student-task-evidence.png') });
    await activity.click();
    await page.getByRole('button', { name: '回到当前学习', exact: true }).waitFor();
    await page.screenshot({ path: path.join(output, 'student-source-activity.png') });
    console.log('学生端已核对整体任务、作答依据和来源活动。');
  } finally {
    await browser.close();
  }
}

walk().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
