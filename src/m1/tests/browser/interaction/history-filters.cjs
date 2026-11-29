// 在已有嵌套活动的验收空间只读走查，筛选、展开及回看均不修改活动状态。
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

async function main() {
  const origin = process.env.M1_TEST_DOMAIN_ORIGIN;
  const scope = process.env.M1_TEST_STUDY_SPACE;
  const output = process.env.M1_TEST_DOMAIN_BROWSER_EVIDENCE;
  assert.ok(origin && scope && output);
  await fs.mkdir(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 860 } });
    page.setDefaultTimeout(12000);
    const login = await page.request.post(origin + '/api/m1/auth/sign-in', {
      headers: { Origin: origin },
      data: {
        login_identifier: process.env.M1_TEST_DOMAIN_STUDENT_LOGIN,
        password: process.env.M1_TEST_DOMAIN_STUDENT_PASSWORD,
      },
    });
    assert.ok(login.ok(), '学生登录失败');
    const session = await (await page.request.get(origin + '/api/m1/auth/session')).json();
    const base = origin + '/api/m1/learning-spaces/' + scope;
    const api = async (route) => {
      const response = await page.request.get(base + route, {
        headers: { 'X-Expected-Session': session.session_id },
      });
      assert.equal(response.status(), 200, route);
      return response.json();
    };
    const current = (await api('/conversation?view=current')).current;
    const currentIds = current.path.map((item) => item.activity_ref.activity_id);
    const search = await api('/activity-history?activity_type=question_answer');
    const matched = new Set(search.match_ids);
    const child = search.items.find(
      (item) =>
        matched.has(item.activity_ref.activity_id) &&
        item.parent_id &&
        !currentIds.includes(item.root_id) &&
        item.run_state === 'completed',
    );
    assert.ok(child, '需要一项已完成且不在当前活动树内的答疑');
    const id = child.activity_ref.activity_id;
    const ancestry = (await api('/conversation?view=activity_path&activity_ref=' + id)).items;
    assert.ok(ancestry.length >= 2);
    const parent = ancestry.at(-2);
    const rootId = child.root_id;
    const fromChild = await api(
      '/activity-history?activity_type=question_answer&since=' +
        encodeURIComponent(child.started_at),
    );
    assert.ok(fromChild.match_ids.includes(id));
    assert.ok(!fromChild.match_ids.includes(parent.activity_ref.activity_id));
    assert.ok(
      fromChild.items.some(
        (item) => item.activity_ref.activity_id === parent.activity_ref.activity_id,
      ),
    );
    if (current.path.some((item) => item.run_state === 'waiting_child')) {
      const progressing = await api('/activity-history?state=active');
      for (const item of current.path.filter((item) => item.run_state === 'waiting_child')) {
        assert.ok(progressing.match_ids.includes(item.activity_ref.activity_id));
      }
    }
    const first = await api('/activity-history?activity_type=question_answer&limit=1');
    assert.equal(first.match_ids.length, 1);
    assert.ok(first.items.length >= 1 && first.next_cursor);
    const second = await api(
      '/activity-history?activity_type=question_answer&limit=1&cursor=' +
        encodeURIComponent(first.next_cursor),
    );
    assert.notDeepEqual(first.match_ids, second.match_ids);
    const invalid = await page.request.get(
      base + '/activity-history?state=paused&cursor=' + encodeURIComponent(first.next_cursor),
      { headers: { 'X-Expected-Session': session.session_id } },
    );
    assert.equal(invalid.status(), 400);
    assert.equal((await api('/activity-history?since=2099-01-01T00:00:00Z')).items.length, 0);

    await page.goto(origin + '/student/?space=' + scope);
    const panel = page.getByRole('complementary', { name: '活动目录' });
    const dialogue = page.getByRole('region', { name: '学习对话' });
    const row = (aid) => panel.locator('li[data-activity="' + aid + '"] > .activity');
    const show = (aid) => row(aid).locator('.activity-open');
    await row(rootId).waitFor();
    const handle = page.getByRole('separator', { name: '调整活动历史宽度' });
    async function drag(width) {
      const bar = await handle.boundingBox();
      await page.mouse.move(bar.x + bar.width / 2, bar.y + bar.height / 2);
      await page.mouse.down();
      await page.mouse.move(width, bar.y + bar.height / 2, { steps: 15 });
      await page.mouse.up();
    }
    await drag(323);
    const chatBefore = await dialogue.locator('.dialogue-title').innerText();
    for (const item of ancestry.slice(0, -1)) {
      const arrow = row(item.activity_ref.activity_id).locator('.tree-toggle');
      if ((await arrow.getAttribute('aria-expanded')) !== 'true') await arrow.click();
    }
    await show(id).waitFor();
    assert.equal(await dialogue.locator('.dialogue-title').innerText(), chatBefore);
    const parentBounds = await row(parent.activity_ref.activity_id)
      .locator('.activity-name')
      .boundingBox();
    const childBounds = await row(id).locator('.activity-name').boundingBox();
    assert.ok(childBounds.x - parentBounds.x >= 15);
    const line = await row(id).evaluate(
      (el) => getComputedStyle(el.parentElement, '::after').borderTopWidth,
    );
    assert.equal(line, '1px');
    const stem = await row(parent.activity_ref.activity_id).evaluate(
      (el) => getComputedStyle(el, '::after').borderLeftWidth,
    );
    assert.equal(stem, '1px');
    await page.mouse.move(500, 82);
    await page.screenshot({ path: path.join(output, '01-tree.png') });

    await show(parent.activity_ref.activity_id).focus();
    await page.keyboard.press('ArrowLeft');
    await show(id).waitFor({ state: 'hidden' });
    const flags = await panel
      .locator('.tree-toggle')
      .evaluateAll((items) =>
        items.map((el) => [el.closest('li').dataset.activity, el.getAttribute('aria-expanded')]),
      );
    const directory = panel.locator('.directory');
    const offset = await directory.evaluate((el) => {
      el.scrollTop = 42;
      return el.scrollTop;
    });
    async function checkOpenMenu(screenshot) {
      const menu = page.getByRole('menu');
      await menu.waitFor();
      if (screenshot) {
        await page.locator('#study-directory').screenshot({ path: path.join(output, screenshot) });
      }
      const surface = await menu.evaluate((el) => {
        const { x, y, width } = el.getBoundingClientRect();
        const style = getComputedStyle(el);
        return {
          background: style.backgroundColor,
          border: style.borderTopWidth,
          inFront: el.contains(document.elementFromPoint(x + width / 2, y + 6)),
        };
      });
      assert.equal(surface.background, 'rgb(255, 255, 255)', '菜单展开时应有不透明的白色面板');
      assert.equal(surface.border, '1px', '菜单边界应可见');
      assert.ok(surface.inFront, '菜单应位于活动文字上方');
    }
    await panel.getByRole('button', { name: '状态筛选' }).click();
    await checkOpenMenu('04-status-open.png');
    await page.keyboard.press('Escape');
    const choose = async (name, value) => {
      await panel.getByRole('button', { name: name + '筛选', exact: true }).click();
      await checkOpenMenu();
      await page.getByRole('menuitemradio', { name: value, exact: true }).click();
      await page.waitForFunction(
        () => document.querySelector('.directory')?.getAttribute('aria-busy') === 'false',
      );
    };
    await choose('类型', '答疑');
    await choose('状态', '已完成');
    await choose('时间', '近 7 天');
    await show(id).waitFor();
    assert.ok(
      await row(parent.activity_ref.activity_id).evaluate((el) =>
        el.classList.contains('ancestor'),
      ),
    );
    assert.equal(await dialogue.locator('.dialogue-title').innerText(), chatBefore);
    await page.mouse.move(500, 82);
    await page.screenshot({ path: path.join(output, '02-filtered.png') });
    await show(id).click();
    await dialogue.getByText('正在回看 · ' + child.name, { exact: true }).waitFor();
    await page
      .locator('#study-message-' + child.first_message_ref)
      .first()
      .waitFor();
    assert.deepEqual(
      (await api('/conversation?view=current')).current.current_activity,
      current.current_activity,
    );

    await drag(202);
    const compact = panel.getByRole('button', { name: '筛选活动，已选 3 项' });
    await compact.waitFor();
    assert.equal(await panel.getByRole('button', { name: '状态筛选' }).count(), 0);
    const widths = await panel
      .locator('.directory')
      .evaluate((el) => [el.clientWidth, el.scrollWidth]);
    assert.ok(widths[1] <= widths[0] + 1, '窄栏不能横向溢出');
    await page.mouse.move(500, 82);
    await page.screenshot({ path: path.join(output, '03-narrow.png') });
    await compact.click();
    await checkOpenMenu('05-narrow-open.png');
    await page.getByRole('menuitemradio', { name: '已暂停', exact: true }).click();
    await panel.getByText('没有符合条件的活动。', { exact: false }).first().waitFor();
    await panel.getByRole('button', { name: '清除筛选', exact: true }).click();
    await row(rootId).waitFor();
    assert.deepEqual(
      await panel
        .locator('.tree-toggle')
        .evaluateAll((items) =>
          items.map((el) => [el.closest('li').dataset.activity, el.getAttribute('aria-expanded')]),
        ),
      flags,
    );
    await show(id).waitFor({ state: 'hidden' });
    assert.ok(await dialogue.getByText('正在回看 · ' + child.name, { exact: true }).isVisible());
    assert.equal(await directory.evaluate((el) => el.scrollTop), offset);
    await dialogue.getByRole('button', { name: '回到当前学习' }).click();
    await dialogue.locator('.history-notice').waitFor({ state: 'hidden' });
    assert.equal(await dialogue.locator('.dialogue-title').innerText(), chatBefore);
    console.log(
      JSON.stringify(
        {
          scope,
          child: child.name,
          parent: parent.name,
          indent: childBounds.x - parentBounds.x,
          narrow: widths,
          matched: matched.size,
        },
        null,
        2,
      ),
    );
  } finally {
    await browser.close();
  }
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
