// 在历史教材模型的草稿副本上核对同知识多任务与关联、前置，核对原版本仍然可读。
const assert = require('node:assert/strict');
const { readFileSync, mkdirSync } = require('node:fs');
const { randomUUID } = require('node:crypto');
const path = require('node:path');
const { chromium } = require('playwright');

const origin = process.env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5184';
const evidence = path.resolve(
  __dirname,
  '../../../deploy/environments/local-wsl/evidence/knowledge-tasks',
);
const fixed = JSON.parse(readFileSync(path.join(evidence, 'review.json'), 'utf8'));

async function run(browser) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.setDefaultTimeout(12000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(origin + '/admin/');
  await page.getByLabel('账号', { exact: true }).fill(process.env.M1_ADMIN_LOGIN);
  await page.getByLabel('密码', { exact: true }).fill(process.env.M1_ADMIN_PASSWORD);
  await page.getByRole('button', { name: '登录', exact: true }).click();
  await page.getByRole('navigation', { name: '管理功能' }).waitFor();
  const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
  const headers = {
    'X-Expected-Session': session.session_id,
    'X-CSRF-Token': session.csrf_token,
    Origin: origin,
  };
  const base = origin + '/api/m1/textbooks/' + fixed.textbook + '/editions/';
  async function read(id) {
    return (await page.request.get(base + id, { headers })).json();
  }
  async function command(v, action) {
    const resp = await page.request.post(base + v.edition_id, {
      headers,
      data: { request_id: randomUUID(), revision: v.revision, action },
    });
    assert.equal(resp.status(), 200, await resp.text());
    return resp.json();
  }
  const published = await read(fixed.extraction);
  const domain = await (
    await page.request.get(
      origin + '/api/m1/domains/' + fixed.domain + '/objects/' + fixed.domain,
      { headers },
    )
  ).json();
  const draft = await command(published, 'copy');
  const openBook = async (v) => {
    await page.goto(
      origin +
        `/admin/?textbook=${fixed.textbook}&tree=${fixed.tree}&extraction=${v.edition_id}#textbooks`,
    );
    await page
      .getByRole('navigation', { name: '教材详情视图' })
      .getByRole('button', { name: '工作台' })
      .click();
    await page.getByRole('tab', { name: '知识', exact: true }).waitFor();
  };
  const button = (scope, name) => scope.getByRole('button', { name, exact: true });
  const dialog = page.locator('.el-drawer[role=dialog]');
  const model = published.teaching,
    baseTask = model.tasks.find((t) =>
      model.tasks.some((s) =>
        s.methods.some((m) => m.dependencies.some((d) => d.task_key === t.key)),
      ),
    );
  const knowledge = model.knowledge.find((k) => k.key === baseTask.knowledge_key);
  const composite = model.tasks.find((t) => t.task_type === 'composite');
  try {
    await openBook(draft);
    const list = page.locator('.teaching-model');
    assert.equal(await list.getByText(knowledge.meaning, { exact: true }).count(), 0);
    await button(list, knowledge.name).click();
    await dialog.getByText(knowledge.meaning, { exact: true }).waitFor();
    await button(dialog, baseTask.name).click();
    await button(dialog, '返回上一项').click();
    await page.keyboard.press('Escape');
    await button(list, knowledge.name).click();
    await button(dialog, '添加知识任务').click();
    await dialog.getByLabel('任务名称', { exact: true }).fill('独立判断分组是否正确');
    await dialog.getByLabel('任务描述', { exact: true }).fill('根据教材例子说明分组中的错误。');
    await dialog.getByLabel('要求 1', { exact: true }).fill('指出错误并说明依据。');
    await dialog.getByLabel('任务来源', { exact: true }).press('ArrowDown');
    await page.getByRole('option').nth(1).click();
    await page.keyboard.press('Escape');
    for (const name of ['理解', '迁移']) {
      await dialog
        .getByRole('radiogroup', { name: name + '评估方式' })
        .getByText('不单独评估', { exact: true })
        .click();
    }
    const save = async () => {
      const response = page.waitForResponse(
        (r) => r.url() === base + draft.edition_id && r.request().method() === 'POST',
      );
      await button(dialog, '保存草稿').click();
      assert.equal((await response).status(), 200);
      return (await read(draft.edition_id)).teaching;
    };
    const saved = await save();
    const added = saved.tasks.find((t) => t.name === '独立判断分组是否正确');
    assert.equal(added.knowledge_key, knowledge.key);
    assert.equal(saved.tasks.find((t) => t.key === baseTask.key).knowledge_key, knowledge.key);
    assert.deepEqual(saved.knowledge, model.knowledge);
    await openBook(await read(draft.edition_id));
    await button(list, knowledge.name).click();
    await button(dialog, baseTask.name).waitFor();
    await button(dialog, added.name).click();
    await button(dialog, '删除').click();
    await button(page.getByRole('dialog', { name: '确认删除' }), '删除').click();
    await dialog.waitFor({ state: 'hidden' });
    const remaining = (await read(draft.edition_id)).teaching;
    assert.ok(!remaining.tasks.some((t) => t.key === added.key));
    assert.ok(remaining.tasks.some((t) => t.key === baseTask.key));
    assert.deepEqual(remaining.knowledge, model.knowledge);
    await list.getByRole('tab', { name: '任务', exact: true }).click();
    await button(list, composite.name).click();
    await button(dialog, '编辑').click();
    for (const [name, target, reason] of [
      ['关联知识', knowledge.name, '辨认单位量'],
      ['前置任务', baseTask.name, '先辨认单位量'],
    ]) {
      await dialog.getByRole('combobox', { name, exact: true }).press('ArrowDown');
      await page.getByRole('option', { name: target, exact: true }).click();
      await page.keyboard.press('Escape');
      await dialog.getByLabel(name + '教学理由').fill(reason);
      await dialog.getByRole('combobox', { name: name + '教材依据' }).press('ArrowDown');
      await page.getByRole('option').first().click();
      await page.keyboard.press('Escape');
    }
    const updated = (await save()).tasks.find((t) => t.key === composite.key);
    assert.equal(
      updated.prerequisites.find((p) => p.task_key === baseTask.key).source_nodes.length,
      1,
    );
    assert.equal(
      updated.related_knowledge.find((k) => k.knowledge_key === knowledge.key).source_nodes.length,
      1,
    );
    assert.deepEqual(updated.methods, []);
    await openBook(await read(draft.edition_id));
    await list.getByRole('tab', { name: '任务', exact: true }).click();
    await button(list, composite.name).click();
    await dialog.getByText('先辨认单位量').scrollIntoViewIfNeeded();
    await button(dialog, baseTask.name).click();
    await button(dialog, '删除').click();
    await dialog.getByRole('alert').filter({ hasText: '请先调整' }).waitFor();
    await page.screenshot({
      path: path.join(evidence, 'task-prerequisites.png'),
      animations: 'disabled',
    });
    await page.keyboard.press('Escape');

    const menu = page.getByRole('navigation', { name: '管理功能' });
    await button(menu, '领域管理').click();
    await button(page, domain.object?.content?.name ?? domain.content.name).click();
    const courses = await (
      await page.request.get(origin + '/api/m1/course-catalog', { headers })
    ).json();
    const course = courses.find((c) => c.textbook_id === fixed.textbook);
    await button(page, course.name).click();
    await button(page.getByRole('navigation', { name: '教材详情视图' }), '领域模型').click();
    await page
      .locator('.edition-versions')
      .getByRole('button', {
        name: new RegExp(' · v' + fixed.version + '$'),
      })
      .click();
    await button(list, knowledge.name).click();
    assert.equal(await button(dialog, '编辑').count(), 0);
    await button(dialog, baseTask.name).click();
    await dialog.getByText(baseTask.description, { exact: true }).waitFor();
    assert.equal(await dialog.getByRole('textbox').count(), 0);
    await page.keyboard.press('Escape');
    await list.getByRole('tab', { name: '任务', exact: true }).click();
    await button(list, composite.name).waitFor();
    await page.screenshot({
      path: path.join(evidence, 'domain-tasks.png'),
      animations: 'disabled',
    });
    await openBook(published);
    await button(list, knowledge.name).waitFor();
    await page.waitForFunction(
      () => document.querySelector('.original-view img')?.naturalWidth > 100,
    );
    await page.screenshot({
      path: path.join(evidence, 'workbench-knowledge.png'),
      animations: 'disabled',
    });
    assert.deepEqual((await read(fixed.extraction)).teaching, model);
    assert.deepEqual(errors, []);
  } catch (e) {
    console.error('Screen at failure:', (await page.locator('body').innerText()).slice(-1400));
    throw e;
  } finally {
    await command(await read(draft.edition_id), 'discard');
    await page.close();
  }
}

(async () => {
  mkdirSync(evidence, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    await run(browser);
    console.log(
      'PASS shared knowledge, guarded deletion, independent relations, read-only published views',
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
