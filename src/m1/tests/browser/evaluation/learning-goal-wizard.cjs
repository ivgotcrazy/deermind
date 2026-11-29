// Exercise the deployed admin wizard with an actual published course and assessment.
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { mkdirSync } = require('node:fs');
const path = require('node:path');
const env = process.env;
const output = env.M1_GOAL_SCREENSHOTS ?? path.resolve(__dirname, '../../../.artifacts/course-ui');
async function run() {
  mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({
    executablePath: env.M1_TEST_BROWSER_EXECUTABLE,
    headless: true,
  });
  const page = await browser.newPage({ viewport: { width: 1440, height: 920 } });
  try {
    const errors = [];
    let lastDraft;
    page.on('request', (req) => {
      if (req.method() === 'POST' && req.url().endsWith('/api/m1/learning-targets')) {
        lastDraft = req.postDataJSON();
      }
    });
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto((env.M1_TEST_DOMAIN_ORIGIN ?? 'http://127.0.0.1:5184') + '/admin/#targets');
    await page.getByLabel('账号', { exact: true }).fill(env.M1_ADMIN_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(env.M1_ADMIN_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    await page
      .getByRole('navigation', { name: '面包屑' })
      .getByText('学习目标', { exact: true })
      .waitFor();
    await page.getByRole('button', { name: '新建学习目标' }).click();
    const next = page.getByRole('button', { name: '下一步', exact: true });
    assert.equal(await next.isDisabled(), true);
    const combo = (name) =>
      page.locator('label.field').filter({ hasText: name }).locator('.el-select__wrapper');
    async function pick(name, text) {
      const control = combo(name);
      await control.click();
      const list = await control.getByRole('combobox').getAttribute('aria-controls');
      const options = page.locator('#' + list).getByRole('option');
      await (text ? options.filter({ hasText: text }) : options.first()).click();
    }
    const title = env.M1_GOAL_TITLE ?? '学习目标验收 ' + Date.now();
    await page.getByLabel('目标名称', { exact: true }).fill(title);
    await page.getByText('草稿已自动保存', { exact: true }).waitFor();
    await page.reload();
    await page
      .getByRole('row')
      .filter({ has: page.getByRole('button', { name: title, exact: true }) })
      .getByText('草稿', { exact: true })
      .waitFor();
    await page.getByRole('button', { name: title, exact: true }).click();
    assert.equal(await next.isDisabled(), true);
    await pick('所属领域', '小学数学');
    await pick('所属课程', env.M1_GOAL_COURSE ?? '北师大版');
    await next.click();
    await page.locator('.target-prompts').waitFor();
    const choices = page.locator('.target-prompts .el-select__wrapper');
    assert.equal(await choices.count(), 4);
    assert.equal(lastDraft.activity_guides.length, 4);
    for (const guide of lastDraft.activity_guides) {
      await page
        .locator('.target-prompts')
        .getByText(guide.name + ' · v' + guide.version, { exact: true })
        .waitFor();
    }
    await page.getByRole('button', { name: '上一步' }).click();
    assert.equal(await page.getByLabel('目标名称', { exact: true }).inputValue(), title);
    await next.click();
    await next.click();
    await pick('领域模型');
    await pick('评估标准');
    const task = page.locator('.task-option .el-checkbox').first();
    await task.click();
    await page.locator('.rules h3').waitFor();
    await task.click();
    await page.getByText('勾选一个任务后，在这里选择方法和评价方面。').waitFor();
    await task.click();
    const rules = page.locator('.rules');
    await rules.getByRole('heading', { level: 3 }).waitFor();
    const method = rules.locator('.method-card').first();
    await method.locator('label.el-checkbox').first().click();
    assert.ok(await method.getByRole('checkbox').first().isChecked());
    await method.locator('.aspects label.el-checkbox').first().click();
    assert.ok(await method.locator('.aspects').getByRole('checkbox').first().isChecked());
    await page.screenshot({ path: path.join(output, 'goal-requirements.png') });
    await next.click();
    await page.getByRole('heading', { name: '检查与发布' }).waitFor();
    assert.equal(await page.locator('.chip').count(), 4);
    await page.getByText('可发布', { exact: true }).waitFor();
    await page.screenshot({ path: path.join(output, 'goal-review.png') });
    await page.getByRole('button', { name: '发布学习目标', exact: true }).click();
    await page.getByRole('dialog').getByRole('button', { name: '确认发布', exact: true }).click();
    await page.getByRole('dialog').waitFor({ state: 'hidden' });
    await page.reload();
    const row = page
      .getByRole('row')
      .filter({ has: page.getByRole('button', { name: title, exact: true }) });
    await row.getByText('已发布', { exact: true }).waitFor();
    await row.getByRole('button', { name: title, exact: true }).click();
    await page.getByRole('heading', { name: '检查与发布' }).waitFor();
    assert.equal(await page.getByRole('button', { name: '发布学习目标', exact: true }).count(), 0);
    await page.getByRole('button', { name: /1.*选择课程/ }).click();
    assert.equal(await page.getByLabel('目标名称', { exact: true }).getAttribute('readonly'), '');
    await page
      .getByRole('navigation', { name: '面包屑' })
      .getByRole('button', { name: '学习目标' })
      .click();
    const origin = new URL(page.url()).origin;
    const api = origin + '/api/m1';
    const session = await (await page.request.get(api + '/auth/session')).json();
    const headers = {
      'X-Expected-Session': session.session_id,
      'X-CSRF-Token': session.csrf_token,
      Origin: origin,
    };
    assert.ok(lastDraft.target_id);
    const detail = await page.request.get(api + '/learning-targets/' + lastDraft.target_id, {
      headers,
    });
    assert.equal(detail.status(), 200, await detail.text());
    const goal = (await detail.json()).target;
    const attempt = await page.request.post(api + '/learning-targets', {
      headers,
      data: {
        ...lastDraft,
        request_id: crypto.randomUUID(),
        title: title + '（禁止编辑）',
        expected_revision: goal.target_ref.revision,
      },
    });
    assert.equal(attempt.status(), 409);
    assert.equal((await attempt.json()).error.code, 'target_published');
    if (env.M1_GOAL_VERIFY_SPACE === '1') {
      const student = await browser.newContext();
      try {
        const auth = await student.request.post(api + '/auth/sign-in', {
          headers: { Origin: origin },
          data: { login_identifier: env.M1_STUDENT_LOGIN, password: env.M1_STUDENT_PASSWORD },
        });
        assert.equal(auth.status(), 200);
        const identity = await (await student.request.get(api + '/auth/session')).json();
        const opts = await (
          await student.request.get(api + '/course-options?limit=100', {
            headers: { 'X-Expected-Session': identity.session_id },
          })
        ).json();
        const course = opts.items.find((c) => c.target_ref.target_id === goal.target_ref.target_id);
        assert.ok(course);
        const opened = await student.request.post(api + '/learning-spaces/open', {
          headers: {
            Origin: origin,
            'X-Expected-Session': identity.session_id,
            'X-CSRF-Token': identity.csrf_token,
          },
          data: {
            action: 'create',
            request_id: crypto.randomUUID(),
            textbook_id: course.textbook_id,
            target_id: goal.target_ref.target_id,
            expected_application_ref: course.application_ref,
          },
        });
        assert.equal(opened.status(), 200);
      } finally {
        await student.close();
      }
    }
    await row.getByRole('button', { name: '删除', exact: true }).click();
    await page.getByRole('dialog').getByRole('button', { name: '删除', exact: true }).click();
    if (env.M1_GOAL_VERIFY_SPACE === '1') {
      await page.getByRole('alert').filter({ hasText: '已有学习空间使用此目标' }).waitFor();
      assert.ok(await row.isVisible());
    } else {
      await row.waitFor({ state: 'hidden' });
    }
    await page.setViewportSize({ width: 1024, height: 768 });
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      true,
    );
    assert.deepEqual(errors, []);
  } catch (error) {
    await page.screenshot({ path: path.join(output, 'goal-test-failure.png') });
    throw error;
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
