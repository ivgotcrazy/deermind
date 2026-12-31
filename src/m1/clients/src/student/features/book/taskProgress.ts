/** 把服务端目标结果映射到教材任务，通过方法版本和评价主张修订对应依据。 */
import type { BookTypes, MapTask } from '../../../shared/book/editions';

export const states = {
  all: '全部',
  met: '已达标',
  strengthen: '待加强',
  observed: '已有评价依据',
  unknown: '暂无达标结论',
  untested: '未测',
  unprepared: '评价条件未齐',
  optional: '可选学习',
} as const;
export type State = keyof typeof states;
export const aspectNames: Record<string, string> = {
  independent: '独立',
  understanding: '理解',
  transfer: '迁移',
  retention: '保持',
};
export function sameVersion(a: { object_id: string; version: number }, b: typeof a) {
  return a.object_id === b.object_id && a.version === b.version;
}
export function resultFor(
  item: BookTypes['GoalItem'],
  current?: BookTypes['GoalEvaluation'] | BookTypes['ItemDecision'][],
) {
  const results = Array.isArray(current) ? current : current?.result.items;
  return results?.find(
    (r) =>
      r.item_id === item.item_id &&
      r.claim_ref.claim_id === item.claim_ref.claim_id &&
      r.claim_ref.revision === item.claim_ref.revision,
  );
}
export function attainment(
  value?: BookTypes['AspectDecision'] | BookTypes['MethodDecision'] | BookTypes['ItemDecision'],
) {
  if (value?.readiness === 'unprepared') return states.unprepared;
  if (value?.attainment === 'met') return states.met;
  if (value?.attainment === 'needs_strengthening') return states.strengthen;
  if (value?.attainment === 'unknown' && 'evidence_refs' in value)
    return value.evidence_refs.length || value.reasons.includes('condition_unknown')
      ? '作答依据不足'
      : states.untested;
  return states.unknown;
}
/** 仅汇总对应方法版本的服务端结论。全部必需项达标才显示已达标，仅有证据的项目仍可显示“已有评价依据”。 */
export function taskProgress(
  task: MapTask,
  items: BookTypes['GoalItem'][],
  current?: BookTypes['GoalEvaluation'],
) {
  const required = items.filter((item) =>
    item.task_ref
      ? sameVersion(task.task_ref, item.task_ref)
      : (item.methods ?? []).some((m) =>
          task.method_refs.some((ref) => sameVersion(ref, m.method_ref)),
        ),
  );
  const results = required.map((item) => resultFor(item, current));
  let state: State = 'unknown';
  if (!required.length) state = 'optional';
  else if (results.every((v) => v?.attainment === 'met')) state = 'met';
  else if (results.some((v) => v?.readiness === 'unprepared')) state = 'unprepared';
  else if (results.some((v) => v?.attainment === 'needs_strengthening')) state = 'strengthen';
  else if (
    results.some(
      (v) =>
        v?.aspects?.some((a) => a.evidence_refs.length) ||
        v?.methods.some((m) => m.aspects.some((a) => a.evidence_refs.length)),
    )
  )
    state = 'observed';
  else if (results.every((v) => v?.attainment === 'unknown' && v.aspects?.length))
    state = 'untested';
  return { required, state };
}
