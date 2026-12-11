// 合成两个方面的任务，核对评估标准与目标是否沿用同一份任务定义。
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const origin = process.env.M1_TEST_DOMAIN_ORIGIN || 'http://127.0.0.1:5296';
const book = {
  textbook_id: 'book',
  course_id: 'course',
  import_id: 'import',
  metadata: { title: '分数除法' },
};
const taskRef = { kind: 'task', object_id: 'task', version: 1 };
const task = {
  task_ref: taskRef,
  chapter_id: 'chapter',
  name: '解释等分的意义',
  method_refs: [],
  method_names: [],
  assessment_basis: 'task_requirements',
  assessment_requirements: { understanding: '解释平均分后每份对应的分率。', transfer: null },
};
const model = {
  edition_id: 'model',
  kind: 'extraction',
  status: 'published',
  tree_id: 'tree',
  number: 2,
  entries: [task],
};
const tree = {
  number: 1,
  nodes: [
    {
      node_id: 'chapter',
      parent_id: null,
      sibling_order: 0,
      node_kind: 'section',
      content: { text: '分数除法（一）' },
      covered_page_ids: [],
    },
  ],
};
const claimRef = { claim_id: 'claim', revision: 1 };
const standard = {
  title: task.name,
  task_id: 'task',
  description: '能画图并说明等分。',
  performance: {
    pass_description: '说明正确',
    fail_description: '说明有误',
    unknown_description: '无作答',
    aspects: [
      { aspect: 'independent', evidence: '独立完成' },
      { aspect: 'understanding', evidence: '说明等分原理' },
    ],
  },
  methods: [],
};
const published = {
  model_id: 'standard',
  name: '分数除法评估标准',
  number: 1,
  status: 'published',
  revision: 1,
  claims: [standard],
};
const draft = { ...published, model_id: 'draft-standard', number: 2, status: 'draft' };
const claim = {
  claim_ref: claimRef,
  gaps: [],
  definition: {
    title: task.name,
    task_ref: taskRef,
    aspects: [
      { code: 'independent', label: '独立' },
      { code: 'understanding', label: '理解' },
    ],
    methods: [],
    aspect_rules: standard.performance.aspects.map((a) => ({
      aspect_code: a.aspect,
      evidence_requirements: [a.evidence],
    })),
  },
};
const guides = ['explanation', 'question', 'detection', 'chat'].map((activity) => ({
  activity,
  id: activity,
  name: activity,
  family: activity,
  version: 1,
  status: 'published',
  body: '合成指引',
  is_default: true,
}));
const goal = {
  title: '分数学习目标',
  target_ref: { target_id: 'goal', revision: 1 },
  domain_id: 'domain',
  textbook_id: 'book',
  extraction_id: 'model',
  assessment_id: 'standard',
  published: false,
  activity_guides: guides,
  items: [],
  gaps: [],
};
const assessmentPath = 'evaluation/textbooks/book/extractions/model/models';
async function run() {
  const browser = await chromium.launch({ executablePath: process.env.M1_TEST_BROWSER_EXECUTABLE });
  const page = await browser.newPage();
  const errors = [];
  page.setDefaultTimeout(60000);
  let savedClaim, savedGoal;
  page.on('pageerror', (e) => errors.push(e.message));
  await page.route('**/api/m1/**', async (route) => {
    const req = route.request(),
      path = new URL(req.url()).pathname.slice('/api/m1/'.length);
    let data;
    if (path === 'auth/session')
      data = {
        session_id: 'session',
        expires_at: new Date(Date.now() + 3600000).toISOString(),
        csrf_token: 'csrf',
        account: { role: 'admin', display_name: '合成管理员', account_id: 'u', usage_gaps: [] },
      };
    else if (path === 'domains')
      data = { items: [{ object_ref: { object_id: 'domain' }, name: '数学' }] };
    else if (path === 'textbooks') data = { items: [book] };
    else if (path === 'course-catalog')
      data = [{ domain_id: 'domain', textbook_id: 'book', course_id: 'course', name: '数学课程' }];
    else if (path === 'textbooks/book/editions') data = [model];
    else if (path === 'textbooks/book/editions/model') data = model;
    else if (path === 'textbooks/book/editions/tree') data = tree;
    else if (path === assessmentPath) data = [published, draft];
    else if (path === assessmentPath + '/draft-standard' && req.method() === 'POST') {
      savedClaim = req.postDataJSON().claims[0];
      data = draft;
    } else if (path === 'activity-guides') data = guides;
    else if (path === 'evaluation/models/standard/claims')
      data = [{ claim_ref: claimRef, task_ref: taskRef, title: task.name }];
    else if (path === 'evaluation/claims/claim') data = { claim };
    else if (path === 'learning-targets' && req.method() === 'GET') data = { items: [goal] };
    else if (path === 'learning-targets' && req.method() === 'POST') {
      savedGoal = req.postDataJSON();
      data = { result: { target: { ...goal, items: savedGoal.items } } };
    } else throw new Error('未预期请求 ' + path);
    await route.fulfill({ json: data });
  });
  try {
    await page.goto(origin + '/admin/#evaluation');
    await page.locator('.scope .el-select').first().click();
    await page.getByRole('option', { name: '数学', exact: true }).click();
    await page.getByRole('button', { name: '编辑', exact: true }).click();
    await page.getByRole('columnheader', { name: '评估方面' }).waitFor();
    await page
      .getByRole('row')
      .filter({ hasText: task.name })
      .getByText('独立、理解', { exact: true })
      .waitFor();
    await page.getByRole('button', { name: '编辑判据' }).click();
    const dlg = page.getByRole('dialog', { name: task.name });
    await dlg.getByText(task.assessment_requirements.understanding, { exact: true }).waitFor();
    assert.equal(await dlg.getByRole('checkbox').count(), 0);
    assert.equal(await dlg.getByText('迁移的证据', { exact: true }).count(), 0);
    const commit = page.waitForResponse(
      (r) => r.request().method() === 'POST' && r.url().endsWith('/draft-standard'),
    );
    await dlg.getByRole('button', { name: '保存判据' }).click();
    await commit;
    assert.deepEqual(
      savedClaim.performance.aspects.map((a) => a.aspect),
      ['independent', 'understanding'],
    );
    await page.goto(origin + '/admin/#targets');
    await page.getByRole('button', { name: goal.title, exact: true }).click();
    const save = page.waitForResponse(
      (r) => r.request().method() === 'POST' && r.url().endsWith('learning-targets'),
    );
    await page.getByLabel('纳入目标：' + task.name).check();
    const rules = page.locator('.rules');
    await rules.getByText('说明等分原理', { exact: true }).waitFor();
    assert.equal(await rules.getByRole('checkbox').count(), 0);
    assert.deepEqual(await rules.locator('dt').allTextContents(), ['独立', '理解', '保持']);
    await save;
    assert.deepEqual(savedGoal.items[0].aspects, []);
    assert.deepEqual(savedGoal.items[0].task_ref, taskRef);
    assert.deepEqual(errors, []);
    console.log('任务评估要求、整套判据编辑、目标只选任务通过');
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
