// 入口是已经登录、使用第一单元且有学习记录的学生首页。复用调用方的会话，不创建检测或提交作答。
const assert = require('node:assert/strict');
module.exports = async function checkPrototype(page, screenshot) {
  const button = (name) => page.getByRole('button', { name, exact: true }).first();
  const inspect = async (width, name) => {
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth - innerWidth),
      0,
      name,
    );
    await screenshot(name, width);
  };
  for (const [width, height] of [
    [1366, 768],
    [1024, 768],
    [768, 1024],
  ]) {
    await page.setViewportSize({ width, height });
    const click = async (target) => {
      const item = typeof target === 'string' ? button(target) : target;
      if (width === 1366) await item.click();
      else await item.tap();
    };
    await button('看教材').waitFor();
    await inspect(width, 'DeerMind');
    await click('学习档案');
    await click('学习记录');
    const records = page.getByRole('region', { name: '学习记录' });
    await records.locator('.record').first().waitFor();
    const calendar = page.getByRole('region', { name: '学习日历' });
    await calendar.getByRole('button', { name: '上个月' }).waitFor();
    await inspect(width, 'History');
    const list = await records.boundingBox();
    const dates = await calendar.boundingBox();
    assert.ok(height > width ? list.y >= dates.y + dates.height : list.x >= dates.x + dates.width);
    await click('首页');
    await click('看教材');
    const img = page.locator('.paper img');
    await img.waitFor();
    await click('还原双面板');
    await button('引用本页').waitFor();
    await click('适应整页');
    await inspect(width, 'Reader');
    const pane = await page.locator('.reader-pane').boundingBox();
    const body = await page.locator('.dialogue-pane').boundingBox();
    assert.ok(height > width ? body.y >= pane.y + pane.height : body.x >= pane.x + pane.width);
    const paper = await img.boundingBox();
    const viewport = await page.locator('.paper-pane').boundingBox();
    assert.ok(paper.height > viewport.height * 0.8 && paper.width > (height > width ? 96 : 150));
    await click('引用本页');
    await click('移除引用');
    const rect = await img.boundingBox();
    await click('框选提问');
    const x = rect.x + 2,
      y = rect.y + 2,
      right = x + rect.width - 4,
      bottom = y + rect.height - 4;
    if (width === 1366) {
      await page.mouse.move(x, y);
      await page.mouse.down();
      await page.mouse.move(right, bottom, { steps: 6 });
      await page.mouse.up();
    } else {
      const session = await page.context().newCDPSession(page);
      try {
        await session.send('Input.dispatchTouchEvent', {
          type: 'touchStart',
          touchPoints: [{ x, y }],
        });
        await session.send('Input.dispatchTouchEvent', {
          type: 'touchMove',
          touchPoints: [{ x: right, y: bottom }],
        });
        await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
      } finally {
        await session.detach();
      }
    }
    await button('移除引用').waitFor();
    await inspect(width, 'Citation');
    await click('移除引用');
    await click('首页');
  }
};
