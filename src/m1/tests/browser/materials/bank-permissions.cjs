// 浏览器中核对四种编辑权限，拦截全部 API，不读写真实题库。
const { chromium } = require('playwright');
const assert = require('node:assert/strict');

const textbook = {
  textbook_id: 'book',
  course_id: 'course',
  domain_id: 'math',
  metadata: { title: '教材' },
};
function row(item_id, title, status, edit_mode) {
  return {
    item_id,
    course_id: 'course',
    status,
    edit_mode,
    revision: 1,
    version: 1,
    selected_version: status === 'approved' ? 1 : null,
    can_approve: status === 'draft',
    can_reparse: edit_mode === 'full',
    links: [],
    at_risk_tasks: [],
    content: {
      title,
      statement: '15 个球，每份 3 个。',
      structured: true,
      question_type: 'choice',
      pictures: [],
      source: {
        kind: 'textbook',
        tree_id: 'tree',
        node_ids: ['node'],
        page_ids: ['page'],
        clips: [],
      },
      units: [
        {
          key: 'q',
          prompt: '一共有几份？',
          answer_basis: '15 ÷ 3 = 5',
          requires_source_image: false,
          responses: [
            {
              key: 'r',
              kind: 'single',
              options: [
                { key: 'x', text: '5 份' },
                { key: 'y', text: '6 份' },
              ],
            },
          ],
          answer_key: status === 'draft' ? {} : { r: 'x' },
          solutions: [{ content: '15 ÷ 3 = 5', origin: 'teacher', kc_refs: [] }],
        },
      ],
      missing_materials: [],
    },
  };
}
async function run() {
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
    page.setDefaultTimeout(30000);
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    const items = [
      row('unlocked', '待修订原题', 'draft', 'full'),
      row('locked', '锁定题面原题', 'draft', 'answers'),
      row('passed', '已核验原题', 'approved', 'none'),
      row('stopped', '已停用原题', 'retired', 'none'),
    ];
    const responses = {
      'auth/session': {
        session_id: 'session',
        csrf_token: 'csrf',
        account: { role: 'admin', account_id: 'user', display_name: '管理员', usage_gaps: [] },
        expires_at: new Date(Date.now() + 3600000).toISOString(),
      },
      domains: { items: [{ object_ref: { kind: 'domain', object_id: 'math' }, name: '数学' }] },
      'course-catalog': [{ ...textbook, name: '分数除法' }],
      textbooks: { items: [] },
      'textbooks/book': { import: { textbook, sources: [] } },
      'textbooks/book/editions': [],
      'textbooks/book/editions/pages': [],
      'courses/course/items': { items, next_cursor: null },
    };
    let saved;
    await page.route('**/api/m1/**', (route) => {
      const req = route.request(),
        path = new URL(req.url()).pathname.slice('/api/m1/'.length);
      if (path === 'courses/course/items/commands') {
        saved = req.postDataJSON();
        const changed = { ...items[1], content: saved.content, revision: 2, version: 2 };
        items[1] = changed;
        return route.fulfill({ json: { result: changed } });
      }
      return route.fulfill({ json: responses[path] ?? { items: [] } });
    });
    const origin = process.env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5295';
    await page.goto(origin + '/admin/?textbook=book&bank_tree=#textbooks', { waitUntil: 'commit' });
    const dialog = page.locator('.bank-review-dialog');
    const button = (box, name) => box.getByRole('button', { name, exact: true });
    for (const index of [0, 2, 3, 1]) {
      const item = items[index];
      const line = page.getByRole('row').filter({ hasText: item.content.title });
      await line.locator('.bank-title').first().waitFor();
      assert.equal(await button(line, '更多操作').count(), item.status === 'retired' ? 0 : 1);
      await line.locator('.bank-title').first().click();
      await dialog.waitFor();
      for (const [name, allowed] of [
        ['停用', item.status !== 'retired'],
        ['通过核验', item.can_approve],
        ['重新解析', item.can_reparse],
        ['编辑', item.edit_mode === 'full'],
        ['修订题目', item.edit_mode === 'full'],
        ['补充答案与依据', item.edit_mode === 'answers'],
      ])
        assert.equal(
          await button(dialog, name).count(),
          allowed ? 1 : 0,
          item.content.title + ' ' + name,
        );
      if (index !== 1) {
        await page.keyboard.press('Escape');
        await dialog.waitFor({ state: 'hidden' });
      }
    }
    await button(dialog, '补充答案与依据').click();
    const editor = page.getByRole('dialog', { name: '补充答案与依据' });
    await editor.waitFor();
    for (const field of ['题目名称', '设问与作答要求', '选项 A'])
      assert.equal(await editor.getByLabel(field, { exact: true }).isEditable(), false);
    for (const name of [
      '添加小问',
      '本问增加作答项',
      '移除作答项',
      '添加选项',
      '上移',
      '添加配图',
      '登记缺失材料',
    ])
      assert.equal(await button(editor, name).count(), 0);
    await editor
      .locator('.el-select')
      .filter({ has: page.getByRole('combobox', { name: '正确答案' }) })
      .click();
    await page.getByRole('option', { name: 'A', exact: true }).click();
    const original = items[1].content;
    await button(editor, '保存修订').click();
    await editor.waitFor({ state: 'hidden' });
    assert.equal(saved.action, 'revise');
    assert.equal(saved.expected_revision, 1);
    assert.deepEqual(saved.content, {
      ...original,
      units: [{ ...original.units[0], answer_key: { r: 'x' } }],
    });
    assert.deepEqual(errors, []);
    console.log('题库管理权限检查通过');
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
