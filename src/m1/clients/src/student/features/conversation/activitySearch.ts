/** 转换历史活动筛选条件，并将多页匹配结果及祖先合并为目录。 */
import type { components } from '../../../../../contracts/generated/http/schema';

export type HistoryFilters = {
  state: 'all' | Exclude<components['schemas']['RunState'], 'waiting_child'>;
  kind: 'all' | components['schemas']['ActivityType'];
  days: 'all' | 'today' | 'week' | 'month';
};
export const allActivities: HistoryFilters = { state: 'all', kind: 'all', days: 'all' };

/** 从浏览器本地零点计算含今天的日期范围，发送统一的 ISO 起点。 */
export function historyQuery(filters: HistoryFilters) {
  let since: string | undefined;
  if (filters.days !== 'all') {
    const start = new Date();
    start.setHours(0, 0, 0, 0);
    start.setDate(start.getDate() - { today: 0, week: 6, month: 29 }[filters.days]);
    since = start.toISOString();
  }
  return {
    state: filters.state === 'all' ? undefined : filters.state,
    activity_type: filters.kind === 'all' ? undefined : filters.kind,
    since,
  };
}

// 每一页都带完整祖先。合并后沿用目录的根倒序、子正序，跨页只显示一次父项。
export function searchTree(pages: components['schemas']['ActivitySearchPage'][]) {
  type Page = components['schemas']['ActivityPage'];
  const items = new Map<string, components['schemas']['ActivityView']>();
  const matches = new Set<string>();
  for (const page of pages) {
    for (const id of page.match_ids) matches.add(id);
    for (const item of page.items) items.set(item.activity_ref.activity_id, item);
  }
  const roots: Page = { items: [], next_cursor: null };
  const branches: Record<string, Page> = {};
  const sorted = [...items.values()].sort(
    (a, b) =>
      Date.parse(a.started_at) - Date.parse(b.started_at) ||
      a.activity_ref.activity_id.localeCompare(b.activity_ref.activity_id),
  );
  for (const item of sorted) {
    if (item.parent_id)
      (branches[item.parent_id] ??= { items: [], next_cursor: null }).items.push(item);
    else roots.items.push(item);
  }
  roots.items.reverse();
  return { roots, branches, matches };
}
