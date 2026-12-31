<script setup lang="ts">
// 协调当前学习对话、历史回看和教材阅读，按空间核对学习请求与活动状态。
import ScopePicker from '../features/conversation/ScopePicker.vue';
import DetectionReport from '../features/conversation/DetectionReport.vue';
import teacher from '../assets/teacher.svg';
import avatar from '../assets/avatar.svg';
import { suggestedText, type Quote, type Reference } from '../features/book/studyReference';
import { ArrowLeft, BookOpen, ClipboardCheck, PanelLeftOpen } from '@lucide/vue';
import { useEventListener } from '@vueuse/core';
import { computed, defineAsyncComponent, nextTick, onBeforeUnmount, ref, watch } from 'vue';
import type { components } from '../../../../contracts/generated/http/schema';
import { ApiError, get, post, postAccepted } from '../../shared/api/http';
import AdoptedChapter from '../../shared/content/AdoptedChapter.vue';
import BookReader from '../components/BookReader.vue';
import type { Realtime } from '../../shared/realtime/client';
import { Button } from '../components/ui/button';
import { useDetectionPage } from '../features/conversation/detectionPage';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../components/ui/dialog';
import DetectionPlanCard from '../features/conversation/DetectionPlanCard.vue';
import { confirmedAnswer } from '../../shared/questionResponses';
import QuestionCard from '../features/conversation/QuestionCard.vue';
import StudyComposer from '../features/conversation/StudyComposer.vue';
import StudentLearning from '../components/StudentLearning.vue';
import StudentMistakes from '../components/StudentMistakes.vue';
import StudentHome from '../components/StudentHome.vue';
import { aspectNames } from '../features/book/taskProgress';

import {
  activityClock,
  activityDay,
  activityLabels,
  studyTitle,
} from '../features/conversation/activityLabels';

const TutorText = defineAsyncComponent(() => import('../features/conversation/TutorText.vue'));

type Schema = components['schemas'];
const { opened, session, accountId, realtime } = defineProps<{
  opened: Schema['SpaceWorkspace'];
  session: Pick<Schema['SessionView'], 'session_id' | 'csrf_token'>;
  accountId: string;
  realtime: Pick<Realtime, 'watch'>;
  created: boolean;
  studentName: string;
}>();

// 仅保存界面偏好。空间切换时实例随 space_id 重建。
const key = `deermind:study-layout:${accountId}:${opened.space.space_id}`;
const mode = ref<'阅读' | '对照学习' | '对话'>('对照学习');
const ratio = ref(46);
const panes = ref<HTMLElement>();
function moveDivider(e: PointerEvent) {
  const rect = panes.value?.getBoundingClientRect();
  if (!rect || !(e.currentTarget as HTMLElement).hasPointerCapture(e.pointerId)) return;
  ratio.value = Math.min(60, Math.max(38, (100 * (e.clientX - rect.left)) / rect.width));
}
const showChat = computed(() => page.value === 'study' && mode.value !== '阅读');

function openPrinted(number: string) {
  if (reader.value?.openPrinted(number)) mode.value = '对照学习';
  else error.value = '暂时无法打开这一页，请在教材里选择页码。';
}
function locateReference(id: string) {
  if (reader.value?.locate(id)) mode.value = '对照学习';
  else error.value = '暂时无法定位引用，请在教材目录中查看。';
}
function quoteMaterial(content: Quote | { title: string; source: Schema['Ref'] }) {
  if (
    history.value ||
    pending.value ||
    saving.value ||
    active.value?.active_input_id ||
    detecting.value
  )
    return;
  const value: Quote =
    'source' in content
      ? { title: content.title, reference: { kind: 'material', source: content.source } }
      : content;
  error.value = '';
  if (value.intent) {
    const previous = draft.value.trim();
    if (
      previous &&
      (!quotedContent.value?.intent || suggestedText(quotedContent.value) !== previous)
    ) {
      error.value = '请先发送或清空输入框中的内容。';
      studyInput.value?.focus();
      return;
    }
    draft.value = suggestedText(value);
  }
  if (value.reference.kind !== 'page') reader.value?.clearHighlight();
  quotedContent.value = value;
  mode.value = '对照学习';
  page.value = 'study';
  nextTick(() => studyInput.value?.focus());
}
function cancelQuote() {
  if (quotedContent.value?.intent && draft.value === suggestedText(quotedContent.value))
    draft.value = '';
  clearQuote();
}
function clearQuote() {
  quotedContent.value = undefined;
  reader.value?.clearHighlight();
}
function referenceLabel(ref: Reference) {
  switch (ref.kind) {
    case 'page':
      return (
        '教材第 ' +
        (reader.value?.pageLabel(ref.page_id) || '—') +
        ' 页' +
        (ref.box ? ' · 框选内容' : '')
      );
    case 'ability':
      return (
        (opened.adoption.snapshot.items.find((i) => i.item_id === ref.item_id)?.title ?? '能力项') +
        (ref.aspect ? ' · ' + aspectNames[ref.aspect] : '')
      );
    case 'material':
      return '教材内容';
    case 'mistake':
      return '错题原题';
  }
}
async function inspectReference(value: Reference) {
  mode.value = '对照学习';
  if (!(await reader.value?.revisit(value)))
    error.value = '找不到当时引用的内容，可能已移出当前学习范围。';
}
const page = ref<'home' | 'study' | 'learning' | 'mistakes'>('home');
const visitedMistakes = ref(false);
const fromNotebook = ref(false);
const reader = ref<InstanceType<typeof BookReader>>();
const archiveVisited = ref(false);
const recordRequest = ref<{ day: string; teaching: boolean }>();
const archiveStat = ref<number>();
const backToRecords = ref(false);
watch(page, (value) => {
  if (value === 'learning') archiveVisited.value = true;
  else archiveStat.value = undefined;
});
function openArchive(stat: number) {
  archiveStat.value = stat;
  recordRequest.value = undefined;
  page.value = 'learning';
}
function homeRecords(day = '') {
  recordRequest.value = { day, teaching: !day };
  page.value = 'learning';
}
const homeDraft = ref('');
const evaluation = ref<Schema['GoalEvaluation']>();
async function openArea(
  area: 'history' | 'book' | 'study' | 'learning' | 'mistakes',
  task?: Schema['MapTask'],
) {
  if (area === 'history') {
    recordRequest.value = { day: '', teaching: false };
    page.value = 'learning';
    return;
  }
  if (area === 'mistakes') {
    if (!canReadMistakes.value) return;
    visitedMistakes.value = true;
    page.value = area;
    return;
  }
  page.value = area === 'learning' ? 'learning' : 'study';
  await nextTick();
  if (area === 'book') {
    mode.value = '阅读';
    reader.value?.read(task);
  } else if (area === 'learning') return;
  else {
    if (mode.value === '阅读') mode.value = '对照学习';
    if (history.value) await returnToCurrent();
    else await readLatest();
  }
}
async function openChallenge(id: string) {
  if (saving.value) return;
  try {
    await readCurrent();
    if (active.value?.current_activity?.activity_ref.activity_id === id) {
      await chooseRecord(active.value.current_activity, true);
      return;
    }
    const page = await get('/api/m1/learning-spaces/{scope_id}/activity-history', {
      ...options,
      query: { continuable: true, limit: 50 },
    });
    const row = page.items.find((a) => a.activity_ref.activity_id === id);
    if (row && page.continuable_ids.includes(id)) await chooseRecord(row, true);
    else {
      goalRefresh.value++;
      error.value = '挑战状态已变化，请查看学习记录。';
    }
  } catch (reason) {
    showError(reason);
  }
}
async function fromHome(text: string) {
  if (
    !active.value ||
    active.value.active_input_id ||
    saving.value ||
    pending.value ||
    !text.trim()
  )
    return;
  await send(text);
}
const draft = ref('');
const quotedContent = ref<Quote>();
watch(
  draft,
  () => {
    if (quotedContent.value?.intent)
      quotedContent.value = { ...quotedContent.value, intent: undefined };
  },
  { flush: 'sync' },
);
type PlanCommand = Schema['PrepareDetectionCommand'];
type Outgoing = Schema['LearningInputCommand'] | PlanCommand;
const pending = ref<Outgoing>();
const waitingForReceipt = ref(false);
const workNotice = ref('');
type WorkRequest = {
  requestId: string;
  action:
    'interaction.handle_input' | 'interaction.submit_answer' | 'interaction.prepare_detection';
};
const trackedWork = ref<WorkRequest>();
const retryChoice = ref<{ work: WorkRequest; execution: string; requestId: string }>();
const answers = ref<Record<string, Schema['AnswerPart'][]>>({});
// 刷新仅恢复同一标签页、同一学生与空间的未交题卡，服务端已提交的原答始终优先。
const answerKey = key + ':pending-answers';
const submissionKey = key + ':pending-submissions';
const retryAnswer = ref<Record<string, string>>({});
const answerRequests = ref<Record<string, Schema['AnswerCommand']>>({});
const draftId = (
  use: string,
  activity = active.value?.current_activity?.activity_ref.activity_id,
) => activity + ':' + use;
try {
  const queued = sessionStorage.getItem(submissionKey);
  if (queued) {
    const commands: Schema['AnswerCommand'][] = JSON.parse(queued);
    for (const command of commands) {
      const id = command.task_use_ref.id;
      answerRequests.value[id] = command;
      answers.value[draftId(id, command.activity_ref.activity_id)] = command.answer.parts;
    }
  }
  const saved = sessionStorage.getItem(answerKey);
  if (saved) {
    const data = JSON.parse(saved);
    if (data && typeof data === 'object' && !Array.isArray(data))
      answers.value = {
        ...Object.fromEntries(
          Object.entries(data).filter(
            (entry): entry is [string, Schema['AnswerPart'][]] =>
              Array.isArray(entry[1]) &&
              entry[1].every(
                (part) => typeof part?.unit_key === 'string' && Array.isArray(part.responses),
              ),
          ),
        ),
        ...answers.value,
      };
  }
} catch {
  /* 存储不可用时保留本页作答。 */
}
watch(
  answers,
  (rows) => {
    try {
      if (Object.keys(rows).length) sessionStorage.setItem(answerKey, JSON.stringify(rows));
      else sessionStorage.removeItem(answerKey);
    } catch {
      /* 草稿容量不影响正常提交。 */
    }
  },
  { deep: true },
);
// 请求发出前保存原始 ID、摘要和作答。刷新后只查原收据，重发须由学生确认。
watch(
  answerRequests,
  (requests) => {
    try {
      const commands = Object.values(requests);
      if (commands.length) sessionStorage.setItem(submissionKey, JSON.stringify(commands));
      else sessionStorage.removeItem(submissionKey);
    } catch {
      /* 禁用存储时仍可在本页按原 ID 重试。 */
    }
  },
  { deep: true, flush: 'sync' },
);
let draftKey = '';
const pendingKey = `${key}:pending`;
try {
  const savedRequest = sessionStorage.getItem(pendingKey);
  if (savedRequest) pending.value = JSON.parse(savedRequest) as Outgoing;
} catch {
  // 浏览器禁用存储时仍可调整本页布局。
}

const controller = new AbortController();
let turnCheck: AbortController | undefined;
const goalRefresh = ref(0);
const retest = ref<Schema['RetestSuggestion']>();
function offerRetest(suggestion: Schema['RetestSuggestion'] | null | undefined) {
  retest.value = suggestion ?? undefined;
}
async function deferRetest() {
  const reminder = retest.value,
    day = reader.value?.goal?.learning_day;
  if (!reminder || !day || saving.value) return;
  saving.value = true;
  try {
    await post(
      '/api/m1/learning-spaces/{space_id}/retest-deferrals',
      { day, reminder_id: reminder.request_id, request_id: reminder.request_id },
      { session, params: { space_id: opened.space.space_id } },
    );
    retest.value = undefined;
  } catch (reason) {
    showError(reason);
  } finally {
    goalRefresh.value++;
    saving.value = false;
  }
}
useEventListener(document, 'visibilitychange', () => {
  if (!document.hidden) goalRefresh.value++;
});
const goalClock = window.setInterval(() => {
  if (!document.hidden) goalRefresh.value++;
}, 600000);
onBeforeUnmount(() => window.clearInterval(goalClock));
const unsubscribe = realtime.watch(
  { kind: 'learning_space', id: opened.space.space_id },
  ['conversation', 'activity_tree', 'goal'],
  async ({ current, views }) => {
    if (current() && views.includes('goal')) goalRefresh.value++;
    if (!current() || controller.signal.aborted || saving.value) return;
    await checkTurn();
  },
);
const timer = window.setInterval(() => {
  if (!saving.value && (pending.value || trackedWork.value || active.value?.active_input_id))
    void checkTurn();
}, 2000);
onBeforeUnmount(() => {
  controller.abort();
  turnCheck?.abort();
  unsubscribe();
  window.clearInterval(timer);
});
const active = ref<Schema['CurrentConversation']>();
const messages = ref<Schema['MessageView'][]>();
watch(messages, (rows) => {
  if (!Object.keys(answerRequests.value).length) return;
  for (const message of rows ?? []) {
    for (const p of message.parts) {
      if (p.type !== 'question' || !p.submitted_answers?.length) continue;
      delete retryAnswer.value[p.task_use_ref.id];
      delete answerRequests.value[p.task_use_ref.id];
      delete answers.value[draftId(p.task_use_ref.id, message.activity_ref?.activity_id)];
    }
  }
});
// 判题完成会更新原卡，不增加消息序号。只补读当前页待反馈记录，避免重复滚动或打断输入。
function needsFeedback(m: Schema['MessageView']) {
  return (
    m.detection_results?.some((r) => r.status === 'pending') ||
    m.parts.some(
      (p) =>
        p.type === 'question' &&
        p.purpose === 'detection' &&
        p.card &&
        p.submitted_answers?.some((a) =>
          a.grading_state
            ? a.grading_state === 'pending'
            : (a.unit_results?.length ?? 0) < (p.card?.questions.length ?? 0),
        ),
    )
  );
}
let readingFeedback = false;
async function refreshFeedback() {
  const first = messages.value?.find(needsFeedback);
  if (!first || readingFeedback || saving.value || detecting.value || controller.signal.aborted)
    return;
  const revision = navigation;
  readingFeedback = true;
  try {
    const result = await get(conversation, {
      ...options,
      query: {
        view: 'messages',
        after_seq: Math.max(0, first.message_seq - 1),
        activity_ref:
          history.value?.activity_ref.activity_id ?? active.value?.current_activity?.root_id,
      },
    });
    if (revision !== navigation || !('last_seq' in result) || controller.signal.aborted) return;
    const fresh = new Map(result.items.map((m) => [m.message_id, m]));
    messages.value = messages.value?.map((m) =>
      needsFeedback(m) ? (fresh.get(m.message_id) ?? m) : m,
    );
  } catch {
    /* 已交作答不重发。保留原卡，稍后再查反馈。 */
  } finally {
    readingFeedback = false;
  }
}
const feedbackTimer = window.setInterval(() => {
  if (page.value === 'study' && document.visibilityState === 'visible') void refreshFeedback();
}, 5000);
onBeforeUnmount(() => window.clearInterval(feedbackTimer));
const chatContent = ref<HTMLElement>();
const studyInput = ref<InstanceType<typeof StudyComposer>>();
const history = ref<Schema['ActivityView']>();

let liveReadingOffset: number | undefined;
const loadingHistory = ref(false);
const historyCursor = ref<string>();
const historyAnchor = ref<string>();
const selectedMessage = computed(
  () => history.value && (historyAnchor.value ?? history.value.first_message_ref),
);
const displayActivity = computed(() => active.value?.current_activity);

const pathLabels = computed(
  () => active.value?.path.map((item) => activityLabels[item.type]).join(' / ') || '学习对话',
);
const completedDisplay = computed(() => {
  const activity = history.value ?? displayActivity.value;
  if (activity?.run_state !== 'completed') return '';
  return `${activityDay(activity.started_at)} ${activityClock.format(new Date(activity.started_at))} · 已完成的${activityLabels[activity.type]}`;
});
const studyTopics = computed(() =>
  opened.study_methods?.length
    ? opened.study_methods
    : (opened.adoption.snapshot.items ?? []).map((item) => item.title),
);
const startPrompt = computed(() =>
  opened.study_methods?.length &&
  opened.adoption.snapshot.items.some((item) => item.method_mode === 'each')
    ? '目标要求分别掌握所选方法。想先学哪一种？'
    : '可以从这里开始，也可以直接提问。',
);
const error = ref('');
const saving = ref(false);
watch(
  saving,
  (writing) => {
    if (writing) turnCheck?.abort();
  },
  { flush: 'sync' },
);
let stopCommand: Schema['StopReply'] | undefined;
let roundRequest: Schema['OpenDetectionRound'] | undefined;
let navigation = 0;
const studyPage = useDetectionPage(key, opened.space.space_id, session);
const occupied = ref(false);
const detecting = computed(() => active.value?.current_activity?.type === 'detection');
// 备卷和检测期间销毁个人题面，其他窗口收到活动变更时同样生效。
const canReadMistakes = computed(
  () =>
    !!active.value &&
    !occupied.value &&
    !detecting.value &&
    !active.value.active_input_id &&
    !active.value.prepared_plan &&
    !pending.value &&
    !saving.value,
);
watch(canReadMistakes, (allowed) => {
  if (!allowed && page.value === 'mistakes') page.value = 'home';
});
function mistakesBusy() {
  page.value = 'home';
  visitedMistakes.value = false;
  void refresh();
}
defineExpose({
  page,
  openArea,
  canReadMistakes,
  showHome: () => {
    page.value = 'home';
  },
});
const quizCommand = ref<'interrupt_detection' | 'skip_question'>();
const quizHelp = ref(false);
const retiredUse = ref<string>();
const quizRetired = computed(
  () => !!retiredUse.value && retiredUse.value === quizCard.value?.task_use_ref.id,
);
const quizLocked = computed(
  () =>
    saving.value ||
    !!active.value?.active_input_id ||
    !!(quizCard.value && answerRequests.value[quizCard.value.task_use_ref.id]),
);

watch(
  () => active.value?.current_round?.task_use_ref.id,
  () => {
    quizHelp.value = false;
    quizCommand.value = undefined;
  },
);
const quizNotice = computed(() => {
  const latest = messages.value?.at(-1);
  const receipt = latest?.parts.find(
    (part) =>
      part.type === 'activity_notice' || (part.type === 'text' && latest.role !== 'student'),
  );
  return receipt && 'text' in receipt ? receipt.text : '本题已结束，可以继续下一题。';
});
const quizCard = computed(() => {
  const use = active.value?.current_round?.task_use_ref.id;
  return messages.value
    ?.flatMap((m) => m.parts)
    .find(
      (part): part is Schema['StudentQuestionPart'] =>
        part.type === 'question' && part.task_use_ref.id === use,
    );
});
// 练习判题同时补写原卡和老师消息。仅合并紧邻题卡、逐字相同且没有额外内容的消息。
function repeatsCardFeedback(message: Schema['MessageView'], index: number) {
  const text = message.parts[0];
  if (
    message.role !== 'assistant' ||
    message.parts.length !== 1 ||
    text?.type !== 'text' ||
    text.textbook_node_id ||
    text.textbook_pages?.length
  )
    return false;
  const previous = messages.value?.[index - 1];
  if (!previous || previous.activity_ref?.activity_id !== message.activity_ref?.activity_id)
    return false;
  return previous.parts.some((part) => {
    if (part.type !== 'question' || part.purpose !== 'practice') return false;
    const results = part.submitted_answers?.at(-1)?.unit_results;
    if (!results?.length || results.length !== part.card?.questions.length) return false;
    const lines = results.map((r, i) => {
      const label = results.length > 1 ? '第 ' + (i + 1) + ' 问：' : '';
      const missing =
        r.missing_keys.length && r.status !== 'unanswered'
          ? '还有 ' + r.missing_keys.length + ' 项未答。'
          : '';
      return label + r.reason + missing;
    });
    return lines.join('\n\n') === text.text;
  });
}
// 服务端用实际出示标识关联原题，分页缺失时保留逐问结论。
const notebook = ref<InstanceType<typeof StudentMistakes>>();
async function viewMistake(entry: string) {
  if (!canReadMistakes.value) return;
  await openArea('mistakes');
  await nextTick();
  notebook.value?.viewEntry(entry);
}
const reportQuestions = computed(() =>
  (messages.value ?? []).flatMap((m) =>
    m.parts.flatMap((t) => (t.type === 'question' && t.purpose === 'detection' ? [t] : [])),
  ),
);
async function confirmQuiz() {
  const action = quizCommand.value,
    activity = active.value?.current_activity;
  if (!action || !activity || quizLocked.value) return;
  quizCommand.value = undefined;
  const leave = occupied.value && action === 'interrupt_detection';
  const use = quizCard.value?.task_use_ref.id;
  const draft = use ? draftId(use) : null;
  await control(activity, action);
  if (leave && !detecting.value && !error.value) page.value = 'home';
  if (draft && active.value?.current_round?.task_use_ref.id !== use) delete answers.value[draft];
}
const showScope = ref(false);
const adjusting = ref(false);
function pickScope(adjust: boolean) {
  adjusting.value = adjust;
  showScope.value = true;
}
function requestScope(title: string, scope?: Pick<PlanCommand, 'chapter_ids' | 'goal_item_ids'>) {
  if (scope) {
    void send(undefined, undefined, {
      ...scope,
      purpose: 'test',
      request_id: crypto.randomUUID(),
      target_basis_id: opened.adoption.target_basis_ref.id,
      expected_path_revision: active.value?.latest_message_seq ?? 0,
      message: title.length < 450 ? '请准备「' + title + '」的检测。' : '请按所选能力准备检测。',
    });
  } else if (adjusting.value) void quick('请把检测范围调整为「' + title + '」，重新准备题单。');
  else void fromHome('我想测一测「' + title + '」，请帮我确认这次检测的范围。');
}
async function quick(text: string) {
  if (
    history.value ||
    pending.value ||
    saving.value ||
    active.value?.active_input_id ||
    detecting.value
  )
    return;
  if (draft.value.trim() || quotedContent.value) {
    studyInput.value?.focus();
    return;
  }
  draft.value = text;
  await send();
}
const readyForReply = computed(
  () =>
    !history.value &&
    !saving.value &&
    !pending.value &&
    !active.value?.active_input_id &&
    !detecting.value &&
    !draft.value.trim() &&
    !quotedContent.value,
);

const options = {
  headers: studyPage.headers,
  params: { scope_id: opened.space.space_id },
  session,
  signal: controller.signal,
};
const conversation = '/api/m1/learning-spaces/{scope_id}/conversation';
const reports = new Map<string, Schema['PresentationCommand']>();
const reported = new Set<string>();
let presentationObserver: IntersectionObserver | undefined;

// 呈现报告独立发送，刷新或重新连接不阻塞聊天。
function watchPresentations(items: Schema['MessageView'][], surface: 'chat' | 'history') {
  presentationObserver?.disconnect();
  if (!showChat.value || !chatContent.value || !('IntersectionObserver' in window)) return;
  const visible = new Map<string, Schema['MessageView']>();
  presentationObserver = new IntersectionObserver(
    (changes, observer) => {
      for (const change of changes) {
        const message = visible.get(change.target.id);
        if (!message || !change.isIntersecting || document.visibilityState !== 'visible') continue;
        observer.unobserve(change.target);
        const key = surface + ':' + message.message_id;
        if (reported.has(key)) continue;
        const resource = { owner: 'interaction', type: 'message', id: message.message_id };
        const report = reports.get(key) ?? {
          presentation_id: crypto.randomUUID(),
          surface,
          resource_ref: resource,
          content_part_refs: message.parts.map((_, index) => ({
            ...resource,
            path: '/parts/' + index,
          })),
          client_reported_at: new Date().toISOString(),
        };
        reports.set(key, report);
        reported.add(key);
        void post('/api/m1/learning-spaces/{scope_id}/presentations', report, options).catch(() => {
          reported.delete(key);
        });
      }
    },
    { root: chatContent.value },
  );
  for (const message of items) {
    if (message.role === 'student' || !message.parts.length) continue;
    const element = document.getElementById('study-message-' + message.message_id);
    if (!element) continue;
    visible.set(element.id, message);
    presentationObserver.observe(element);
  }
}

watch(showChat, async (visible) => {
  await nextTick();
  if (visible && messages.value) {
    watchPresentations(messages.value, selectedMessage.value ? 'history' : 'chat');
  } else {
    presentationObserver?.disconnect();
  }
});
onBeforeUnmount(() => presentationObserver?.disconnect());

watch(
  () =>
    active.value?.current_activity?.activity_ref.activity_id ??
    (active.value ? 'start' : undefined),
  (id) => {
    if (!id) return;
    draftKey = key + ':draft:' + id;
    clearQuote();
    try {
      draft.value = sessionStorage.getItem(draftKey) ?? '';
    } catch {
      draft.value = '';
    }
  },
  { flush: 'sync' },
);
watch(
  draft,
  (text) => {
    try {
      if (!draftKey) return;
      if (text) sessionStorage.setItem(draftKey, text);
      else sessionStorage.removeItem(draftKey);
    } catch {
      // 页内仍保留输入。
    }
  },
  { flush: 'sync' },
);

function persistPending(value?: Outgoing) {
  pending.value = value;
  try {
    if (value) sessionStorage.setItem(pendingKey, JSON.stringify(value));
    else sessionStorage.removeItem(pendingKey);
  } catch {
    // 无法跨刷新恢复时，仍可在本页补读。
  }
}

function showError(reason: unknown) {
  if (!controller.signal.aborted)
    error.value = reason instanceof ApiError ? reason.message : '暂时无法读取对话，请重试。';
}

// 消息序号按空间分配。只记住各活动最近一屏的起点，重读时仍以服务端内容为准。
const recentStarts = new Map<string, number>();

function appendRecent(rows: Schema['MessageView'][], message: Schema['MessageView']) {
  const last = rows.at(-1);
  const notice = message.parts[0];
  if (
    last?.role === 'system' &&
    message.role === 'system' &&
    last.activity_ref?.activity_id === message.activity_ref?.activity_id &&
    last.parts.length === 1 &&
    message.parts.length === 1 &&
    notice?.type === 'activity_notice' &&
    last.parts[0]?.type === 'activity_notice' &&
    last.parts[0].text === notice.text
  )
    rows.pop();
  rows.push(message);
}

async function readMessages(
  viewed?: Schema['ActivityView'],
  cursor?: string,
  signal = controller.signal,
) {
  const request = ++navigation;
  const activity = viewed?.activity_ref.activity_id ?? active.value?.current_activity?.root_id;
  const rows: Schema['MessageView'][] = [];
  let next = cursor;
  do {
    const result = await get(conversation, {
      ...options,
      signal,
      query: {
        view: 'messages',
        after_seq: !viewed && activity && !next ? recentStarts.get(activity) : undefined,
        anchor_message_id: viewed ? historyAnchor.value : undefined,
        activity_ref: activity,
        cursor: next,
        limit: viewed ? 50 : 100,
      },
    });
    if (signal.aborted || request !== navigation) return;
    if (!('last_seq' in result)) throw new Error('聊天记录返回格式不正确。');
    next = result.next_cursor ?? undefined;
    if (viewed) {
      // 回看保留每一条原始消息及其定位标识，按需翻页。
      rows.push(...result.items);
      break;
    }
    for (const message of result.items) appendRecent(rows, message);
    if (rows.length > 50) rows.splice(0, rows.length - 50);
  } while (next);

  if (!viewed && activity && rows[0])
    recentStarts.set(activity, Math.max(0, rows[0].message_seq - 1));
  messages.value = cursor ? [...(messages.value ?? []), ...rows] : rows;
  loadingHistory.value = false;
  historyCursor.value = next;
  await nextTick();
  if (signal.aborted || request !== navigation) return;
  if (chatContent.value && !cursor) {
    chatContent.value.scrollTop = viewed ? 0 : chatContent.value.scrollHeight;
    if (viewed && historyAnchor.value) {
      document
        .getElementById('study-message-' + historyAnchor.value)
        ?.scrollIntoView({ block: 'start' });
    }
  }
  watchPresentations(messages.value, viewed ? 'history' : 'chat');
}

async function chooseRecord(item: Schema['ActivityView'], resume: boolean, anchor?: string) {
  backToRecords.value = page.value === 'learning' && !resume && !anchor;
  page.value = 'study';
  mode.value = '对话';
  await nextTick();
  if (!resume) {
    await locate(item, anchor);
    return;
  }
  if (item.activity_ref.activity_id === active.value?.current_activity?.activity_ref.activity_id) {
    history.value = undefined;
    messages.value = undefined;
    await refresh();
    return;
  }
  await control(item, 'resume');
}
async function control(item: Schema['ActivityView'], action: Schema['ActivityCommand']['action']) {
  if (!active.value || saving.value || pending.value || active.value.active_input_id) return;
  saving.value = true;
  try {
    const result = await post(
      '/api/m1/learning-spaces/{scope_id}/activity-actions',
      {
        request_id: crypto.randomUUID(),
        activity_ref: item.activity_ref,
        expected_activity_revision: item.activity_ref.revision,
        expected_path_revision: active.value.latest_message_seq,
        action,
      },
      options,
    );
    history.value = undefined;
    updateCurrent(result.result.current);
    await refresh();
  } catch (reason) {
    await refresh();
    showError(reason);
  } finally {
    saving.value = false;
  }
}
async function locate(activity: Schema['ActivityView'], anchor?: string) {
  mode.value = '对话';
  const previous = history.value;
  const previousAnchor = historyAnchor.value;
  historyAnchor.value = anchor;

  const pane = chatContent.value;
  // 只在离开实时对话时记位置，回看其他活动时继续保留最初的返回点。
  if (!previous && pane?.clientHeight)
    liveReadingOffset =
      pane.scrollHeight - pane.scrollTop - pane.clientHeight > 2 ? pane.scrollTop : undefined;

  history.value = activity;
  const previousMessages = messages.value;
  messages.value = undefined;
  loadingHistory.value = true;
  try {
    await readMessages(activity);
  } catch (reason) {
    if (history.value?.activity_ref.activity_id === activity.activity_ref.activity_id) {
      history.value = previous;
      historyAnchor.value = previousAnchor;
      messages.value = previousMessages;
      loadingHistory.value = false;
      showError(reason);
    }
  }
}

async function readHistoryPage() {
  if (!history.value || !historyCursor.value) return;
  try {
    await readMessages(history.value, historyCursor.value);
  } catch (reason) {
    showError(reason);
  }
}

function readLatest(signal = controller.signal) {
  if (occupied.value) return Promise.resolve();
  return readMessages(undefined, undefined, signal);
}

async function returnToCurrent() {
  const previous = history.value;
  history.value = undefined;
  try {
    await readLatest();
    if (!history.value && previous && chatContent.value && liveReadingOffset !== undefined)
      chatContent.value.scrollTop = liveReadingOffset;
    liveReadingOffset = undefined;
  } catch (reason) {
    history.value = previous;
    showError(reason);
  }
}

async function refresh() {
  error.value = '';
  try {
    await readCurrent();
    if (!history.value) await readLatest();
  } catch (reason) {
    showError(reason);
  }
}

async function readCurrent(signal = controller.signal) {
  await studyPage.ready;
  const result = await get(conversation, { ...options, signal, query: { view: 'current' } });
  if (signal.aborted) return;
  if (!('current' in result)) throw new Error('当前活动返回格式不正确。');
  occupied.value = !!result.occupied;
  if (occupied.value) messages.value = undefined;
  updateCurrent(result.current);
  const retryable = result.retryable_work;
  if (!retryable) {
    retryChoice.value = undefined;
  } else if (retryChoice.value?.execution !== retryable.execution_ref) {
    retryChoice.value = {
      work: { requestId: retryable.request_id, action: retryable.action },
      execution: retryable.execution_ref,
      requestId: crypto.randomUUID(),
    };
  }
}

function updateCurrent(current: Schema['CurrentConversation']) {
  if (
    !history.value &&
    current.current_activity?.root_id !== active.value?.current_activity?.root_id
  ) {
    navigation++;
    messages.value = undefined;
  }
  const wasDetecting = detecting.value;
  active.value = current;
  studyPage.remember(detecting.value && !occupied.value);
  if (detecting.value || wasDetecting) {
    history.value = undefined;
    page.value = 'study';
    mode.value = '对话';
  }
}

function confirmAccepted(sent: Outgoing) {
  waitingForReceipt.value = false;
  if (!('input' in sent)) {
    const ref = quotedContent.value?.reference;
    if (
      ref?.kind === 'ability' &&
      ref.item_id === sent.goal_item_id &&
      draft.value === sent.message
    ) {
      draft.value = '';
      clearQuote();
    }
    return;
  }
  if (sent.entry === 'home' && sent.reference?.kind === 'mistake') return;
  if (sent.entry === 'home' && !sent.reference) {
    if (homeDraft.value === sent.input.text) homeDraft.value = '';
    if (homeTextRequest === sent.request_id || sent.mistake) return;
  }
  if (
    (sent.activity_ref?.activity_id ?? null) ===
      (active.value?.current_activity?.activity_ref.activity_id ?? null) &&
    draft.value === sent.input.text
  )
    draft.value = '';
  if (
    sent.reference &&
    JSON.stringify(quotedContent.value?.reference) === JSON.stringify(sent.reference)
  )
    clearQuote();
}

async function readWork(work: WorkRequest, signal: AbortSignal) {
  return get('/api/m1/requests/receipt', {
    session,
    signal,
    query: {
      action: work.action,
      resource_kind: 'learning_space',
      resource_id: opened.space.space_id,
      request_id: work.requestId,
    },
  });
}

async function retryLast() {
  const choice = retryChoice.value;
  if (!choice || saving.value || active.value?.active_input_id) return;
  saving.value = true;
  try {
    await postAccepted(
      '/api/m1/learning-spaces/{scope_id}/input-retries',
      {
        request_id: choice.requestId,
        execution_ref: choice.execution,
      },
      options,
    );
    trackedWork.value = choice.work;
    retryChoice.value = undefined;
    workNotice.value = '正在重试原请求。';
    await refresh();
  } catch (reason) {
    showError(reason);
  } finally {
    saving.value = false;
  }
}

// 先核对输入和执行收据，再读取当前活动。回看期间只更新活动信息，保留历史消息位置。
async function checkTurn() {
  if (saving.value || turnCheck || controller.signal.aborted) return;
  const check = new AbortController();
  turnCheck = check;
  const { signal } = check;
  try {
    const sent = pending.value;
    if (sent) {
      const work: WorkRequest = {
        requestId: sent.request_id,
        action: 'input' in sent ? 'interaction.handle_input' : 'interaction.prepare_detection',
      };
      const receipt = await readWork(work, signal);
      if (signal.aborted) return;
      if (receipt.receipt_state === 'rejected') {
        persistPending();
        waitingForReceipt.value = false;
        error.value = receipt.error?.message || '请求未成功，请重新核对。';
      } else if (receipt.receipt_state === 'not_found') {
        waitingForReceipt.value = true;
      } else {
        confirmAccepted(sent);
        if (receipt.receipt_state === 'completed') {
          persistPending();
          workNotice.value = receipt.business_state === 'cancelled' ? '已停止本次回复。' : '';
        }
      }
    }
    const tracked = trackedWork.value;
    if (tracked) {
      const receipt = await readWork(tracked, signal);
      if (signal.aborted) return;
      if (receipt.receipt_state === 'completed') {
        trackedWork.value = undefined;
        workNotice.value = '';
      }
    }
    const previous = active.value;
    await readCurrent(signal);
    if (signal.aborted) return;
    if (
      previous?.active_input_id &&
      !active.value?.active_input_id &&
      workNotice.value === '作答已提交，正在生成反馈。'
    ) {
      workNotice.value = '作答已保存。';
    }
    if (
      !signal.aborted &&
      !history.value &&
      (messages.value?.at(-1)?.message_seq ?? -1) < (active.value?.latest_message_seq ?? 0)
    ) {
      await readLatest(signal);
    }
  } catch {
    // 查询失败时不推断已受理、失败或完成，下一次继续补查。
  } finally {
    turnCheck = undefined;
  }
}

async function studyMistake(text: string, mistake: Schema['MistakeAction']) {
  if (page.value !== 'mistakes' || !canReadMistakes.value) return;
  page.value = 'study';
  mode.value = '对话';
  history.value = undefined;
  historyAnchor.value = undefined;
  fromNotebook.value = true;
  const { action, ...identity } = mistake;
  await send(text, {
    title: '错题原题',
    reference: { kind: 'mistake', ...identity },
    intent: action,
  });
}

let homeTextRequest = '';
async function send(homeText?: string, notebookQuote?: Quote, plan?: PlanCommand) {
  if ((!homeText && history.value) || saving.value || active.value?.active_input_id) return;
  const original = pending.value;
  if (!original && !plan && !homeText && !draft.value.trim()) return;
  const current = homeText ? undefined : active.value?.current_activity;
  const quote = homeText ? notebookQuote : quotedContent.value;
  const reading = quote?.reference.kind === 'page' || quote?.reference.kind === 'material';
  if (
    !original &&
    !plan &&
    quote?.reference.kind === 'ability' &&
    (quote.intent === 'detect' || quote.intent === 'retest')
  ) {
    const ref = quote.reference;
    const due = reader.value?.goal?.due_retests?.find(
      (r) => r.goal_item_id === ref.item_id && r.aspect_code === ref.aspect,
    );
    if (quote.intent === 'retest' && !due) {
      error.value = '复测内容已变化，请重新查看这项能力。';
      goalRefresh.value++;
      return;
    }
    plan = {
      request_id: quote.intent === 'retest' ? due!.request_id : crypto.randomUUID(),
      purpose: quote.intent === 'retest' ? 'retest' : 'test',
      message: draft.value,
      target_basis_id: opened.adoption.target_basis_ref.id,
      goal_item_id: ref.item_id,
      aspect_code: ref.aspect,
      expected_path_revision: active.value?.latest_message_seq ?? 0,
    };
  }
  const sent: Outgoing = original ??
    plan ?? {
      request_id: crypto.randomUUID(),
      entry: current ? 'activity' : reading ? 'reading' : 'home',
      intent: quote?.intent,
      reference: quote?.reference,
      expected_path_revision: active.value?.latest_message_seq ?? 0,
      activity_ref: current?.activity_ref,
      input: {
        text: homeText ?? draft.value,
        attachment_refs: [],
        explicit_refs: [],
      },
    };
  if (homeText) homeTextRequest = sent.request_id;
  if ('entry' in sent && sent.entry === 'home')
    fromNotebook.value = sent.reference?.kind === 'mistake';
  persistPending(sent);
  retryChoice.value = undefined;
  error.value = '';
  workNotice.value = '';
  saving.value = true;
  try {
    if ('input' in sent)
      await postAccepted('/api/m1/learning-spaces/{scope_id}/inputs', sent, options);
    else await postAccepted('/api/m1/learning-spaces/{scope_id}/detection-plans', sent, options);
    confirmAccepted(sent);
    if (homeText) mode.value = '对话';
    page.value = 'study';
    history.value = undefined;
    await refresh();
  } catch (reason) {
    if (reason instanceof ApiError && reason.status < 500 && reason.status !== 408) {
      persistPending();
      waitingForReceipt.value = false;
      showError(reason);
    } else {
      waitingForReceipt.value = true;
      page.value = 'study';
    }
  } finally {
    saving.value = false;
  }
  if (pending.value) void checkTurn();
}

async function answer(part: Schema['StudentQuestionPart']) {
  const identity = part.task_use_ref.id;
  if (identity === retiredUse.value) return;
  const activity = active.value?.current_activity;
  const parts = answers.value[draftId(identity)];
  if (!activity || !parts?.length || saving.value || active.value?.active_input_id) return;
  const round = part.purpose === 'detection' ? active.value?.current_round : null;
  if (
    part.purpose === 'detection' &&
    (!round || round.state !== 'open' || round.task_use_ref.id !== identity)
  )
    return;
  saving.value = true;
  error.value = '';
  let posting = false;
  async function handleRoundRejection(code?: string | null) {
    if (!round) return false;
    if (code === 'item_retired') {
      retiredUse.value = identity;
      return true;
    }
    if (code !== 'revision_conflict') return false;
    // 中断或其他窗口的操作可能已结束本轮，先核对当前题再决定能否重新提交。
    await refresh();
    if (error.value || controller.signal.aborted) return true;
    const latest = active.value?.current_round;
    if (latest?.state === 'open' && latest.task_use_ref.id === identity) return false;
    workNotice.value = '检测状态已更新，本次提交未被接收。';
    return true;
  }
  try {
    const cached = answerRequests.value[identity];
    const command = cached ?? {
      request_id: crypto.randomUUID(),
      submission_id: crypto.randomUUID(),
      task_use_ref: part.task_use_ref,
      activity_ref: activity.activity_ref,
      expected_path_revision: active.value!.latest_message_seq,
      round_ref: round?.round_ref ?? null,
      expected_round_revision: round?.round_ref.revision ?? null,
      answer: await confirmedAnswer(part.task_use_ref, parts),
    };
    const work: WorkRequest = {
      requestId: command.request_id,
      action: 'interaction.submit_answer',
    };
    const receipt = cached ? await readWork(work, controller.signal) : undefined;
    if (receipt?.receipt_state === 'rejected') {
      delete answerRequests.value[identity];
      delete retryAnswer.value[identity];
      if (!(await handleRoundRejection(receipt.error?.code)))
        error.value = receipt.error?.message || '提交未成功，请核对原题。';
      return;
    }
    if (
      receipt?.receipt_state === 'not_found' &&
      retryAnswer.value[identity] !== command.request_id
    ) {
      retryAnswer.value[identity] = command.request_id;
      return;
    }
    if (!receipt || receipt.receipt_state === 'not_found') {
      delete retryAnswer.value[identity];
      answerRequests.value[identity] = command;
      posting = true;
      await post('/api/m1/learning-spaces/{scope_id}/answers', command, options);
    }
    trackedWork.value = work;
    retryChoice.value = undefined;
    delete answerRequests.value[identity];
    delete answers.value[draftId(identity, activity.activity_ref.activity_id)];
    history.value = undefined;
    workNotice.value = round ? '作答已提交，全部完成后一起看反馈。' : '作答已提交，正在生成反馈。';
    await refresh();
  } catch (reason) {
    delete retryAnswer.value[identity];
    if (posting && reason instanceof ApiError && reason.status < 500 && reason.status !== 408) {
      delete answerRequests.value[identity];
      if (await handleRoundRejection(reason.code)) return;
    }
    if (!answerRequests.value[identity]) showError(reason);
  } finally {
    saving.value = false;
  }
}

async function prepareRetest(suggestion: Schema['RetestSuggestion']) {
  await send(undefined, undefined, {
    request_id: suggestion.request_id,
    purpose: 'retest',
    target_basis_id: opened.adoption.target_basis_ref.id,
    goal_item_id: suggestion.goal_item_id,
    aspect_code: suggestion.aspect_code as 'independent' | 'understanding' | 'transfer',
    expected_path_revision: active.value?.latest_message_seq ?? 0,
    message: '我想复测「' + aspectNames[suggestion.aspect_code] + '」。',
  });
}

async function openRound(
  action: 'start_detection' | 'continue_detection',
  plan: Schema['DetectionPlanRef'],
) {
  const activity = active.value?.current_activity;
  if (!activity || saving.value || active.value?.active_input_id) return;
  saving.value = true;
  error.value = '';
  if (
    roundRequest?.action !== action ||
    roundRequest?.plan_ref.plan_id !== plan.plan_id ||
    roundRequest?.plan_ref.revision !== plan.revision ||
    roundRequest?.activity_ref.revision !== activity.activity_ref.revision
  ) {
    roundRequest = {
      request_id: crypto.randomUUID(),
      action,
      plan_ref: plan,
      activity_ref: activity.activity_ref,
      expected_activity_revision: activity.activity_ref.revision,
    };
  }
  try {
    const changed = await post(
      '/api/m1/learning-spaces/{scope_id}/activity-actions',
      roundRequest,
      options,
    );
    roundRequest = undefined;
    updateCurrent(changed.result.current);
    history.value = undefined;
    await refresh();
  } catch (reason) {
    if (reason instanceof ApiError && reason.status < 500 && reason.status !== 408) {
      roundRequest = undefined;
    }
    showError(reason);
  } finally {
    saving.value = false;
  }
}

async function stop() {
  const target = active.value?.active_input_id;
  if (!target || saving.value) return;
  if (stopCommand?.target_input_id !== target) {
    stopCommand = {
      request_id: crypto.randomUUID(),
      action: 'stop_reply',
      target_input_id: target,
    };
  }
  error.value = '';
  saving.value = true;
  try {
    const reply = await post(
      '/api/m1/learning-spaces/{scope_id}/activity-actions',
      stopCommand,
      options,
    );
    active.value = reply.result.current;
    workNotice.value = reply.result.outcome === 'stopped' ? '已停止本次回复。' : '本次回复已结束。';
    stopCommand = undefined;
    if (!history.value) await readLatest();
  } catch (reason) {
    showError(reason);
  } finally {
    saving.value = false;
  }
  if (pending.value) void checkTurn();
}

async function reviewActivity(path: Schema['ActivityView'][]) {
  const target = path.at(-1);
  if (target) await chooseRecord(target, false);
}

function startTopic(title: string) {
  if (draft.value.trim()) {
    studyInput.value?.focus();
    return;
  }
  draft.value = `请讲解「${title}」。`;
  studyInput.value?.focus();
}

void refresh();
</script>

<template>
  <Dialog :open="detecting">
    <DialogContent
      :show-close-button="false"
      class="quiz-modal"
      :class="{ 'exam-sheet': !occupied && !!quizCard && active?.current_round?.state === 'open' }"
      @escape-key-down.prevent
      @interact-outside.prevent
    >
      <div class="exam-head">
        <div class="exam-line">
          <ClipboardCheck />
          <DialogTitle>{{ occupied ? '检测正在进行' : '学习检测' }}</DialogTitle>
          <template v-if="!occupied && active?.current_round">
            <span
              >第 {{ active.current_round.ordinal }} 题，共
              {{ active.current_round.total }} 题</span
            >
            <Button
              variant="ghost"
              :disabled="quizLocked"
              @click="quizCommand = 'interrupt_detection'"
              >结束检测</Button
            >
          </template>
        </div>
      </div>
      <DialogDescription v-if="occupied"
        >这次检测只能在原页面继续。如果已关掉原页面，可以结束检测回到首页。已提交的作答会保留。</DialogDescription
      >
      <template v-else-if="active?.current_round">
        <DialogDescription class="sr-only"
          >第 {{ active.current_round.ordinal }} 题，全部完成后一起看反馈</DialogDescription
        >
        <p v-if="active.current_round.can_continue && quizNotice" role="status">{{ quizNotice }}</p>
        <QuestionCard
          v-if="quizCard && active.current_round.state === 'open'"
          :key="quizCard.task_use_ref.id"
          v-model:answer="answers[draftId(quizCard.task_use_ref.id)]"
          :question="quizCard"
          :ordinal="active.current_round.ordinal"
          :final="active.current_round.ordinal === active.current_round.total"
          :can-retry="!!retryAnswer[quizCard.task_use_ref.id]"
          :scope="opened.space.space_id"
          :session="session"
          :round="active.current_round.round_ref"
          :can-answer="!quizRetired"
          :receipt-pending="!!answerRequests[quizCard.task_use_ref.id]"
          :busy="saving || !!active.active_input_id || !!quizCommand"
          @submit="answer(quizCard)"
        >
          <template v-if="quizRetired" #unavailable>
            <span>本题已停用，作答未提交，不计入评价。</span>
            <Button :disabled="quizLocked" @click="quizCommand = 'skip_question'">跳过本题</Button>
          </template>
          <template #actions>
            <Button variant="ghost" :aria-expanded="quizHelp" @click="quizHelp = !quizHelp"
              >我有疑问</Button
            >
            <Button
              variant="outline"
              class="skip"
              :disabled="quizLocked"
              @click="quizCommand = 'skip_question'"
              >跳过本题</Button
            >
          </template>
        </QuestionCard>
        <p v-else-if="active.active_input_id" role="status">正在保存本题…</p>
        <Button
          v-else-if="active.current_round.can_continue"
          :disabled="saving"
          @click="openRound('continue_detection', active.current_round.plan_ref)"
          >继续下一题</Button
        >
        <Button v-else-if="retryChoice" :disabled="saving" @click="retryLast">重试本次处理</Button>
        <Button v-else variant="outline" @click="refresh">重新读取</Button>
      </template>
      <p
        v-if="quizHelp && active?.current_round?.state === 'open'"
        class="exam-notice"
        role="status"
      >
        按题目要求作答。跳过后不能补答。如需老师讲解，请先结束检测。
      </p>
      <p v-if="error" class="exam-notice" role="alert">{{ error }}</p>
      <Dialog
        :open="!!quizCommand"
        @update:open="
          (value) => {
            if (!value) quizCommand = undefined;
          }
        "
      >
        <DialogContent class="quiz-plan">
          <DialogTitle>{{
            quizCommand === 'skip_question' ? '要跳过这道题吗？' : '要结束检测吗？'
          }}</DialogTitle>
          <DialogDescription>
            <strong>{{
              quizCommand === 'skip_question'
                ? '跳过后不能补答，确认跳过吗？'
                : '中断后无法继续，已提交的作答会保留。'
            }}</strong></DialogDescription
          >
          <div class="flex gap-3 justify-end">
            <Button variant="outline" @click="quizCommand = undefined">取消</Button>
            <Button :disabled="saving || !!active?.active_input_id" @click="confirmQuiz">{{
              quizCommand === 'skip_question' ? '确认跳过' : '确认中断'
            }}</Button>
          </div>
        </DialogContent></Dialog
      >
      <div
        v-if="!quizCommand && (occupied || !active?.current_round)"
        class="flex justify-between border-t pt-3"
      >
        <Button
          variant="ghost"
          :disabled="saving || !!active?.active_input_id"
          @click="quizCommand = 'interrupt_detection'"
          >{{ occupied ? '结束检测，回首页' : '中断检测' }}</Button
        >
        <Button v-if="occupied" variant="outline" :disabled="saving" @click="refresh"
          >重新检查</Button
        >
      </div>
    </DialogContent>
  </Dialog>
  <ScopePicker
    v-model="showScope"
    :goal="opened.adoption.snapshot.target_title"
    :tasks="opened.adoption.snapshot.items.filter((i) => !!i.task_ref)"
    :chapters="reader?.rows ?? []"
    :busy="saving || !!active?.active_input_id || !!pending"
    @choose="requestScope"
  />

  <StudentHome
    v-if="page === 'home'"
    v-model="homeDraft"
    :session="session"
    :space="opened.space.space_id"
    :status="reader?.goal"
    :refresh="goalRefresh"
    :locked="!!pending"
    :goal="opened.adoption.snapshot.target_title"
    :items="opened.adoption.snapshot.items"
    :notice="reader?.evaluationNotice ?? '正在读取评价记录…'"
    :evaluation="evaluation"
    :busy="saving || !!pending || !!active?.active_input_id || !active"
    :error="error"
    @reload="reader?.retryEvaluation()"
    @records="homeRecords"
    @retest="prepareRetest"
    @defer="
      offerRetest($event);
      deferRetest();
    "
    @retry="refresh()"
    @study="openArchive"
    @challenge="openChallenge"
    @resume="chooseRecord($event, true)"
    @book="openArea('book')"
    @send="fromHome"
    @quiz="pickScope(false)"
  />
  <template v-if="archiveVisited || page === 'learning'">
    <StudentLearning
      v-if="reader?.book"
      v-show="page === 'learning'"
      :visible="page === 'learning'"
      :refresh="goalRefresh"
      :activity-id="active?.current_activity?.activity_ref.activity_id"
      :record-request="recordRequest"
      :initial="archiveStat"
      :book="reader.book"
      :chapters="reader.rows"
      :label="reader.label"
      :adoption="opened.adoption"
      :evaluation="evaluation"
      :notice="error || reader.evaluationNotice"
      :previous="reader.previousWeek"
      :session="session"
      :space="opened.space.space_id"
      :busy="saving || !!pending || !!active?.active_input_id || !active"
      @home="page = 'home'"
      @select="chooseRecord"
      @retry="reader?.retryEvaluation()"
      @read="openArea('book', $event)"
      @prepare="quoteMaterial"
      @review="
        page = 'study';
        reviewActivity($event);
      "
    />
    <p v-else-if="page === 'learning' && reader?.error" role="alert">
      {{ reader.error }} <Button variant="outline" @click="reader.retry()">重试</Button>
    </p>
    <p v-else-if="page === 'learning'" role="status">正在读取学习目标…</p>
  </template>
  <StudentMistakes
    v-if="visitedMistakes && !occupied && !detecting && !active?.prepared_plan"
    ref="notebook"
    :visible="page === 'mistakes' && canReadMistakes"
    :course="opened.space.textbook_title"
    :scope="opened.space.space_id"
    :session="session"
    @busy="mistakesBusy"
    @study="studyMistake"
    @review="(item, anchor) => chooseRecord(item, false, anchor)"
  />
  <section v-show="page === 'study'" class="workspace" aria-label="学习工作区">
    <p v-if="error" class="workspace-error" role="alert">
      {{ error }} <Button variant="outline" size="sm" @click="refresh()">重试读取</Button>
    </p>
    <div ref="panes" class="panes" :data-mode="mode" :style="{ '--split': ratio + '%' }">
      <div
        v-if="mode === '对照学习'"
        class="divider"
        role="separator"
        aria-label="调整材料宽度"
        aria-orientation="vertical"
        tabindex="0"
        :aria-valuenow="Math.round(ratio)"
        aria-valuemin="38"
        aria-valuemax="60"
        @keydown.left.prevent="ratio = Math.max(38, ratio - 2)"
        @keydown.right.prevent="ratio = Math.min(60, ratio + 2)"
        @pointerdown="(e) => (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)"
        @pointermove="moveDivider"
      ></div>
      <section v-show="mode !== '阅读'" class="pane dialogue-pane" aria-label="学习对话">
        <header class="dialogue-header">
          <div class="dialogue-column heading-row">
            <div class="dialogue-title">
              <div class="journal-heading" :title="pathLabels">
                <Button
                  v-if="mode === '对话'"
                  variant="ghost"
                  aria-label="展开材料"
                  @click="mode = '对照学习'"
                  ><PanelLeftOpen
                /></Button>
                <h1>
                  {{
                    history
                      ? studyTitle(history.name)
                      : studyTitle(
                          displayActivity?.topic || displayActivity?.name || '和小鹿老师聊一聊',
                        )
                  }}
                </h1>
              </div>
            </div>
            <Button
              v-if="canReadMistakes && (history ? historyAnchor : fromNotebook)"
              class="shrink-0"
              variant="outline"
              size="sm"
              @click="openArea('mistakes')"
              ><ArrowLeft />返回原题</Button
            >
          </div>
        </header>
        <div id="study-chat-content" ref="chatContent" class="chat-content">
          <div class="dialogue-column message-list">
            <div v-if="history" class="history-notice">
              <span>正在回看 · {{ studyTitle(history.name) }}</span>
              <Button v-if="backToRecords" variant="outline" @click="page = 'learning'"
                >返回学习记录</Button
              >
              <Button
                v-else-if="!historyAnchor"
                type="button"
                variant="outline"
                size="sm"
                @click="returnToCurrent()"
                >回到当前学习</Button
              >
            </div>
            <p v-if="completedDisplay" class="past-state">{{ completedDisplay }}</p>
            <aside
              v-if="
                !history &&
                retest &&
                !active?.active_input_id &&
                (!active?.current_activity || active.current_activity.type === 'free_chat')
              "
              class="retest-offer"
            >
              <div>
                <strong>复习一下《{{ retest.title }}》</strong>
                <p>
                  距离上次达标已有一段时间了，可以用一道题复测「{{
                    aspectNames[retest.aspect_code]
                  }}」。
                </p>
              </div>
              <Button variant="outline" size="sm" :disabled="saving" @click="prepareRetest(retest)"
                >开始复测</Button
              >
              <Button variant="ghost" size="sm" @click="deferRetest">明天再说</Button>
            </aside>
            <p v-if="history && loadingHistory" role="status">正在读取活动消息…</p>
            <div v-if="messages && !messages.length && !history" class="new-space">
              <h2 v-if="created">
                这是你的新空间 · 采用版本 v{{ opened.space.application_version }}
              </h2>
              <p class="muted">{{ created ? startPrompt : '暂无聊天记录。' }}</p>
              <Button
                v-for="title in created ? studyTopics : []"
                :key="title"
                class="start-topic"
                type="button"
                variant="secondary"
                @click="startTopic(title)"
              >
                {{ title }}
              </Button>
            </div>
            <article
              v-for="(message, index) in messages"
              v-show="(!history || !loadingHistory) && !repeatsCardFeedback(message, index)"
              :id="'study-message-' + message.message_id"
              :key="message.message_id"
              :class="[message.role, { selected: selectedMessage === message.message_id }]"
            >
              <img v-if="message.role === 'student'" :src="avatar" class="student-icon" alt="" />
              <small v-if="message.role === 'assistant'" class="speaker"
                ><time :datetime="message.committed_at">{{
                  activityClock.format(new Date(message.committed_at))
                }}</time>
                <span><img :src="teacher" class="teacher" alt="" />小鹿老师</span>
              </small>
              <Button
                v-if="message.reference"
                variant="ghost"
                class="quoted-page"
                @click="inspectReference(message.reference)"
                ><BookOpen />查看{{ referenceLabel(message.reference) }}</Button
              >
              <DetectionReport
                v-if="message.detection_results?.length"
                :results="message.detection_results"
                :readonly="!!history"
                :busy="!readyForReply"
                :questions="reportQuestions"
                @mistake="viewMistake"
                @explain="quick($event)"
              />
              <template v-for="part in message.parts" v-else :key="part.part_id">
                <Button
                  v-if="part.type === 'text' && part.textbook_node_id"
                  size="sm"
                  variant="outline"
                  class="quoted-page"
                  @click="locateReference(part.textbook_node_id)"
                  ><BookOpen />教材第 {{ reader?.citationLabel(part.textbook_node_id) || '—' }} 页 ·
                  查看选区 ↗</Button
                >
                <QuestionCard
                  v-if="part.type === 'question' && !detecting"
                  v-model:answer="
                    answers[draftId(part.task_use_ref.id, message.activity_ref?.activity_id)]
                  "
                  :question="part"
                  :receipt-pending="!!answerRequests[part.task_use_ref.id]"
                  :can-retry="!!retryAnswer[part.task_use_ref.id]"
                  :scope="opened.space.space_id"
                  :session="session"
                  :round="part.purpose === 'detection' ? active?.current_round?.round_ref : null"
                  :can-answer="
                    !history &&
                    (part.purpose === 'practice' ||
                      (part.purpose === 'detection' &&
                        active?.current_round?.state === 'open' &&
                        active.current_round.task_use_ref.id === part.task_use_ref.id)) &&
                    message.activity_ref?.activity_id ===
                      active?.current_activity?.activity_ref.activity_id
                  "
                  :busy="saving || !!active?.active_input_id"
                  @submit="answer(part)"
                />
                <DetectionPlanCard
                  v-else-if="part.type === 'detection_plan'"
                  :plan="part"
                  :can-start="
                    !history &&
                    active?.prepared_plan?.plan_id === part.plan_ref.id &&
                    active.prepared_plan.revision === part.plan_ref.revision &&
                    message.activity_ref?.activity_id ===
                      active?.current_activity?.activity_ref.activity_id
                  "
                  :busy="saving || !!active?.active_input_id"
                  @adjust="pickScope(true)"
                  @start="
                    openRound('start_detection', {
                      plan_id: part.plan_ref.id,
                      revision: part.plan_ref.revision ?? 1,
                    })
                  "
                />
                <template v-else-if="part.type === 'text' && message.role === 'assistant'">
                  <TutorText :text="part.text" />
                  <Button
                    v-for="number in part.textbook_pages"
                    :key="number"
                    size="sm"
                    variant="outline"
                    @click="openPrinted(number)"
                  >
                    查看教材第 {{ number }} 页
                  </Button>
                </template>
                <p
                  v-else-if="part.type !== 'question'"
                  :class="{ 'history-transition': history && part.type === 'activity_notice' }"
                >
                  {{ part.text }}
                </p>
              </template>
            </article>
            <Button
              v-if="historyCursor && !loadingHistory"
              type="button"
              variant="ghost"
              size="sm"
              @click="readHistoryPage()"
              >更多活动消息</Button
            >
          </div>
        </div>

        <div v-if="!history" class="composer-dock">
          <StudyComposer
            ref="studyInput"
            v-model="draft"
            class="dialogue-column"
            :citation="quotedContent?.title"
            :action="active?.active_input_id ? 'stop' : waitingForReceipt ? 'resend' : 'send'"
            :disabled="saving || (!active?.active_input_id && !waitingForReceipt && !!pending)"
            @send="send()"
            @stop="stop()"
            @remove-citation="cancelQuote"
          >
            <div
              v-if="
                workNotice ||
                retryChoice ||
                waitingForReceipt ||
                active?.current_round?.can_continue
              "
              class="composer-status"
            >
              <p v-if="retryChoice" role="status">
                {{
                  retryChoice.work.action === 'interaction.submit_answer'
                    ? '作答已保存，反馈未完成。'
                    : '上次请求未完成，可以继续处理。'
                }}
              </p>
              <p v-else-if="workNotice" role="status">{{ workNotice }}</p>
              <p v-if="waitingForReceipt && !active?.active_input_id" role="status">
                正在核对是否已受理，草稿已保留。
              </p>
              <Button
                v-if="retryChoice"
                type="button"
                variant="outline"
                size="sm"
                :disabled="saving"
                @click="retryLast()"
                >重试原请求</Button
              >
              <Button
                v-if="active?.current_round?.can_continue"
                type="button"
                variant="outline"
                size="sm"
                :disabled="saving || !!active.active_input_id"
                @click="openRound('continue_detection', active.current_round.plan_ref)"
                >继续下一题</Button
              >
            </div>
          </StudyComposer>
        </div>
      </section>
      <section v-show="mode !== '对话'" class="pane reader-pane" aria-label="阅读教材">
        <div id="study-reader-content" class="reader-content">
          <BookReader
            ref="reader"
            :session="session"
            :space="opened.space.space_id"
            :adoption="opened.adoption"
            :goal-refresh="goalRefresh"
            :allow-reference="!history && !pending && !saving && !active?.active_input_id"
            :expanded="mode === '阅读'"
            @expand="mode = mode === '阅读' ? '对照学习' : '阅读'"
            @hide="mode = '对话'"
            @reference="quoteMaterial"
            @evaluation="evaluation = $event"
            @retest="offerRetest"
          >
            <AdoptedChapter
              :session="session"
              :space="opened.space.space_id"
              :chapters="opened.adoption.snapshot.chapters"
              :reading="{ title: opened.space.textbook_title, selectionKey: key + ':chapter' }"
              :allow-reference="!history"
              @reference="quoteMaterial"
          /></BookReader>
        </div>
      </section>
    </div>
  </section>
</template>

<style scoped>
.retest-offer {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0.85rem 1rem;
  border: 1px solid var(--border);
  border-radius: 0.5rem;
}
.retest-offer div {
  flex: 1 1 15rem;
}
.retest-offer p {
  margin: 0.25rem 0 0;
}
.workspace {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}
.workspace-error {
  margin: 0 0 0.5rem;
  color: var(--destructive);
}
.panes {
  display: flex;
  gap: 12px;
  padding: 12px;
  flex: 1 1 0;
  min-height: 0;
  background: #f5f8fd;
}
.pane {
  flex: 1;
  border: 1px solid #dae5fa;
  border-radius: 16px;
  background: white;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}
.reader-pane {
  order: -1;
}
.dialogue-header {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  align-items: center;
  box-sizing: border-box;
  flex: 0 0 56px;
  padding: 0 var(--journal-inset);
  border-bottom: 1px solid var(--border);
}
.workspace {
  --journal-inset: clamp(14px, 1.5vw, 24px);
  --primary: #315ef7;
  --study-shell: #f5f8fd;
  --study-reader: white;
  --muted-foreground: #536d98;
  --border: #dae5fa;
  --foreground: #182e52;
  --background: #fff;
  color: #182e52;
}
.dialogue-column {
  width: min(100%, 870px);
  margin-inline: auto;
}

.heading-row {
  display: flex;
  justify-content: space-between;
  gap: 0.375rem;
}
.dialogue-title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-width: 0;
}
.journal-heading {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-width: 0;
}
.dialogue-header h1 {
  text-overflow: ellipsis;
  white-space: nowrap;
  overflow: hidden;
  margin: 0;
  font: var(--study-font-section);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.reader-content,
.chat-content {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  overscroll-behavior: contain;
}

.reader-content {
  padding: 0;
}
.chat-content {
  padding: 24px var(--journal-inset) 26px;
}
.chat-content:has(.history-notice) {
  padding-top: 16px;
}
.message-list {
  position: relative;
  display: grid;
  align-content: start;
  gap: 1.125rem;
}
.message-list article {
  position: relative;
  display: grid;
  gap: 0.5rem;
  min-width: 0;
  font: var(--study-font-body);
  overflow-wrap: anywhere;
}
.message-list article > p {
  margin: 0;
  white-space: pre-wrap;
}
.message-list .student {
  justify-self: end;
  width: fit-content;
  max-width: min(100%, 28rem);
  padding: 0.625rem 0.875rem;
  border-radius: 12px 12px 3px 12px;
  background: var(--study-selected);
  color: var(--secondary-foreground);
}
.quoted-page {
  max-width: 100%;
  border-radius: 10px;
  color: #315ed8;
  background: white;
  margin-bottom: 6px;
  cursor: pointer;
}
.speaker {
  display: flex;
  align-items: baseline;
  gap: 0.625rem;
  color: var(--primary);
  font: var(--study-font-meta);
  font-weight: 600;
}
.speaker time {
  color: var(--muted-foreground);
  font-weight: 400;
  font-variant-numeric: tabular-nums;
}
.message-list .system,
.past-state {
  color: var(--muted-foreground);
  font: var(--study-font-meta);
}
.history-transition {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  color: var(--primary);
}
.history-transition::after {
  content: '';
  flex: 1;
  border-top: 1px solid var(--border);
}
.message-list .selected {
  scroll-margin-top: 0.5rem;
}
.history-notice {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.5rem 0.75rem;
  border-radius: 0.5rem;
  background: var(--accent);
  color: var(--primary);
  font: var(--study-font-ui);
  font-weight: 600;
}
.history-notice :deep(button) {
  flex: none;
}
.new-space {
  padding-top: 0.5rem;
}
.new-space h2 {
  margin-top: 0;
  font: var(--study-font-section);
}
.new-space p {
  margin-bottom: 1.875rem;
}
.new-space .start-topic {
  display: flex;
  justify-content: flex-start;
  width: 100%;
  height: auto;
  min-height: 64px;
  margin-top: 1rem;
  padding: 0.875rem 1rem;
  border: 1px solid var(--border);
  background: var(--muted);
  color: var(--foreground);
  font: var(--study-font-ui);
  font-weight: 600;
  text-align: start;
  white-space: normal;
}
.muted {
  color: var(--muted-foreground);
}
.composer-dock {
  flex: none;
  padding: 0.625rem var(--journal-inset) 1rem;
}
.composer-status {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.375rem 0.75rem;
  margin-bottom: 0.5rem;
  color: var(--muted-foreground);
  font: var(--study-font-ui);
}
.composer-status p {
  margin: 0;
}
.workspace :focus-visible:not(textarea) {
  outline: 2px solid var(--ring);
  outline-offset: 1px;
}

.panes {
  width: 100%;
  margin: auto;
}
.workspace {
  background: #f5f8fe;
}
.panes[data-mode='对话'] {
  max-width: 950px;
}
.panes[data-mode='阅读'] {
  max-width: 1240px;
}
.teacher,
.student-icon {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: #eef4ff;
  flex-shrink: 0;
}
.student-icon {
  position: absolute;
  right: -44px;
  top: 0;
}
.message-list .student {
  margin-right: 44px;
  max-width: min(calc(100% - 44px), 34rem);
}
.message-list .assistant {
  min-width: 0;
}
.speaker {
  flex-direction: row-reverse;
  justify-content: flex-end;
  color: #315ed8;
  align-items: center;
}
.speaker span {
  display: flex;
  align-items: center;
  gap: 8px;
}
.speaker time {
  font-size: 11px;
}
.panes {
  max-width: 1600px;
  padding: 16px 20px 18px;
  gap: 0;
}
.panes[data-mode='对照学习'] .reader-pane {
  flex: 0 0 var(--split);
}
.divider {
  flex: none;
  width: 16px;
  display: grid;
  place-items: center;
  touch-action: none;
  cursor: col-resize;
}
.divider:after {
  content: '';
  background: #bdcce4;
  width: 4px;
  height: 44px;
  border-radius: 6px;
}
.divider:hover:after {
  background: #315ed8;
}
.panes[data-mode='阅读'],
.panes[data-mode='对话'] {
  max-width: 1120px;
}
@media (max-width: 1199px) {
  .panes {
    padding: 12px;
  }
}
@media (max-width: 959px) {
  .divider {
    display: none;
  }
  .panes {
    flex-direction: column;
    gap: 12px;
  }
  .panes[data-mode='对照学习'] .reader-pane {
    flex: 0 0 37%;
  }
  .panes[data-mode='对照学习'] .reader-pane:has(:deep(.resources), :deep(.chapter-list)) {
    flex-basis: 42%;
  }
}
</style>
