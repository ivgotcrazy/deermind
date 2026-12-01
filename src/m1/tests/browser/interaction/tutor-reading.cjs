// 通过学生入口验证导师回复。1 和 explanation 分别用真实模型验证指定画图和自然提问。
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

async function review(page) {
  const env = process.env;
  const origin = env.M1_TEST_DOMAIN_ORIGIN;
  const scope = env.M1_TEST_STUDY_SPACE;
  const evidence = env.M1_TEST_DOMAIN_BROWSER_EVIDENCE;
  assert.ok(origin && scope && evidence);
  await fs.mkdir(evidence, { recursive: true });
  const root = origin + '/api/m1';
  const base = root + '/learning-spaces/' + scope;
  const signIn = await page.request.post(root + '/auth/sign-in', {
    headers: { Origin: origin },
    data: {
      login_identifier: env.M1_TEST_DOMAIN_STUDENT_LOGIN,
      password: env.M1_TEST_DOMAIN_STUDENT_PASSWORD,
    },
  });
  assert.ok(signIn.ok());
  const session = await (await page.request.get(root + '/auth/session')).json();
  const headers = { 'X-Expected-Session': session.session_id };
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  const url = origin + '/student/?space=' + scope;
  const archiveFile = path.join(evidence, 'archive.json');
  async function revisit(archive) {
    await page.goto(url);
    const panel = page.getByRole('complementary', { name: '活动目录' });
    await panel.locator('.activity-open').first().waitFor();
    for (const { id, selector, name, activity } of archive) {
      const response = await page.request.get(
        base + '/conversation?view=activity_path&activity_ref=' + activity,
        { headers },
      );
      assert.ok(response.ok());
      const ancestors = (await response.json()).items;
      let more = panel.getByRole('button', { name: '更多活动', exact: true });
      for (const item of ancestors) {
        const aid = item.activity_ref.activity_id;
        const row = panel.locator('li[data-activity="' + aid + '"]');
        for (let i = 0; i < 20 && !(await row.count()); i++) {
          if (await more.isVisible()) await more.click();
          await row.waitFor({ timeout: 850 }).catch(() => {});
        }
        const button = row.locator(':scope > .activity .activity-open');
        if (aid === activity) await button.click();
        else {
          const toggle = row.locator(':scope > .activity .tree-toggle');
          if ((await toggle.getAttribute('aria-expanded')) !== 'true') await toggle.click();
          more = row.getByRole('button', { name: '更多子活动', exact: true }).last();
        }
      }
      await page.locator('.history-notice').waitFor();
      const figure = page.locator(id).locator(selector).first();
      await figure.waitFor();
      await figure.screenshot({ path: path.join(evidence, name + '-history.png') });
      await page.getByRole('button', { name: '回到当前学习' }).click();
      console.log(name, '按活动找到同一条消息及图示');
    }
  }

  if (env.M1_TEST_TUTOR_LIVE === 'replay') {
    await revisit(JSON.parse(await fs.readFile(archiveFile, 'utf8')));
  } else if (['1', 'explanation'].includes(env.M1_TEST_TUTOR_LIVE)) {
    await page.goto(url);
    const input = page.getByLabel('输入消息', { exact: true });
    async function send(prompt) {
      await input.fill(prompt);
      const accepted = page.waitForResponse(
        (r) => r.url() === base + '/inputs' && r.request().method() === 'POST',
      );
      await page.getByRole('button', { name: '发送', exact: true }).click();
      const response = await accepted;
      assert.equal(response.status(), 202, await response.text());
      const query = new URLSearchParams({
        action: 'interaction.handle_input',
        resource_kind: 'learning_space',
        resource_id: scope,
        request_id: response.request().postDataJSON().request_id,
      });
      let result;
      for (let i = 0; i < 170; i++) {
        const receipt = await (
          await page.request.get(root + '/requests/receipt?' + query, { headers })
        ).json();
        if (receipt.result?.current) {
          result = receipt.result;
          break;
        }
        assert.ok(!['failed', 'cancelled'].includes(receipt.receipt_state), receipt.receipt_state);
        await page.waitForTimeout(1000);
      }
      assert.equal(result?.outcome, 'completed', JSON.stringify(result));
      return result;
    }
    const natural = env.M1_TEST_TUTOR_LIVE === 'explanation';
    const examples = natural
      ? [
          ['什么是分率？', '.fraction', 'concept'],
          [
            '气象小组有12人，摄影小组有4人。摄影小组人数是气象小组的几分之几？请讲讲这道题怎么做。',
            '.fraction',
            'problem',
          ],
          ['为什么这里要除以12？', '.reading-prose', 'follow-up'],
        ]
      : [
          [
            '请画一幅四等分的线段图，讲解把20朵花的四分之三取出来是多少，用分数公式写出过程。',
            '.fraction',
            'fraction',
          ],
          [
            '请把白花20朵、红花15朵、黄花10朵用柱状图比较，并在图旁用一句话说出哪种最多。',
            '[data-chart="bar"] svg',
            'bars',
          ],
        ];
    const archive = [];
    for (const [prompt, selector, name] of examples) {
      if (name === 'problem') await send('我已经理解分率了，请结束这次讲解。');
      const result = await send(prompt);
      const events = await (
        await page.request.get(
          base +
            '/conversation?view=messages&limit=20&after_seq=' +
            Math.max(0, result.current.latest_message_seq - 19),
          { headers },
        )
      ).json();
      const message = events.items.find(
        (m) => m.role === 'assistant' && result.message_refs.includes(m.message_id),
      );
      assert.ok(message);
      const id = '#study-message-' + message.message_id;
      const saved = message.parts.find((p) => p.type === 'text').text;
      console.log(name, message.message_id, message.activity_ref?.activity_id, saved);
      if (natural) await fs.writeFile(path.join(evidence, name + '.md'), saved);
      const figure = page.locator(id).locator(selector).first();
      await figure.waitFor();
      if (name === 'concept' || name === 'problem') {
        assert.ok((await page.locator(id).getByRole('heading').count()) >= 2, '讲解步骤应有小标题');
        if (name === 'problem') {
          // 1/3 与 4/12 都能正确表示题中的人数关系。
          const taken = await figure.locator('.taken').count();
          assert.ok(taken > 0);
          assert.equal(await figure.locator('.segments span').count(), 3 * taken);
          assert.match(saved, /12/);
          assert.match(saved, /4/);
        }
      }
      if (name === 'follow-up') {
        assert.match(saved, /12|十二/);
        assert.match(saved, /气象/);
        assert.equal(await page.locator(id).getByRole('heading').count(), 0);
      }
      if (name === 'fraction') {
        assert.equal(await figure.locator('.segments span').count(), 4);
        assert.equal(await figure.locator('.taken').count(), 3);
        assert.ok((await page.locator(id).locator('math').count()) > 0);
      }
      await figure.scrollIntoViewIfNeeded();
      await page.locator(id).screenshot({ path: path.join(evidence, name + '.png') });
      await page.reload();
      await page.locator(id).locator(selector).first().waitFor();
      archive.push({ id, selector, name, activity: message.activity_ref.activity_id });
    }
    await send('这次学习全部结束，请结束整个活动。');
    await fs.writeFile(archiveFile, JSON.stringify(archive));
    await revisit(archive);
  } else {
    const sample = [
      '### 比较方法',
      '',
      '**先找整体**',
      '',
      '1. 找到整体',
      '2. 写出分率 $\\frac{3}{4}$',
      '',
      '| 方法 | 共同点 | 不同点 | 适合情况 | 注意事项 |',
      '| --- | --- | --- | --- | --- |',
      '| 画图 | 先找整体 | 看等份 | 数量直观 | 各份相等 |',
      '',
      '```fraction',
      '20朵花取其中三份',
      '3/4',
      '```',
      '',
      '```bars',
      '两种花的数量（朵）',
      '白花 | 20',
      '红花 | 15',
      '```',
      '',
      '```fraction',
      '无法等分的资料',
      '3/0',
      '```',
      '',
      '原文示例 <b>不加粗</b>',
    ].join('\n');
    // 只替换最新助手消息，保留真实空间、入口和历史接口的其余合同。
    await page.route('**/conversation?**', async (route) => {
      const response = await route.fetch();
      const body = await response.json();
      if (new URL(route.request().url()).searchParams.get('view') === 'messages') {
        const assistant = body.items?.findLast(
          (m) => m.role === 'assistant' && m.parts.some((p) => p.type === 'text'),
        );
        if (assistant) assistant.parts.find((p) => p.type === 'text').text = sample;
      }
      await route.fulfill({ response, json: body });
    });
    await page.goto(url);
    const reply = page.locator('.tutor-reading').filter({ hasText: '无法等分的资料' }).last();
    await reply.waitFor();
    assert.equal(await reply.getByRole('heading', { level: 3 }).textContent(), '比较方法');
    assert.equal(await reply.locator('strong').textContent(), '先找整体');
    assert.equal(await reply.locator('ol li').count(), 2);
    assert.ok(await reply.locator('math mfrac').count());
    assert.equal(await reply.locator('.reading-table th').count(), 5);
    assert.equal(await reply.locator('.fraction .taken').count(), 3);
    assert.equal(await reply.locator('.segments span').count(), 4);
    assert.ok(await reply.locator('[data-chart="bar"] svg').count());
    assert.ok((await reply.locator('.unplotted').textContent()).includes('3/0'));
    assert.ok((await reply.innerText()).includes('<b>不加粗</b>'));
    await page.setViewportSize({ width: 360, height: 800 });
    await reply.scrollIntoViewIfNeeded();
    assert.ok(
      await reply.locator('.reading-table').evaluate((el) => {
        el.scrollLeft = el.scrollWidth;
        return el.scrollLeft > 0;
      }),
      '宽对照表可在消息内横滑',
    );
    const completeChart = await reply.locator('.plot-scroll').evaluate((el) => {
      const bounds = el.getBoundingClientRect();
      return (
        el.scrollWidth <= el.clientWidth + 1 &&
        [...el.querySelectorAll('.axis-label')].every((label) => {
          const rect = label.getBoundingClientRect();
          return rect.left >= bounds.left - 1 && rect.right <= bounds.right + 1;
        })
      );
    });
    assert.ok(completeChart, '两个类别在窄屏应同时可见');
    const sizes = await reply.evaluate((el) => ({
      reply: el.clientWidth,
      content: el.scrollWidth,
      viewport: innerWidth,
      document: document.documentElement.scrollWidth,
    }));
    assert.ok(
      sizes.document <= sizes.viewport + 1 && sizes.content <= sizes.reply + 1,
      JSON.stringify(sizes),
    );
    await reply.screenshot({ path: path.join(evidence, 'narrow.png') });
    console.log('列表、公式、表格、两类图、错误数据和窄屏', sizes);
  }
  assert.deepEqual(errors, []);
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    await review(await browser.newPage({ viewport: { width: 1440, height: 900 } }));
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
