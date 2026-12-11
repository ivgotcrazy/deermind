// 核对课程题库独立收录、修订与审核；任务的评估要求由领域模型管理。
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

const base = process.env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5295';
const task = {
  key: 'relation',
  name: '用图表示数量关系',
  description: '独立表示关系并说明数量。',
  chapter_id: 'chapter',
  expected_output: '提交带标注的图。',
  assessment_requirements: { understanding: '解释图上两种量的关系。', transfer: null },
  completion_conditions: '',
  task_type: 'composite',
  knowledge_key: null,
  requirements: [
    { id: 'draw', text: '画出数量关系图' },
    { id: 'label', text: '标明对应数量' },
  ],
  source_nodes: [],
  prerequisites: [],
  methods: [],
  reuse_nodes: [],
};
const item = {
  item_id: 'item',
  course_id: 'course',
  version: 1,
  revision: 1,
  status: 'approved',
  selected_version: 1,
  content: {
    title: '读书进度',
    statement: '用图说明读书进度。',
    source: {
      kind: 'textbook',
      tree_id: 'tree',
      node_ids: ['q'],
      page_ids: ['page'],
      clips: [
        {
          node_id: 'q',
          page_id: 'page',
          box: [100, 100, 800, 300],
          role: 'unit',
          unit_key: 'diagram',
        },
      ],
    },
    units: [
      { key: 'whole', prompt: '画图并标注', answer_basis: '图示及标注正确' },
      { key: 'diagram', prompt: '读教材图回答', answer_basis: '读图正确' },
    ],
    solutions: [],
    missing_materials: [],
  },
  links: [],
  at_risk_tasks: [],
};
const tree = {
  kind: 'tree',
  status: 'published',
  edition_id: 'tree',
  textbook_id: 'book',
  number: 1,
  revision: 1,
  pages: [{ page_id: 'page', name: '合成原页', printed: '1' }],
  nodes: [
    { node_id: 'chapter', parent_id: null, node_kind: 'unit', content: { text: '第一单元' } },
    { node_id: 's', parent_id: 'chapter', node_kind: 'section', content: { text: '第一节' } },
    { node_id: 'q', parent_id: 's', node_kind: 'exercise', content: { text: '读书进度' } },
  ].map((n) => ({ ...n, covered_page_ids: ['page'], sibling_order: 0 })),
  reviews: [],
  entries: [],
};
const published = {
  ...tree,
  kind: 'extraction',
  tree_id: 'tree',
  edition_id: 'published',
  number: 1,
  teaching: { tasks: [task], knowledge: [], item_links: [] },
  entries: [
    {
      task_key: 'relation',
      name: task.name,
      task_ref: { kind: 'task', object_id: 't1', version: 1 },
      knowledge: [],
      knowledge_names: [],
    },
  ],
};
const draft = {
  ...published,
  status: 'draft',
  edition_id: 'draft',
  number: 2,
  entries: [],
  teaching: { tasks: [task], knowledge: [], item_links: [] },
};
const versions = [draft, published, tree];
const generatedContent = {
  ...item.content,
  title: '本次活动生成的合成题',
  statement: '表示气温的变化。',
  source: { kind: 'generated', check_id: 'check-1' },
  units: [{ key: 'whole', prompt: '', answer_basis: '准确列式并说明关系。' }],
};
const items = [
  item,
  {
    ...item,
    item_id: 'generated',
    status: 'draft',
    selected_version: null,
    content: generatedContent,
  },
  {
    ...item,
    item_id: 'figure-only',
    status: 'draft',
    selected_version: null,
    content: { ...generatedContent, title: '仅凭原图才能作答', statement: '看图描述气温的变化。' },
  },
  {
    ...item,
    item_id: 'source-transcription',
    status: 'draft',
    selected_version: null,
    content: {
      ...item.content,
      title: '分数乘法计算',
      statement: '计算 8×1/4。',
      units: [{ key: 'whole', prompt: '', answer_basis: '2' }],
      source: {
        ...item.content.source,
        clips: [{ ...item.content.source.clips[0], role: 'statement', unit_key: null }],
      },
    },
  },
];
const actions = [];
let finishInitialRead;
const initialRead = new Promise((resolve) => {
  finishInitialRead = resolve;
});

async function serve(route) {
  const request = route.request();
  const path = new URL(request.url()).pathname.replace('/api/m1/', '');
  let json;
  if (path === 'auth/session')
    json = {
      session_id: 'session',
      csrf_token: 'csrf',
      account: { role: 'admin', account_id: 'user', display_name: '合成管理员', usage_gaps: [] },
      expires_at: new Date(Date.now() + 3600000).toISOString(),
    };
  else if (path === 'domains')
    json = {
      items: [{ object_ref: { kind: 'domain', object_id: 'math', version: 1 }, name: '数学' }],
    };
  else if (path === 'domains/math/objects/math')
    json = {
      object: {
        object_ref: { kind: 'domain', object_id: 'math', version: 1 },
        content: { name: '数学' },
      },
    };
  else if (path === 'course-catalog')
    json = [
      {
        domain_id: 'math',
        course_id: 'course',
        name: '分数与比例',
        textbook_id: 'book',
        textbook_title: '合成教材',
      },
    ];
  else if (path === 'textbooks') json = { items: [] };
  else if (path === 'textbooks/book')
    json = {
      import: {
        textbook: {
          textbook_id: 'book',
          import_id: 'import',
          course_id: 'course',
          domain_id: 'math',
          metadata: { title: '合成教材' },
        },
        sources: [],
      },
    };
  else if (path === 'textbooks/book/editions') json = versions;
  else if (path === 'textbooks/book/editions/pages') json = tree.pages;
  else if (path === 'textbooks/book/editions/pages/page')
    return route.fulfill({
      contentType: 'image/svg+xml',
      body: '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="160"><rect width="120" height="160" fill="white"/></svg>',
    });
  else if (path.startsWith('textbooks/book/editions/')) {
    const edition = versions.find((v) => v.edition_id === path.split('/').at(-1));
    assert(edition);
    if (request.method() === 'POST') {
      const cmd = request.postDataJSON();
      assert.equal(edition.edition_id, 'draft');
      assert.equal(cmd.action, 'edit_teaching');
      assert.equal(cmd.revision, edition.revision);
      edition.teaching = cmd.teaching;
      edition.revision++;
    }
    json = edition;
  } else if (path === 'courses/course/items') {
    await initialRead;
    const q = new URL(request.url()).searchParams;
    const filtered = q.has('task_id') ? items.filter((i) => i === item) : items;
    json = q.has('cursor')
      ? { items: filtered.slice(1), next_cursor: null }
      : { items: filtered.slice(0, 1), next_cursor: filtered.length > 1 ? 'page2' : null };
  } else if (items.some((i) => path === 'courses/course/items/' + i.item_id))
    json = items.find((i) => path.endsWith('/' + i.item_id));
  else if (path === 'courses/course/items/commands') {
    const cmd = request.postDataJSON();
    if (cmd.action === 'create') {
      assert.equal(cmd.model_id, undefined);
      const created = {
        ...item,
        item_id: 'new',
        content: cmd.content,
        status: 'draft',
        selected_version: null,
        links: [],
      };
      items.push(created);
      return route.fulfill({ json: { result: created } });
    }
    if (['approve', 'retire', 'revise'].includes(cmd.action)) {
      const target = items.find((i) => i.item_id === cmd.item_id);
      assert.equal(cmd.expected_revision, target.revision);
      actions.push(cmd.action);
      target.revision++;
      if (cmd.action === 'revise') {
        target.version++;
        target.content = cmd.content;
        target.status = 'draft';
      } else {
        target.status = cmd.action === 'approve' ? 'approved' : 'retired';
        target.selected_version = cmd.action === 'approve' ? target.version : null;
      }
      return route.fulfill({ json: { result: target } });
    }
    throw Error('Unexpected bank command ' + cmd.action);
  } else throw Error('Unexpected fixture request ' + path);
  await route.fulfill({ json });
}

async function selectOption(page, select, name) {
  await select.click();
  await page.getByRole('option', { name, exact: true }).click();
}

async function run() {
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.route('**/api/m1/**', serve);
    page.setDefaultTimeout(20000);
    await page.goto(base + '/admin/?textbook=book&extraction=draft#textbooks', {
      waitUntil: 'commit',
    });
    const bankTab = page.getByRole('button', { name: '课程题库', exact: true });
    await bankTab.click();
    await page.getByText('正在读取课程题库…', { exact: true }).waitFor();
    assert.equal(await page.getByText('共 0 题', { exact: true }).count(), 0);
    finishInitialRead();
    const breadcrumb = page.getByRole('navigation', { name: '面包屑' });
    await breadcrumb.getByText('分数与比例', { exact: true }).waitFor();
    assert.equal(
      await breadcrumb.getByRole('link', { name: '数学', exact: true }).getAttribute('href'),
      '/admin/#domain?domain=math',
    );
    await page.locator('.filters').getByPlaceholder('搜索题名或题干').waitFor();
    await page.getByRole('row').filter({ hasText: generatedContent.title }).waitFor();
    const search = page.getByPlaceholder('搜索题名或题干');
    await search.fill('读书进度');
    await page
      .getByRole('row')
      .filter({ hasText: generatedContent.title })
      .waitFor({ state: 'hidden' });
    await search.clear();
    await selectOption(
      page,
      page.locator('.filters .el-select').filter({ has: page.getByLabel('教材章节') }),
      '第一单元',
    );
    assert.deepEqual(
      await page.locator('.bank .el-table__body tr td:first-child button').allTextContents(),
      [item.content.title, '分数乘法计算'],
    );
    await page.locator('.bank').getByRole('button', { name: '重置' }).click();
    assert.equal(await page.getByLabel('用途任务').count(), 0);
    await page.getByRole('row').filter({ hasText: item.content.title }).click();
    const review = page.getByRole('dialog', { name: item.content.title, exact: true });
    await review.waitFor();
    assert.equal(await page.locator('.bank > article').count(), 0);
    assert.equal(
      await review.getByRole('tab', { name: '核验内容' }).getAttribute('aria-selected'),
      'true',
    );
    await review.getByRole('img', { name: '设问原图' }).evaluate((image) => image.decode());
    await page.getByRole('button', { name: '查看所在原页' }).click();
    const original = page.getByRole('dialog', { name: '教材原页', exact: true });
    await original.locator('img').evaluate((image) => image.decode());
    await page.keyboard.press('Escape');
    await original.waitFor({ state: 'hidden' });
    assert.equal(await review.getByRole('tab', { name: '任务关联' }).count(), 0);
    await review.locator('.el-dialog__headerbtn').click();
    await review.waitFor({ state: 'hidden' });
    await page.getByRole('button', { name: '工作台', exact: true }).click();
    await page.getByRole('tab', { name: '任务', exact: true }).click();
    await page.getByRole('button', { name: task.name, exact: true }).click();
    const drawer = page.getByRole('dialog', { name: task.name });
    await drawer.getByText('作答应包含 · ' + task.expected_output).waitFor();
    assert.deepEqual(
      await drawer.getByRole('list', { name: '完成要求' }).getByRole('listitem').allTextContents(),
      task.requirements.map((r) => r.text),
    );
    assert.equal(await drawer.getByRole('button', { name: /课程配题/ }).count(), 0);
    await drawer.getByText('解释图上两种量的关系。', { exact: true }).waitFor();
    await drawer.getByText('不单独评估', { exact: true }).waitFor();
    await drawer.getByRole('button', { name: '编辑', exact: true }).click();
    await drawer
      .getByRole('radiogroup', { name: '迁移评估方式' })
      .getByText('单独评估', { exact: true })
      .click();
    await drawer
      .getByPlaceholder('换成什么条件，学生仍须完成本任务的全部要求？')
      .fill('更换比较基准后，仍须正确画图并标注。');
    await drawer.getByRole('button', { name: '保存草稿', exact: true }).click();
    await drawer.getByText('更换比较基准后，仍须正确画图并标注。', { exact: true }).waitFor();
    assert.equal(
      draft.teaching.tasks[0].assessment_requirements.transfer,
      '更换比较基准后，仍须正确画图并标注。',
    );
    assert.equal(draft.teaching.item_links, undefined);
    await page.keyboard.press('Escape');
    // 模拟升级之前的草稿。只改任务名称不得暗中替管理员决定是否评理解和迁移。
    draft.teaching.tasks[0].assessment_requirements = null;
    await page.reload();
    await page.getByRole('tab', { name: '任务', exact: true }).click();
    await page.getByRole('button', { name: task.name, exact: true }).click();
    await drawer.getByRole('button', { name: '编辑', exact: true }).click();
    const legacy = page.locator('.task-drawer:visible');
    assert.equal(await legacy.getByRole('radio', { checked: true }).count(), 0);
    const option = legacy.locator('.assessment-choice .el-radio').first();
    const bullet = await option.locator('.el-radio__inner').boundingBox();
    const text = await option.locator('.el-radio__label').boundingBox();
    assert(
      bullet && text && Math.abs(bullet.y + bullet.height / 2 - (text.y + text.height / 2)) < 5,
    );

    await legacy.getByLabel('任务名称', { exact: true }).fill('解释数量的等分关系');
    const savedTitle = page.waitForResponse(
      (r) => r.url().endsWith('/editions/draft') && r.request().method() === 'POST',
    );
    await legacy.getByRole('button', { name: '保存草稿' }).click();
    await savedTitle;
    assert.equal(draft.teaching.tasks[0].assessment_requirements, null);
    await legacy.getByRole('button', { name: '编辑', exact: true }).click();
    await legacy
      .getByRole('radiogroup', { name: '理解评估方式' })
      .getByText('不单独评估', { exact: true })
      .click();
    await legacy.getByRole('button', { name: '保存草稿' }).click();
    await legacy.getByText('请选择是否单独评估迁移。', { exact: true }).waitFor();
    await legacy
      .getByRole('radiogroup', { name: '迁移评估方式' })
      .getByText('单独评估', { exact: true })
      .click();
    await legacy.getByRole('button', { name: '保存草稿' }).click();
    await legacy.getByText('请填写迁移的具体评估要求。', { exact: true }).waitFor();
    await legacy
      .getByRole('radiogroup', { name: '迁移评估方式' })
      .getByText('不单独评估', { exact: true })
      .click();
    const confirmed = page.waitForResponse(
      (r) => r.url().endsWith('/editions/draft') && r.request().method() === 'POST',
    );
    await legacy.getByRole('button', { name: '保存草稿' }).click();
    await confirmed;
    assert.deepEqual(draft.teaching.tasks[0].assessment_requirements, {
      understanding: null,
      transfer: null,
    });
    await legacy.getByRole('button', { name: '编辑', exact: true }).waitFor();
    await legacy.locator('.el-drawer__close-btn').click();
    await legacy.waitFor({ state: 'hidden' });
    await bankTab.click();
    await page.getByRole('button', { name: '手工录题' }).click();
    const editor = page.getByRole('dialog', { name: '手工录题' });
    await editor.getByLabel('题目名称').fill('第二道合成题');
    await editor.getByLabel('题干（学生可见）').fill('画出图示。');
    await editor.getByLabel('备注（选填）').fill('核对新题。');
    assert.equal(await editor.getByText('自动匹配到领域模型版本').count(), 0);
    await editor.getByRole('button', { name: '保存待核验题目' }).click();
    await page.getByRole('heading', { name: '第二道合成题' }).waitFor();
    const created = page.getByRole('dialog', { name: '第二道合成题' });
    await created.getByRole('button', { name: '修订题目' }).click();
    const revise = page.getByRole('dialog', { name: '修订题目' });
    assert.equal(await revise.getByLabel('单元标识').count(), 0);
    const saveRevision = revise.getByRole('button', { name: '保存新版本' });
    assert(await saveRevision.isDisabled());
    await revise.getByRole('button', { name: '拆成多个小问' }).click();
    assert(await saveRevision.isDisabled());
    await revise.getByRole('button', { name: '移除本问' }).last().click();
    await revise.getByRole('button', { name: '添加题内解法' }).click();
    assert(await saveRevision.isDisabled());
    await revise.getByLabel('解题过程', { exact: true }).fill('先画出表示全书的线段。');
    assert(await saveRevision.isEnabled());
    await revise.getByRole('button', { name: '移除解法' }).click();
    assert(await saveRevision.isDisabled());
    await revise.getByRole('button', { name: '登记缺失材料' }).click();
    assert(await saveRevision.isDisabled());
    await revise.getByLabel('待补材料').fill('缺少线段图。');
    assert(await saveRevision.isEnabled());
    await revise.getByRole('button', { name: '已补齐，移除此项' }).click();
    assert(await saveRevision.isDisabled());
    await revise.getByLabel('答案或判定依据').fill('图中显示对应数量。');
    await revise.getByLabel('备注（选填）').fill('补充判定依据。');
    await page.keyboard.press('Escape');
    await page.getByRole('button', { name: '继续编辑' }).click();
    await saveRevision.click();
    await revise.waitFor({ state: 'hidden' });
    for (const label of ['通过核验', '停用']) {
      const button = created.getByRole('button', { name: label, exact: true });
      await button.click();
      const box = page
        .getByRole('dialog')
        .filter({ has: page.getByRole('button', { name: '确认', exact: true }) })
        .last();
      await box.getByRole('button', { name: '取消' }).click();
      await box.waitFor({ state: 'hidden' });
      await button.click();
      await box.getByRole('button', { name: '确认' }).click();
      await box.waitFor({ state: 'hidden' });
    }
    await created.getByText('已停用', { exact: true }).waitFor();
    await created.locator('.el-dialog__headerbtn').click();
    await created.waitFor({ state: 'hidden' });
    for (const name of ['已核验生成题', '教材原题']) {
      assert.equal(await page.getByRole('button', { name, exact: true }).count(), 0);
    }
    for (const name of ['状态', '操作']) {
      await page.getByRole('columnheader', { name, exact: true }).waitFor();
    }
    for (const name of ['关联任务', '关联用途']) {
      assert.equal(await page.getByRole('columnheader', { name, exact: true }).count(), 0);
    }
    const generatedRow = page.getByRole('row').filter({ hasText: generatedContent.title });
    await generatedRow.getByText('待核验', { exact: true }).waitFor();
    await generatedRow.getByRole('button', { name: '核验', exact: true }).click();
    const reviewGenerated = page.getByRole('dialog', { name: generatedContent.title });
    await reviewGenerated.getByText(/等待核验期间不会再次供题/).waitFor();
    await reviewGenerated.getByRole('tab', { name: '学生题卡预览' }).click();
    await reviewGenerated.getByRole('tab', { name: '核验内容' }).click();
    await reviewGenerated.getByRole('button', { name: '通过核验' }).click();
    await page.getByRole('button', { name: '确认', exact: true }).click();
    await reviewGenerated.getByText('已核验', { exact: true }).waitFor();
    await reviewGenerated.locator('.el-dialog__headerbtn').click();
    await reviewGenerated.waitFor({ state: 'hidden' });
    await generatedRow.getByRole('button', { name: '查看' }).waitFor();
    const figureRow = page.getByRole('row').filter({ hasText: '仅凭原图才能作答' });
    await figureRow.getByText('学生题卡缺少图表').waitFor();
    await figureRow.getByRole('button', { name: '核验' }).click();
    const unready = page.getByRole('dialog', { name: '仅凭原图才能作答' });
    assert(await unready.getByRole('button', { name: '通过核验' }).isDisabled());
    await unready.getByText(/本题每个小问都依赖未呈现的图表/).waitFor();
    await unready.locator('.el-dialog__headerbtn').click();
    await unready.waitFor({ state: 'hidden' });
    const sourceRow = page.getByRole('row').filter({ hasText: '分数乘法计算' });
    await sourceRow.getByText('原图用途待确认').waitFor();
    await sourceRow.getByRole('button', { name: '核验' }).click();
    const sourced = page.getByRole('dialog', { name: '分数乘法计算' });
    assert(await sourced.getByRole('button', { name: '通过核验' }).isDisabled());
    await sourced.getByRole('button', { name: '修订题目' }).click();
    const revision = page.getByRole('dialog', { name: '修订题目' });
    const choice = revision.getByRole('radiogroup', { name: '原图用途' });
    assert.equal(await choice.getByRole('radio', { checked: true }).count(), 0);
    await choice.getByText('作答需要原图', { exact: true }).click();
    await revision.getByText(/本问作答需要图表/).waitFor();
    await choice.getByText('仅供对照原文', { exact: true }).click();
    await revision.getByRole('button', { name: '保存新版本' }).click();
    await revision.waitFor({ state: 'hidden' });
    await sourced.getByRole('button', { name: '通过核验', disabled: false }).waitFor();
    const updated = items.find((i) => i.item_id === 'source-transcription');
    assert.equal(updated.content.units[0].requires_source_image, false);
    assert.equal(updated.content.source.clips.length, 1);
    await sourced.getByRole('tab', { name: '学生题卡预览' }).click();
    assert.equal(await sourced.locator('.preview .warning').count(), 0);
    await sourced.locator('.el-dialog__headerbtn').click();
    await sourced.waitFor({ state: 'hidden' });
    await breadcrumb.getByRole('link', { name: '数学', exact: true }).click();
    await page.getByRole('button', { name: '分数与比例', exact: true }).waitFor();
    await page.getByRole('button', { name: '返回领域列表', exact: true }).click();
    await page.getByRole('button', { name: '新建领域' }).waitFor();
    assert.deepEqual(actions, ['revise', 'approve', 'retire', 'approve', 'revise']);
    assert.deepEqual(errors, []);
    console.log('课程题库独立收录、审核、任务评估要求及空状态通过');
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
