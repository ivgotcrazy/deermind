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
    await page.goto(origin + '/student/?space=' + fixed.space);
    await page.getByLabel('账号', { exact: true }).fill(env.M1_STUDENT_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(env.M1_STUDENT_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    await page.getByRole('button', { name: '切换学习空间', exact: true }).waitFor();
    const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
    const bookResponse = await page.request.get(
      origin + '/api/m1/learning-spaces/' + fixed.space + '/book',
      {
        headers: { 'X-Expected-Session': session.session_id },
      },
    );
    assert.ok(bookResponse.ok(), '应能读取该空间固定的教材和任务版本');
    const book = await bookResponse.json();
    const row = book.extraction.entries.find(
      (entry) =>
        entry.task_ref.object_id === fixed.task.object_id &&
        entry.task_ref.version === fixed.task.version,
    );
    assert.ok(row, '指定任务属于该空间教材版本');
    const task = book.extraction.teaching.tasks.find(
      (entry) => entry.key === (row.task_key || book.model_keys[row.task_ref.object_id]),
    );
    const expand = page.getByRole('button', { name: '展开教材', exact: true });
    if (await expand.isVisible()) await expand.click();
    const reader = page.locator('.book-reader');
    await reader.getByRole('button', { name: '任务列表', exact: true }).click();
    await reader.locator('.task-row').filter({ hasText: row.name }).click();
    await reader.getByRole('heading', { name: '本任务的达标要求', exact: true }).waitFor();
    assert.equal(await reader.getByRole('heading', { name: '本方法的达标要求' }).count(), 0);
    assert.ok(task.requirements.length > 0);
    assert.deepEqual(
      await reader.getByRole('list', { name: '完成要求' }).getByRole('listitem').allTextContents(),
      task.requirements.map((r) => r.text),
    );
    for (const description of Object.values(row.assessment_requirements || {})) {
      if (description) await reader.getByText(description, { exact: true }).waitFor();
    }
    await reader
      .getByRole('button', { name: /查看依据/ })
      .first()
      .click();
    const activity = reader.getByRole('button', { name: '回看活动', exact: true }).first();
    await activity.waitFor();
    assert.doesNotMatch(await reader.locator('.evidence').innerText(), /题目版本 v/);
    await page.screenshot({ path: path.join(output, 'student-task-evidence.png') });
    const history = page.waitForResponse((response) => {
      const url = new URL(response.url());
      return (
        url.pathname.endsWith('/conversation') &&
        url.searchParams.get('view') === 'messages' &&
        url.searchParams.has('activity_ref') &&
        response.ok()
      );
    });
    await activity.click();
    await page.getByRole('button', { name: '回到当前学习', exact: true }).waitFor();
    const messages = (await (await history).json()).items;
    let shown = 0;
    for (const message of messages) {
      const article = page.locator('#study-message-' + message.message_id);
      for (const part of message.parts.filter((entry) => entry.type === 'question')) {
        const card = article.getByRole('region', { name: part.title, exact: true });
        await card.waitFor();
        const submissions = card.getByRole('region', { name: '我的作答' });
        if (part.submitted_answers?.length) {
          assert.deepEqual(
            await submissions.locator('p').allTextContents(),
            part.submitted_answers.map((entry) => entry.text),
          );
          shown += part.submitted_answers.length;
        } else {
          assert.equal(await submissions.count(), 0);
        }
      }
    }
    assert.ok(shown > 0, '已实际作答的来源活动应可回看学生提交的内容');
    await page.screenshot({ path: path.join(output, 'student-source-activity.png') });
    console.log(`学生端已核对整体任务、作答依据和来源活动中的 ${shown} 份学生原答。`);
  } finally {
    await browser.close();
  }
}

walk().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
