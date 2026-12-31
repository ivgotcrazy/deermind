import type { BookTypes, MapTask } from '../../../shared/book/editions';
import { resultFor, sameVersion } from './taskProgress';

export const labels = ['已评价', '已达标', '待加强', '暂无法判断', '未评价', '不适用'] as const;
export const axes = ['independent', 'understanding', 'transfer'] as const;
type Decision = BookTypes['ItemDecision'] | BookTypes['AspectDecision'];
function status(decision?: Decision, known = false) {
  if (!known) return 4;
  if (decision?.attainment === 'met') return 1;
  if (decision?.attainment === 'needs_strengthening') return 2;
  return 3;
}

// 任务身份取自采用快照，章节来自教材。一个任务可有多个出处。
export function goalProgress(
  items: BookTypes['GoalItem'][],
  evaluation?: BookTypes['GoalEvaluation'] | BookTypes['ItemDecision'][],
  entries: MapTask[] = [],
) {
  const seen = new Set<string>();
  return items.flatMap((item) => {
    if (!item.task_ref) return [];
    const ref = item.task_ref;
    const id = ref.object_id + ':' + ref.version;
    if (seen.has(id)) return [];
    seen.add(id);
    const result = resultFor(item, evaluation);
    const aspects = axes.flatMap((code) => {
      if (!item.aspects?.some((a) => a.aspect_ref.aspect_code === code)) return [];
      const decision = result?.aspects?.find((a) => a.aspect_code === code);
      const known = !!decision?.evidence_refs.length;
      return [
        {
          code,
          known,
          decision,
          state: status(decision, known),
          due: known && !!decision?.retest_due,
        },
      ];
    });
    const known = aspects.some((a) => a.known);
    const sources = entries.filter((e) => sameVersion(e.task_ref, ref));
    const state = status(result, known);
    return [
      {
        id,
        ref,
        item,
        known,
        aspects,
        result,
        state,
        label: labels[state],
        due: aspects.some((a) => a.due),
        chapters: [...new Set(sources.map((e) => e.chapter_id))],
        sources,
      },
    ];
  });
}
export type Ability = ReturnType<typeof goalProgress>[number];
export function counts(rows: Ability[], axis?: (typeof axes)[number]) {
  const values = [0, 0, 0, 0];
  for (const row of rows) {
    const state = axis ? row.aspects.find((a) => a.code === axis)?.state : row.state;
    if (state && state < 4) {
      values[0]!++;
      values[state]!++;
    }
  }
  return values;
}

export function progressChange(
  items: BookTypes['GoalItem'][],
  previous?: BookTypes['ItemDecision'][] | null,
) {
  if (!previous) return;
  if (previous.length && items.some((item) => item.task_ref && !resultFor(item, previous))) return;
  return counts(goalProgress(items, previous));
}
