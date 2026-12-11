// 从学生端准备题单，区分可确认的方案和当前选定方法没有适用题目的情况。
const assert = require('node:assert/strict');
const { mkdir, writeFile } = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');
const { enterCourse } = require('./select-course.cjs');

const origin = process.env.M1_TEST_DOMAIN_ORIGIN;
const directory = process.env.M1_TEST_DOMAIN_BROWSER_EVIDENCE;
const course = process.env.M1_TEST_LEARNING_SPACE ?? 'E04 合成教材';
const partial = process.env.M1_TEST_PARTIAL_PLAN === '1';

async function run() {
  await mkdir(directory, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1360, height: 960 } });
    await page.goto(origin + '/student/');
    await page.getByLabel('账号').fill(process.env.M1_TEST_DOMAIN_STUDENT_LOGIN);
    await page.getByLabel('密码').fill(process.env.M1_TEST_DOMAIN_STUDENT_PASSWORD);
    await page.getByRole('button', { name: '登录' }).click();
    await page.getByRole('button', { name: /^(选择|切换)学习空间$/ }).waitFor();
    const scope = await enterCourse(page, new RegExp(course));
    const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
    const headers = {
      Origin: origin,
      'X-Expected-Session': session.session_id,
      'X-CSRF-Token': session.csrf_token,
    };
    const api = origin + '/api/m1/learning-spaces/' + scope;
    const chatPanel = page.getByRole('region', { name: '学习对话' });

    async function verify(action, accepted) {
      assert.equal(accepted.status(), 202, await accepted.text());
      const initial = await accepted.json();
      const request = accepted.request().postDataJSON().request_id;
      const args = new URLSearchParams({
        action,
        request_id: request,
        resource_kind: 'learning_space',
        resource_id: scope,
      });
      let status;
      for (let attempt = 0; attempt < 205; attempt++) {
        const response = await page.request.get(origin + '/api/m1/requests/receipt?' + args, {
          headers,
        });
        assert.ok(response.ok(), await response.text());
        status = await response.json();
        if (status.receipt_state === 'completed') break;
        await new Promise((resolve) => setTimeout(resolve, 1000));
      }
      assert.equal(status?.execution_ref, initial.execution_ref);
      assert.equal(status?.result?.outcome, 'completed', JSON.stringify(status));
      const message = page.locator('#study-message-' + status.result.message_refs[0]);
      const card = message.getByRole('region', { name: '检测题单' });
      await card.waitFor({ timeout: 30_000 });
      assert.equal(await message.getByLabel('你的作答').count(), 0);
      if (partial) {
        assert.match(await card.innerText(), /1\s*题/);
        assert.ok(await card.getByRole('listitem').count(), '题单应说明未供题的原因');
        const confirm = card.getByRole('button', { name: '确认并开始', exact: true });
        await confirm.and(page.locator(':enabled')).waitFor();
      }
      return { receipt: status, summary: await message.innerText() };
    }

    assert.equal(await chatPanel.getByRole('button', { name: '准备检测', exact: true }).count(), 0);
    await page
      .getByLabel('输入消息')
      .fill('按当前学习目标开始检测，请先准备正式检测题单给我确认。');
    const request = page.waitForResponse(
      (item) => item.url() === api + '/inputs' && item.request().method() === 'POST',
    );
    await page.getByRole('button', { name: '发送', exact: true }).click();
    const chat = await verify('interaction.handle_input', await request);
    if (partial) {
      await page.screenshot({
        path: path.join(directory, 'partial-detection-plan.png'),
        fullPage: true,
      });
      await writeFile(
        path.join(directory, 'partial-detection-plan.json'),
        JSON.stringify({ scope, chat }, null, 2),
      );
      return;
    }
    await page.screenshot({ path: path.join(directory, 'detection-plans.png'), fullPage: true });
    await writeFile(
      path.join(directory, 'detection-plans.json'),
      JSON.stringify({ scope, chat }, null, 2),
    );
    console.log('聊天发起正式检测，题单经确认后开始，原请求可追溯。');
  } finally {
    await browser.close();
  }
}

run().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
