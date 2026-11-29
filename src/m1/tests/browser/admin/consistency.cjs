// Compare the deployed top-level pages with the same account, viewport and browser.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

async function run() {
  const output =
    process.env.M1_ADMIN_SCREENSHOTS ??
    path.resolve(__dirname, '../../../.artifacts/admin-unified');
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', (err) => errors.push(err.message));
    await page.goto((process.env.M1_TEST_DOMAIN_ORIGIN ?? 'http://127.0.0.1:5184') + '/admin/');
    await page.getByLabel('账号', { exact: true }).fill(process.env.M1_ADMIN_LOGIN);
    await page.getByLabel('密码', { exact: true }).fill(process.env.M1_ADMIN_PASSWORD);
    await page.getByRole('button', { name: '登录', exact: true }).click();
    const menu = page.getByRole('navigation', { name: '管理功能' });
    for (const width of [1440, 1024]) {
      await page.setViewportSize({ width, height: 900 });
      let baseline;
      for (const [id, name] of Object.entries({
        domain: '领域管理',
        evaluation: '评估管理',
        interaction: '交互活动',
        targets: '学习目标',
        spaces: '学习空间',
      })) {
        await menu.getByRole('button', { name, exact: true }).click();
        const title = page
          .getByRole('navigation', { name: '面包屑' })
          .getByText(name, { exact: true });
        await title.waitFor();
        assert.equal(await page.locator('main h1').count(), 0);
        await page.locator('main [aria-busy="true"]').first().waitFor({ state: 'hidden' });
        const metrics = await title.evaluate((h) => {
          const { x, y } = h.getBoundingClientRect();
          const { fontSize, fontWeight, lineHeight } = getComputedStyle(h);
          return { x, y, fontSize, fontWeight, lineHeight };
        });
        if (!baseline) baseline = metrics;
        assert.deepEqual(metrics, baseline, name + '的面包屑应与其他一级页对齐');
        assert.ok(
          await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
          name,
        );
        if (id === 'domain') {
          await page.getByRole('button', { name: '新建领域', exact: true }).click();
          const modal = page.getByRole('dialog', { name: '新建领域', exact: true });
          await modal.getByLabel('领域名称').fill('界面走查');
          await modal.getByRole('button', { name: '取消', exact: true }).click();
          await modal.waitFor({ state: 'hidden' });
        }
        if (id === 'targets') {
          const input = page.getByRole('textbox', { name: '搜索学习目标' });
          await input.fill('没有这个目标-界面走查');
          await page.getByText('没有匹配的学习目标', { exact: true }).waitFor();
          await input.fill('');
        }
        await page.screenshot({
          path: path.join(output, id + '-' + width + '.png'),
          animations: 'disabled',
        });
      }
    }
    assert.deepEqual(errors, []);
    console.log('Five admin pages passed at 1440 and 1024 pixels.');
  } finally {
    await browser.close();
  }
}
run().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
