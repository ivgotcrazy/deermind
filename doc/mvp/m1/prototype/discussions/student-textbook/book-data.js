// 仅使用学生可读的 GET 响应。read 可替换为带会话的正式 GET。
const mockSpaceId = '77874b9a-4a4f-598d-8d18-1c461e98a45e';
async function mockGet(path) {
  if (!Object.hasOwn(mockResponses, path)) throw new Error('缺少此请求的模拟响应');
  return mockResponses[path];
}

const aspectNames = {
  independent: '独立完成',
  understanding: '理解与解释',
  transfer: '迁移',
  retention: '保持',
};
const sameMethod = (a, b) => a.object_id === b.object_id && a.version === b.version;
const sameClaim = (a, b) => a.claim_id === b.claim_id && a.revision === b.revision;
const sameRef = (a, b) =>
  a?.owner === b.owner &&
  a?.type === b.type &&
  a?.id === b.id &&
  (a?.version ?? null) === (b.version ?? null) &&
  (a?.revision ?? null) === (b.revision ?? null) &&
  (a?.path ?? null) === (b.path ?? null);

// 与 build_teaching 的发布标识规则一致。名称可重复，条目顺序也会因前置依赖而改变。
async function publishedId(namespace, key) {
  const bytes = Uint8Array.from(namespace.replaceAll('-', '').match(/../g), (v) => parseInt(v, 16));
  const name = new TextEncoder().encode(key);
  const input = new Uint8Array(bytes.length + name.length);
  input.set(bytes);
  input.set(name, bytes.length);
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-1', input)).slice(0, 16);
  digest[6] = (digest[6] & 15) | 80;
  digest[8] = (digest[8] & 63) | 128;
  const hex = Array.from(digest, (v) => v.toString(16).padStart(2, '0')).join('');
  return [
    hex.slice(0, 8),
    hex.slice(8, 12),
    hex.slice(12, 16),
    hex.slice(16, 20),
    hex.slice(20),
  ].join('-');
}

function buildOutline(tree, entries) {
  const children = new Map();
  for (const n of tree.nodes) {
    if (!children.has(n.parent_id)) children.set(n.parent_id, []);
    children.get(n.parent_id).push(n);
  }
  const chapters = [];
  function visit(parent, chapter, section) {
    for (const n of (children.get(parent) ?? []).sort(
      (a, b) => a.sibling_order - b.sibling_order,
    )) {
      let ch = chapter,
        sec = section;
      const title =
        n.content?.text ||
        children.get(n.node_id)?.find((v) => v.node_kind === 'heading')?.content?.text;
      if (['chapter', 'section', 'unit'].includes(n.node_kind)) {
        const page = n.covered_page_ids[0];
        if (!ch) {
          ch = {
            id: n.node_id,
            title: title || '未题名章节',
            number: String(chapters.length + 1).padStart(2, '0'),
            startPage: page,
            sections: [],
            tasks: [],
          };
          chapters.push(ch);
        } else {
          sec = { id: n.node_id, title: title || '未题名小节', page, tasks: [] };
          ch.sections.push(sec);
        }
        const direct = entries
          .filter((e) => e.chapter_id === n.node_id)
          .map((e) => e.task_ref.object_id);
        ch.tasks.push(...direct);
        if (sec) sec.tasks.push(...direct);
      }
      visit(n.node_id, ch, sec);
    }
  }
  visit(null, null, null);
  return chapters;
}

async function bookPanelData(spaceId, read) {
  const path = '/api/m1/learning-spaces/' + spaceId;
  const [book, adoption, status] = await Promise.all([
    read(path + '/book'),
    read(path),
    read(path + '/goal'),
  ]);
  const { tree, extraction } = book,
    snapshot = adoption.snapshot;
  if (extraction.edition_id !== snapshot.extraction_id || extraction.tree_id !== tree.edition_id)
    throw new Error('教材版本和学习空间采用的版本不一致');
  const candidate = status.current;
  const current =
    candidate?.current_state_applied &&
    candidate.scope_id === spaceId &&
    sameRef(status.target_basis_ref, adoption.target_basis_ref) &&
    candidate.target_basis_ref === adoption.target_basis_ref.id
      ? candidate
      : null;
  const chapters = buildOutline(tree, extraction.entries);
  const nodes = new Map(tree.nodes.map((n) => [n.node_id, n]));
  const modelTasks = new Map();
  for (const t of extraction.teaching?.tasks ?? []) {
    const id = await publishedId(extraction.edition_id, 'task:' + t.key);
    const methods = new Map(
      await Promise.all(t.methods.map(async (m) => [await publishedId(id, m.key), m])),
    );
    modelTasks.set(id, { t, methods });
  }
  const failed = status.evaluation_processing === 'failed';
  const waiting = status.pending || status.evaluation_processing === 'pending';
  const latest = failed ? '评价未完成' : waiting ? '评价更新中' : '';
  const tasks = extraction.entries.map((entry) => {
    const uuid = entry.task_ref.object_id,
      model = modelTasks.get(uuid);
    const ch = chapters.find((c) => c.tasks.includes(uuid));
    const items = snapshot.items.filter((item) =>
      item.methods.some((m) => entry.method_refs.some((r) => sameMethod(r, m.method_ref))),
    );
    const decisions = new Map();
    for (const item of items) {
      const found = current?.result.items.find(
        (v) => v.item_id === item.item_id && sameClaim(v.claim_ref, item.claim_ref),
      );
      if (found) decisions.set(item.item_id, found);
    }
    const results = Array.from(decisions.values());
    const observed = results.some((v) =>
      v.methods.some((m) => m.aspects.some((a) => a.evidence_refs.length)),
    );
    let state = 'optional';
    if (items.length) {
      if (results.length === items.length && results.every((v) => v.attainment === 'met'))
        state = 'done';
      else if (results.some((v) => v.readiness === 'unprepared')) state = 'unready';
      else if (results.some((v) => v.attainment === 'needs_strengthening')) state = 'strengthen';
      else state = observed ? 'doing' : 'unknown';
    }
    return {
      uuid,
      id: model?.t.key ?? uuid,
      name: entry.name,
      state,
      chs: ch ? [ch.id] : [],
      section: ch?.sections.find((s) => s.id === entry.chapter_id),
      items,
      decisions,
      page: entry.source_nodes?.flatMap((id) => nodes.get(id)?.covered_page_ids ?? [])[0],
      summary: model?.t.description ?? '',
      expected_output: model?.t.expected_output ?? '',
      methods: entry.method_refs.map((r, i) => {
        const m = r.version === 1 ? model?.methods.get(r.object_id) : null;
        return {
          ref: r,
          name: entry.method_names[i],
          idea: m?.steps ?? '',
          when: m?.applicability ?? '',
          pre: entry.prerequisites
            .filter((p) => p.applies_to === 'all' || p.method_refs.some((v) => sameMethod(v, r)))
            .map((p) => p.task_ref),
        };
      }),
      ref: entry.task_ref,
    };
  });
  for (const c of chapters)
    for (const s of c.sections) s.tasks = s.tasks.map((id) => tasks.find((t) => t.uuid === id).id);
  const evidence = new Map();
  async function loadEvidence(item) {
    if (!current || evidence.has(item.item_id)) return;
    evidence.set(item.item_id, { state: 'loading', rows: [] });
    try {
      const rows = [];
      let cursor;
      do {
        const params = new URLSearchParams({
          view: 'target',
          result_id: current.goal_evaluation_id,
          item_id: item.item_id,
        });
        if (cursor) params.set('cursor', cursor);
        const page = await read('/api/m1/evaluation/spaces/' + spaceId + '/basis?' + params);
        if (page.view !== 'target' || page.basis_ref?.id !== current.goal_evaluation_id)
          throw new Error('评价依据版本不符');
        rows.push(...(page.items ?? []));
        cursor = page.next_cursor;
      } while (cursor);
      evidence.set(item.item_id, { state: 'loaded', rows });
    } catch {
      evidence.set(item.item_id, { state: 'failed', rows: [] });
    }
  }
  return {
    spaceId,
    book: snapshot.textbook_title,
    goal: snapshot.target_title,
    chapters,
    tasks,
    bookPages: tree.pages,
    latest,
    current,
    evidence,
    loadEvidence,
  };
}
