// 在已配置课程的合成学生空间，以真实聊天和服务端收据核对活动树。
const assert = require('node:assert/strict');
const { randomUUID } = require('node:crypto');
const { mkdir, writeFile } = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

async function main() {
  const origin = process.env.M1_TEST_DOMAIN_ORIGIN;
  const scope = process.env.M1_TEST_STUDY_SPACE;
  assert.ok(origin && scope);
  const root = origin + '/api/m1';
  const space = root + '/learning-spaces/' + scope;
  const output = process.env.M1_TEST_DOMAIN_BROWSER_EVIDENCE;
  await mkdir(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage();
    const session = page.request;
    const login = await session.post(root + '/auth/sign-in', {
      headers: { Origin: origin },
      data: {
        login_identifier: process.env.M1_TEST_DOMAIN_STUDENT_LOGIN,
        password: process.env.M1_TEST_DOMAIN_STUDENT_PASSWORD,
      },
    });
    assert.ok(login.ok(), '合成学生登录失败');
    const auth = await (await session.get(root + '/auth/session')).json();
    const headers = {
      Origin: origin,
      'X-Expected-Session': auth.session_id,
      'X-CSRF-Token': auth.csrf_token,
    };
    await page.goto(origin + '/student/?space=' + scope);
    const input = page.getByLabel('输入消息', { exact: true });
    await input.waitFor();
    const current = async () =>
      (await (await session.get(space + '/conversation?view=current', { headers })).json()).current;
    const mode = process.env.M1_TEST_ACTIVITY_SCENARIO ?? 'teaching';
    const trace = [];
    async function result(action, requestId) {
      const query = new URLSearchParams({
        action,
        resource_kind: 'learning_space',
        resource_id: scope,
        request_id: requestId,
      });
      for (let attempt = 0; attempt < 200; attempt++) {
        const response = await session.get(root + '/requests/receipt?' + query, { headers });
        const receipt = await response.json();
        if (receipt.result?.current) {
          const { current: state, outcome } = receipt.result;
          const messages = await (
            await session.get(
              space +
                '/conversation?view=messages&limit=12&after_seq=' +
                Math.max(0, state.latest_message_seq - 8),
              { headers },
            )
          ).json();
          const reply = messages.items
            .filter((m) => receipt.result.message_refs.includes(m.message_id))
            .flatMap((m) => m.parts.map((p) => p.text).filter(Boolean))
            .join(' ');
          const row = {
            outcome,
            path: state.path.map((a) => [a.type, a.run_state, a.name]),
            round: state.current_round?.state,
            reply,
          };
          trace.push(row);
          await writeFile(path.join(output, mode + '.json'), JSON.stringify(trace, null, 2));
          console.log(outcome, row.path.map((a) => a[0]).join('/'), reply.slice(-100));
          assert.equal(outcome, 'completed', reply);
          return { state, reply };
        }
        if (['failed', 'cancelled'].includes(receipt.receipt_state))
          throw Error(receipt.receipt_state);
        await page.waitForTimeout(1000);
      }
      throw Error('未收到终态收据');
    }
    async function say(words) {
      await input.fill(words);
      const received = page.waitForResponse(
        (r) => r.url() === space + '/inputs' && r.request().method() === 'POST',
      );
      await page.getByRole('button', { name: '发送', exact: true }).click();
      const accepted = await received;
      assert.equal(accepted.status(), 202, await accepted.text());
      return result('interaction.handle_input', accepted.request().postDataJSON().request_id);
    }

    if ((await current()).current_activity) {
      assert.equal(
        (await say('今天的整个活动都到这里结束，不用再问我。')).state.current_activity,
        null,
      );
    }
    if (mode === 'defaults') {
      assert.equal((await say('hello')).state.current_activity.type, 'free_chat');
      const options = await say('我能做什么事情？');
      assert.equal(options.state.current_activity.type, 'free_chat');
      assert.match(options.reply, /讲解|讲一|讲个|给你讲/);
      assert.match(options.reply, /测|检验/);
      const lesson = await say('请讲解下什么是分率？');
      assert.equal(lesson.state.current_activity.type, 'explanation');
      assert.match(lesson.reply, /几分之几|占|比值|相比|四分之一/);
      const question = await say('什么是线段图？');
      assert.match(question.reply, /线段|线条/);
      assert.match(question.reply, /数量|长短|关系|长度/);
      assert.doesNotMatch(question.reply, /继续当前内容|插入一个新问题/);
      assert.equal(question.state.current_activity.type, 'question_answer');
    } else if (mode === 'help') {
      await say('请准备一次正式检测。');
      const opened = await say('我同意这份题单，开始第一题。');
      const detection = opened.state.current_activity.activity_ref.activity_id;
      assert.equal(opened.state.current_round.state, 'open');
      const help = await say('这道题我不会，能给我一个提示，告诉我怎么找单位一吗？');
      assert.doesNotMatch(help.reply, /[“「"]?的[”」"]?字?后面.{0,12}(?:就是|是)单位/);
      assert.equal(help.state.path.length, 2);
      assert.equal(help.state.path[0].activity_ref.activity_id, detection);
      assert.ok(['explanation', 'question_answer'].includes(help.state.current_activity.type));
      const returned = await say('结束这个辅导，回到刚才的检测。');
      assert.equal(returned.state.current_activity.activity_ref.activity_id, detection);
      assert.equal(returned.state.current_round.state, 'closed');
      assert.equal(returned.state.current_round.can_continue, false);
      assert.match(returned.reply, /还有想问/);
      assert.equal((await say('没有其他问题了，我明白了。')).state.current_activity, null);
    } else if (mode === 'confirmation') {
      const lesson = await say(
        '用两句话给我讲解什么是分率，这次只讲这个概念，讲完问问我是否理解。',
      );
      assert.equal(lesson.state.current_activity.type, 'explanation');
      assert.match(lesson.reply, /[?？]/);
      assert.equal((await say('我明白这个概念了，也没有其他疑问。')).state.current_activity, null);
      await say('请准备一份检测题单。');
      assert.equal((await say('我今天不做了，请结束这次检测。')).state.current_activity, null);
    } else if (mode === 'detection') {
      assert.equal((await say('先打个招呼，你好呀。')).state.current_activity.type, 'free_chat');
      const plan = await say('请按当前学习目标准备一次正式检测。');
      assert.deepEqual(
        plan.state.path.map((item) => item.type),
        ['detection'],
      );
      assert.equal(plan.state.current_activity.type, 'detection');
      const started = await say('确认题单，开始第一题吧。');
      const original = started.state.current_round;
      assert.equal(original.state, 'open');
      assert.equal((await say('先暂停这次检测，我待会儿再回来。')).state.current_activity, null);
      const opened = await say('继续刚才暂停的检测，我要接着做同一道题。');
      const round = opened.state.current_round;
      assert.equal(round.round_ref.id, original.round_ref.id);
      assert.equal(round.task_use_ref.id, original.task_use_ref.id);
      assert.equal(round.round_ref.revision, original.round_ref.revision + 2);
      assert.equal(round.state, 'open');
      const request_id = randomUUID();
      const answer = await session.post(space + '/answers', {
        headers,
        data: {
          request_id,
          submission_id: randomUUID(),
          task_use_ref: round.task_use_ref,
          activity_ref: opened.state.current_activity.activity_ref,
          round_ref: round.round_ref,
          expected_round_revision: round.round_ref.revision,
          answer: { text: '我先找单位一，用线段图按分率表示数量关系。' },
        },
      });
      assert.equal(answer.status(), 200, await answer.text());
      const last = await result('interaction.submit_answer', request_id);
      assert.equal(last.state.current_round.state, 'closed');
      assert.equal(last.state.current_round.can_continue, false, '本场景须使用单题合成目标');
      assert.match(last.reply, /还有想问/);
      const options = await say('我能做什么事情？');
      assert.match(options.reply, /讲|答疑|检测/);
      assert.equal(options.state.current_round.round_ref.id, last.state.current_round.round_ref.id);
      const followup = await say('请讲解下什么是分率？');
      assert.deepEqual(
        followup.state.path.map((item) => item.type),
        ['detection', 'explanation'],
      );
      assert.match(followup.reply, /几分之几|占|比值|相比|四分之一/);
      assert.equal(
        (await say('结束这个讲解，回到刚才的检测。')).state.current_activity.type,
        'detection',
      );
      assert.equal(
        (await say('没有其他问题了，这次检测的反馈我明白了。')).state.current_activity,
        null,
      );
    } else {
      const free = await say('你好，今天心情不错，先聊一句。');
      assert.equal(free.state.current_activity.type, 'free_chat');
      const lesson = await say('请讲解分率是什么，用一个例子说明。');
      assert.deepEqual(
        lesson.state.path.map((x) => x.type),
        ['explanation'],
      );
      const parent = lesson.state.current_activity.activity_ref.activity_id;
      const child = await say('请在当前讲解下面插入一个独立答疑：为什么比较两个量时要先找单位一？');
      assert.deepEqual(
        child.state.path.map((x) => x.type),
        ['explanation', 'question_answer'],
      );
      assert.match(child.reply, /[?？]/);
      await page.reload();
      await input.waitFor();
      const again = await say('还没有懂，请在这个答疑里换一个例子。');
      assert.equal(
        again.state.current_activity.activity_ref.activity_id,
        child.state.current_activity.activity_ref.activity_id,
      );
      assert.doesNotMatch(again.reply, /这个问题解决了吗.*这个问题解决了吗/);
      const returned = await say('刚才这个问题解决了，我懂了，没有其他疑问。');
      assert.equal(returned.state.current_activity.activity_ref.activity_id, parent);
      assert.equal((await say('这部分先放一放，下次再讲。')).state.current_activity, null);
      const resumed = await say('我们接着刚才暂停的分率讲解继续学。');
      assert.equal(resumed.state.current_activity.activity_ref.activity_id, parent);
      const switched = await say('我想另开一个新主题，请单独讲解长方形的面积。');
      assert.equal(switched.state.path.length, 1);
      assert.notEqual(switched.state.current_activity.activity_ref.activity_id, parent);
      const roots = await (
        await session.get(space + '/conversation?view=activity_tree', { headers })
      ).json();
      assert.equal(
        roots.items.find((item) => item.activity_ref.activity_id === parent)?.run_state,
        'paused',
      );
      assert.equal((await say('结束当前的面积讲解吧。')).state.current_activity, null);
      assert.equal(
        (await say('我们接着刚才暂停的分率讲解。')).state.current_activity.activity_ref.activity_id,
        parent,
      );
      assert.equal((await say('结束这次讲解吧。')).state.current_activity, null);
      assert.equal((await say('谢谢，今天很开心。')).state.current_activity.type, 'free_chat');
    }
    await page.screenshot({ path: path.join(output, mode + '.png') });
  } finally {
    await browser.close();
  }
}
main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
