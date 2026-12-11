// 供浏览器用例按课程标题创建或进入空间，从成功导航后的地址取得空间编号。
const assert = require('node:assert/strict');

async function enterCourse(page, title) {
  await page.getByRole('button', { name: /^(选择|切换)学习空间$/ }).click();
  const picker = page.getByRole('dialog', { name: '切换学习空间' });
  const match = picker.getByRole('listitem').filter({ hasText: title });
  const current = picker.locator('[aria-current="true"]').filter({ hasText: title });
  await current.or(match).first().waitFor();
  if (await current.count()) {
    await page.keyboard.press('Escape');
  } else {
    await match
      .first()
      .getByRole('button', { name: /^(创建|进入)空间 / })
      .click();
  }
  await picker.waitFor({ state: 'hidden' });
  const scope = new URL(page.url()).searchParams.get('space');
  assert.ok(scope, '学习空间已打开并写入地址');
  return scope;
}

// 从学生对话结束当前活动，回读这条消息的收据后再开始下一段操作。
async function finishActivity(page, scope, headers) {
  const api = new URL('/api/m1', page.url()).href;
  const chat = page.getByRole('form', { name: '学习消息' });
  await chat.getByRole('textbox').fill('我没有其他问题了，请结束当前活动，返回上一层。');
  const sent = page.waitForResponse(
    (r) => r.url() === api + '/learning-spaces/' + scope + '/inputs' && r.status() === 202,
  );
  await chat.getByRole('button', { name: '发送', exact: true }).click();
  const request = (await sent).request().postDataJSON();
  const query = new URLSearchParams({
    action: 'interaction.handle_input',
    resource_kind: 'learning_space',
    resource_id: scope,
    request_id: request.request_id,
  });
  for (let attempt = 0; attempt < 200; attempt++) {
    const read = await page.request.get(api + '/requests/receipt?' + query, { headers });
    assert.ok(read.ok(), await read.text());
    const receipt = await read.json();
    if (receipt.receipt_state === 'completed') {
      assert.equal(receipt.result?.outcome, 'completed', JSON.stringify(receipt));
      return receipt.result.current;
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  throw new Error('结束活动的请求在等待时限内尚未完成。');
}

module.exports = { enterCourse, finishActivity };
