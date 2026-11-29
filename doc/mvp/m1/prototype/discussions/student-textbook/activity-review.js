// 仅供本地原型。正式学生读口没有返回活动编号；这里用 Interaction 的 SubmissionFact 样例核对所属活动。
function mockSourceActivity(scope, summary, evidence) {
  const ids = new Set();
  for (const ref of evidence.source_refs) {
    if (ref.path !== '/answer' || !summary.source_event_refs.includes(ref.event_id)) continue;
    const submission = mockSubmissions.find(
      (s) =>
        s.scope_id === scope && s.event_ref === ref.event_id && s.submission_id === ref.record_id,
    );
    if (submission) ids.add(submission.activity_id);
  }
  return ids.size === 1 ? [...ids][0] : undefined;
}

async function activityReview(scope, read) {
  const path = '/api/m1/learning-spaces/' + scope + '/conversation?';
  async function pages(query) {
    const items = [];
    const params = new URLSearchParams(query);
    do {
      const result = await read(path + params);
      items.push(...result.items);
      if (!result.next_cursor) break;
      params.set('cursor', result.next_cursor);
    } while (true);
    return items;
  }
  const activities = new Map();
  async function collect(parent) {
    const children = await pages({
      view: 'activity_tree',
      ...(parent ? { activity_ref: parent } : {}),
    });
    for (const child of children) {
      const id = child.activity_ref.activity_id;
      activities.set(id, child);
      if (child.has_children) await collect(id);
    }
  }
  const [current] = await Promise.all([read(path + 'view=current'), collect(null)]);
  async function messages(activity) {
    const id = activity.activity_ref.activity_id;
    const rows = await pages({
      view: 'messages',
      activity_ref: id,
      anchor_message_id: activity.first_message_ref,
    });
    const first = rows.findIndex((m) => m.message_id === activity.first_message_ref);
    if (first < 0 || rows.some((m) => m.activity_ref?.activity_id !== id))
      throw new Error('无法定位活动的第一条消息');
    return rows.slice(first);
  }
  const details = new Map();
  async function loadDetail(summary) {
    const id = summary.evidence_ref.id;
    if (!details.has(id)) {
      const query = new URLSearchParams({ view: 'evidence', evidence_id: id });
      const response = await read('/api/m1/evaluation/spaces/' + scope + '/basis?' + query);
      const e = response.evidence;
      if (
        response.view !== 'evidence' ||
        !sameRef(response.basis_ref, summary.evidence_ref) ||
        e?.evidence_id !== id ||
        e.aspect_code !== summary.aspect_code
      )
        throw new Error('依据与所选评价方面不一致');
      const quotes = e.source_spans.filter(
        (s) =>
          s.ref.path === '/answer' &&
          summary.source_event_refs.includes(s.ref.event_id) &&
          e.source_refs.some(
            (r) =>
              r.event_id === s.ref.event_id &&
              r.record_id === s.ref.record_id &&
              r.path === s.ref.path,
          ),
      );
      const activity = activities.get(mockSourceActivity(scope, summary, e));
      details.set(id, { quotes, activity });
    }
    return details.get(id);
  }
  return { activities, current: current.current.current_activity, messages, details, loadDetail };
}
