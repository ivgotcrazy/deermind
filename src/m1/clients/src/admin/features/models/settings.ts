/** 将当前分配和暂存分配分别解析到具体步骤，同值指定仍保留覆盖关系。 */
import type { components } from '../../../../../contracts/generated/http/schema';
export type View = components['schemas']['ModelView'];
export type Step = View['steps'][number];
export type Model = View['models'][string];
export type Provider = View['providers'][string];
export type Command = components['schemas']['ModelCommand'];
export type Assignment = View['assignments'];
export const power = { disabled: '关闭', provider_default: '供应商默认', high: '高' };
export function effective(step: Step, d: Assignment) {
  return d[step.key] ?? d[step.scene] ?? d.global ?? '';
}
export function source(step: Step, d: Assignment) {
  return d[step.key] ? '单独指定' : d[step.scene] ? '场景默认' : '全局默认';
}
export function scope(v: View, key: string) {
  if (key === 'global') return '全局默认';
  if (v.scenes[key]) return v.scenes[key] + ' · 场景默认';
  const step = v.steps.find((s) => s.key === key);
  return step ? v.scenes[step.scene] + ' · ' + step.label : '已移除的步骤';
}
export function diff(a: Assignment, b: Assignment) {
  return [...new Set([...Object.keys(a), ...Object.keys(b)])].filter((k) => a[k] !== b[k]);
}
export function impacted(v: View, a: Assignment, b: Assignment) {
  return v.steps.filter((s) => effective(s, a) !== effective(s, b));
}
export function blocked(v: View, d: Assignment) {
  for (const [key, id] of Object.entries(d)) {
    const m = v.models[id];
    if (!m?.enabled || !v.providers[m.provider]?.enabled) return '模型或供应商已停用';
    if (key !== 'global' && !v.scenes[key] && !v.steps.some((s) => s.key === key))
      return '业务步骤已变化';
  }
  const step = v.steps.find((s) => s.image && !v.models[effective(s, d)]?.image);
  return step ? step.label + '需要图片输入' : '';
}
