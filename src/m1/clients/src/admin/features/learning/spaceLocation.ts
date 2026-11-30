/** 在管理端地址片段中记录空间、事件和证据位置，供前进、后退或刷新时恢复。 */
export function spacePosition() {
  return new URLSearchParams(location.hash.split('?')[1] ?? '');
}
/** 合并当前片段参数，空值删除该项。默认替换位置，显式导航才增加历史条目。 */
export function rememberSpace(values: Record<string, string | undefined>, push = false) {
  const query = spacePosition();
  for (const [key, value] of Object.entries(values)) {
    if (value) query.set(key, value);
    else query.delete(key);
  }
  const url = '#spaces' + (query.size ? '?' + query : '');
  if (location.hash !== url) history[push ? 'pushState' : 'replaceState'](null, '', url);
}
export const eventNames: Record<string, string> = {
  LearningSpaceCreated: '建立学习空间',
  LearningSpaceEntered: '进入学习空间',
  LearningSpaceAdoptionChanged: '更新课程采用',
  LearningTargetApplied: '应用目标依据',
  GoalEvaluationCompleted: '完成目标计算',
  BeliefEvaluationCompleted: '更新掌握状态',
  AnswerSubmitted: '提交作答',
  TeachingOpportunityClosed: '结束教学机会',
  InteractionInputAccepted: '受理学习请求',
  InteractionInputCompleted: '完成学习请求',
  ChatMessageRecorded: '保存聊天消息',
  ActivityChanged: '活动变化',
  DetectionPlanPrepared: '准备检测题单',
  DetectionRoundStarted: '开始检测轮',
  DetectionRoundClosed: '结束检测轮',
  DomainTaskSupplyCompleted: '供题完成',
  DomainTaskSupplyPrepared: '核对供题材料',
  MessageAssigned: '消息归入活动',
  EvaluationInputPrepared: '准备评价材料',
  EvaluationInterpretationPrepared: '解释作答表现',
  TeachingOpportunityStarted: '开始教学机会',
  PresentationRecorded: '记录教学呈现',
  HelpHandled: '处理求助',
  TaskSupplyRequested: '请求供题',
  TaskUseCreated: '出题',
  AnswerFeedbackPrepared: '准备作答反馈',
};
export type AuditEvent = {
  event_id: string;
  event_type: string;
  scope_event_seq: number;
  occurred_at: string | null;
  recorded_at: string;
  activity_id?: string;
  producer: string;
  evidence_count: number;
};
