// 在已发布教材的临时副本中验证选区编辑、保存和刷新，结束时清理本次副本。
const { chromium } = require('playwright'),
  { randomUUID } = require('node:crypto'),
  assert = require('node:assert/strict');
const origin = process.env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5184';
const book = process.env.M1_REVIEW_BOOK,
  base = process.env.M1_CLIP_PUBLISHED_EDITION;
assert(book && base, '需要指定教材和已发布的来源版本。');
(async () => {
  const b = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const p = await b.newPage({ viewport: { width: 1450, height: 960 } });
    await p.goto(origin + '/admin/');
    await p.getByLabel('账号', { exact: true }).fill(process.env.M1_ADMIN_LOGIN);
    await p.getByLabel('密码', { exact: true }).fill(process.env.M1_ADMIN_PASSWORD);
    await p.getByRole('button', { name: '登录', exact: true }).click();
    await p.getByRole('navigation', { name: '管理功能' }).waitFor();
    const session = await (await p.request.get(origin + '/api/m1/auth/session')).json();
    const headers = {
        'X-CSRF-Token': session.csrf_token,
        'X-Expected-Session': session.session_id,
        Origin: origin,
      },
      path = origin + '/api/m1/textbooks/' + book + '/editions/';
    const read = async (id) => {
      const res = await p.request.get(path + id, { headers });
      assert(res.ok());
      return res.json();
    };
    const cmd = async (v, action) => {
      const res = await p.request.post(path + v.edition_id, {
        headers,
        data: { request_id: randomUUID(), revision: v.revision, action },
      });
      assert(res.ok(), await res.text());
      return res.json();
    };
    const original = await read(base);
    assert.equal(original.status, 'published');
    const copy = await cmd(original, 'copy');
    assert(copy.edition_id !== base);
    try {
      const v = await read(copy.edition_id);
      assert.equal(v.base_edition_id, base);
      const sections = new Set(
        v.nodes.filter((n) => n.node_kind === 'section').map((n) => n.node_id),
      );
      const example = v.nodes.find(
        (n) =>
          sections.has(n.parent_id) &&
          ['example', 'paragraph'].includes(n.node_kind) &&
          n.covered_page_ids.length === 1,
      );
      assert(example);
      await p.goto(
        origin +
          '/admin/?textbook=' +
          book +
          '&tree=' +
          copy.edition_id +
          '&node=' +
          example.node_id +
          '#textbooks',
      );
      const leaf = p.locator('[data-node-id="' + example.node_id + '"]');
      await leaf.click();
      const detail = p.getByRole('dialog');
      await detail.getByRole('button', { name: '原文节点操作' }).click();
      await p.getByRole('menuitem', { name: '编辑', exact: true }).click();
      const editor = p.getByRole('region', { name: '编辑节点' });
      await editor.getByLabel('目录短标题').fill('选区调整走查');
      await editor.getByRole('button', { name: /^(?:标记原图选区|调整原图选区)$/ }).click();
      const crop = p.locator('.crop-host');
      const sheet = crop.locator('.sheet');
      await sheet.locator('img').evaluate((im) => im.decode());
      async function drag(start, end) {
        await p.mouse.move(...start);
        await p.mouse.down();
        await p.mouse.move(...end, { steps: 8 });
        await p.mouse.up();
      }
      async function draw() {
        await sheet.evaluate((el) => el.scrollIntoView({ block: 'center' }));
        const b = await sheet.boundingBox();
        await drag(
          [b.x + 0.25 * b.width, b.y + 0.44 * b.height],
          [b.x + 0.7 * b.width, b.y + 0.55 * b.height],
        );
      }
      const box = sheet.locator('.box');
      const coords = async () =>
        box.evaluate((el) => {
          const n = (k) => Math.round(parseFloat(el.style[k]) * 10);
          return [n('left'), n('top'), n('width'), n('height')];
        });
      if (example.content.source_clip) await crop.getByRole('button', { name: '重新框选' }).click();
      await draw();
      await sheet.getByRole('button', { name: '调整左边' }).waitFor();
      assert.equal(await sheet.locator('.handle').count(), 8);
      const initial = await coords();
      const left = sheet.getByRole('button', { name: '调整左边' });
      await left.scrollIntoViewIfNeeded();
      const l = await left.boundingBox();
      await drag(
        [l.x + l.width / 2, l.y + l.height / 2],
        [l.x + l.width / 2 - 24, l.y + l.height / 2],
      );
      const resized = await coords();
      assert(resized[0] < initial[0] && resized[0] + resized[2] === initial[0] + initial[2]);
      assert.deepEqual([resized[1], resized[3]], [initial[1], initial[3]]);
      const corner = sheet.getByRole('button', { name: '调整右下角' });
      await corner.scrollIntoViewIfNeeded();
      const c = await corner.boundingBox();
      await drag(
        [c.x + c.width / 2, c.y + c.height / 2],
        [c.x + c.width / 2 + 12, c.y + c.height / 2 + 10],
      );
      const enlarged = await coords();
      assert(enlarged[2] > resized[2] && enlarged[3] > resized[3]);
      const b = await box.boundingBox();
      await drag(
        [b.x + b.width / 2, b.y + b.height / 2],
        [b.x + b.width / 2 + 15, b.y + b.height / 2 - 8],
      );
      const moved = await coords();
      assert(moved[0] > enlarged[0] && moved[1] < enlarged[1]);
      assert.deepEqual(moved.slice(2), enlarged.slice(2));
      await crop.getByRole('button', { name: '重新框选' }).click();
      assert.equal(await sheet.locator('.handle').count(), 0);
      await crop.getByRole('button', { name: '取消重画' }).click();
      assert.deepEqual(await coords(), moved);
      await crop.getByRole('button', { name: '重新框选' }).click();
      await draw();
      assert.deepEqual(await coords(), initial);
      await left.focus();
      await left.press('Shift+ArrowRight');
      const final = await coords();
      assert.equal(final[0], initial[0] + 1);
      const [x, y, width, height] = final;
      const saved = p.waitForResponse(
        (r) => r.request().method() === 'POST' && r.url() === path + copy.edition_id,
      );
      await editor.getByRole('button', { name: '保存节点' }).click();
      assert((await saved).ok());
      await editor.waitFor({ state: 'hidden' });
      const edited = (await read(copy.edition_id)).nodes.find((n) => n.node_id === example.node_id);
      assert.deepEqual(edited.content.source_clip.box, [x, y, x + width, y + height]);
      assert.equal(edited.content.text, example.content.text);
      await p.reload();
      await leaf.click();
      await p.getByRole('dialog').getByRole('button', { name: '原文节点操作' }).click();
      await p.getByRole('menuitem', { name: '编辑', exact: true }).click();
      await editor.getByRole('button', { name: '调整原图选区' }).click();
      await left.waitFor();
      assert.deepEqual(await coords(), final);
      console.log(
        '8 handles, drag edge, corner, move, redraw, cancel, keyboard, save and reload OK',
      );
    } finally {
      const current = await read(copy.edition_id);
      assert.equal(current.base_edition_id, base);
      assert.equal(current.status, 'draft');
      await cmd(current, 'discard');
    }
  } finally {
    await b.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
