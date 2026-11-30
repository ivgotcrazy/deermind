/** 活动指引编辑与目标配置共用的活动类型、版本状态和显示名称。 */
import type { components } from '../../../../../contracts/generated/http/schema';
export const activities = [
  { id: 'explanation', name: '讲解' },
  { id: 'question', name: '答疑' },
  { id: 'detection', name: '检测' },
  { id: 'chat', name: '自由交谈' },
] as const;
export type Activity = (typeof activities)[number]['id'];
export type Choices = Partial<Record<Activity, string>>;
export type Guide = components['schemas']['ActivityGuide'];
export const statusNames = {
  draft: '草稿',
  published: '已发布',
  retired: '已停用',
  deleted: '已删除',
};
