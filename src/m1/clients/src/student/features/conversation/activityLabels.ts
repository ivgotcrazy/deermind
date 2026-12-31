/** 活动目录与对话路径共用的类型名称、时钟与相对日期文案。 */
import type { components } from '../../../../../contracts/generated/http/schema';

export const activityLabels: Record<components['schemas']['ActivityType'], string> = {
  explanation: '讲解',
  question_answer: '答疑',
  detection: '检测',
  free_chat: '自由交谈',
};

const day = new Intl.DateTimeFormat('zh-CN', { year: 'numeric', month: 'numeric', day: 'numeric' });
export const activityClock = new Intl.DateTimeFormat('zh-CN', {
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
});

export function activityDay(value: string) {
  const today = new Date();
  const yesterday = new Date(today);
  yesterday.setDate(today.getDate() - 1);
  const label = day.format(new Date(value));
  if (label === day.format(today)) return '今天';
  if (label === day.format(yesterday)) return '昨天';
  return label;
}

// 题库标题可能附带命题角色，学生看到的是题目主题。
export function studyTitle(title: string) {
  return title.replace(/\s*[（(](独立|理解|迁移|保持)(检测)?题[）)]\s*$/u, '').trim() || '学习题目';
}
