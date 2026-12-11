<script setup lang="ts">
// 协调当前学习对话、历史回看和教材阅读，按空间核对学习请求与活动状态。
import { PanelLeftClose, PanelLeftOpen, PanelRightClose } from '@lucide/vue';
import { useEventListener, useMediaQuery } from '@vueuse/core';
import { SplitterGroup, SplitterPanel, SplitterResizeHandle } from 'reka-ui';
import { computed, defineAsyncComponent, nextTick, onBeforeUnmount, ref, watch } from 'vue';
import type { components } from '../../../../contracts/generated/http/schema';
import { ApiError, get, post, postAccepted } from '../../shared/api/http';
import AdoptedChapter from '../../shared/content/AdoptedChapter.vue';
import BookReader from '../components/BookReader.vue';
import type { Realtime } from '../../shared/realtime/client';
import { Button } from '../components/ui/button';
import ActivityHistoryPanel from '../features/conversation/ActivityHistoryPanel.vue';
import DetectionPlanCard from '../features/conversation/DetectionPlanCard.vue';
import QuestionCard from '../features/conversation/QuestionCard.vue';
import StudyComposer from '../features/conversation/StudyComposer.vue';
import { aspectNames } from '../features/book/taskProgress';

import {
  activityClock,
  activityDay,
  activityLabels,
} from '../features/conversation/activityLabels';

const TutorText = defineAsyncComponent(() => import('../features/conversation/TutorText.vue'));

type Schema = components['schemas'];
const { opened, session, accountId, realtime } = defineProps<{
  opened: Schema['SpaceWorkspace'];
  session: Pick<Schema['SessionView'], 'session_id' | 'csrf_token'>;
  accountId: string;
  realtime: Pick<Realtime, 'watch'>;
  created: boolean;
}>();

// 仅保存界面偏好。空间切换时实例随 space_id 重建。
const key = `deermind:study-layout:${accountId}:${opened.space.space_id}`;
// 窄屏只打开一个辅助视图，保留桌面的三栏比例。
const compact = useMediaQuery('(max-width: 60rem)');
type Side = 'history' | 'book';
const compactView = ref<Side>();
watch(compact, () => {
  compactView.value = undefined;
});
const directoryPanel = ref<InstanceType<typeof SplitterPanel>>();
const readerPanel = ref<InstanceType<typeof SplitterPanel>>();
// 在离开页面时写入一次，拖动期间只更新内存。记录上一次展开宽度供收起后恢复。
const initialSizes: [number, number, number] =
  window.innerWidth >= 1600 ? [14, 52, 34] : [17, 52, 31];
const expandedSizes: [number, number, number] = [...initialSizes];
const sizeKey = key + ':pane-sizes';
try {
  const stored = JSON.parse(localStorage.getItem(sizeKey) ?? 'null');
  if (
    Array.isArray(stored) &&
    stored.length === 6 &&
    stored.every((n) => typeof n === 'number' && n >= 0 && n <= 100) &&
    Math.abs(stored[0] + stored[1] + stored[2] - 100) < 0.01
  ) {
    initialSizes.splice(0, 3, ...stored.slice(0, 3));
    expandedSizes.splice(0, 3, ...stored.slice(3));
  }
} catch {
  // 存储不可用时沿用默认三栏比例。
}
let lastSizes: number[] = initialSizes;
function rememberSizes(sizes: number[]) {
  if (sizes.length !== 3) return;
  lastSizes = [...sizes];
  sizes.forEach((size, i) => {
    if (size > 0) expandedSizes[i] = size;
  });
}
function persistSizes() {
  try {
    localStorage.setItem(sizeKey, JSON.stringify([...lastSizes, ...expandedSizes]));
  } catch {
    /* 此浏览器仍可在本次学习中调整布局。 */
  }
}
useEventListener(window, 'pagehide', persistSizes);
onBeforeUnmount(persistSizes);
const directoryExpanded = ref(initialSizes[0] > 0);
const readerExpanded = ref(initialSizes[2] > 0);
const readerOpen = computed(() =>
  compact.value ? compactView.value === 'book' : readerExpanded.value,
);
const activityOpen = computed(() =>
  compact.value ? compactView.value === 'history' : directoryExpanded.value,
);

// 收起时栏宽会归零，原图也随之缩小。恢复栏宽后再还原阅读位置。
const readerContent = ref<HTMLElement>();
let readingOffset = 0;
watch(readerOpen, async (open) => {
  if (!open) {
    readingOffset = readerContent.value?.scrollTop ?? 0;
    return;
  }
  await nextTick();
  if (readerContent.value) readerContent.value.scrollTop = readingOffset;
});
function setSide(side: Side, open: boolean) {
  if (compact.value) {
    compactView.value = open ? side : undefined;
    return;
  }
  const panel = side === 'history' ? directoryPanel.value : readerPanel.value;
  if (open) panel?.resize(expandedSizes[side === 'history' ? 0 : 2]);
  else panel?.collapse();
}
function quoteMaterial(content: { title: string; source: Schema['Ref'] }) {
  quotedContent.value = content;
  compactView.value = undefined;
  nextTick(() => studyInput.value?.focus());
}
const showDirectoryButton = ref<InstanceType<typeof Button>>();
const hideDirectoryButton = ref<InstanceType<typeof Button>>();
defineExpose({
  readerOpen,
  openReader: () => setBookOpen(true),
});
const draft = ref('');
const quotedContent = ref<{ title: string; source: Schema['Ref'] }>();
const pending = ref<Schema['LearningInputCommand']>();
const waitingForReceipt = ref(false);
const workNotice = ref('');
type WorkRequest = {
  requestId: string;
  action:
    'interaction.handle_input' | 'interaction.submit_answer' | 'interaction.prepare_detection';
};
const trackedWork = ref<WorkRequest>();
const retryChoice = ref<{ work: WorkRequest; execution: string; requestId: string }>();
const answers = ref<Record<string, string>>({});
const answerRequests = new Map<string, Schema['AnswerCommand']>();
const draftKey = `${key}:draft`;
const pendingKey = `${key}:pending`;
try {
  draft.value = sessionStorage.getItem(draftKey) ?? '';
  const savedRequest = sessionStorage.getItem(pendingKey);
  if (savedRequest) pending.value = JSON.parse(savedRequest) as Schema['LearningInputCommand'];
} catch {
  // 浏览器禁用存储时仍可调整本页布局。
}

const controller = new AbortController();
let turnCheck: AbortController | undefined;
const goalRefresh = ref(0);
const retest = ref<Schema['RetestSuggestion']>();
const deferredRetest = ref('');
const deferKey = key + ':retest';
function offerRetest(suggestion: Schema['RetestSuggestion'] | null | undefined) {
  retest.value = suggestion ?? undefined;
  try {
    const saved = JSON.parse(localStorage.getItem(deferKey) ?? 'null');
    deferredRetest.value = saved?.until > Date.now() ? saved.id : '';
  } catch {
    /* 本次学习仍可暂缓复测。 */
  }
}
function deferRetest() {
  if (!retest.value) return;
  deferredRetest.value = retest.value.request_id;
  try {
    localStorage.setItem(
      deferKey,
      JSON.stringify({ id: deferredRetest.value, until: Date.now() + 86400000 }),
    );
  } catch {
    /* 存储不可用时只在当前页面记住选择。 */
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
const activities = ref<Schema['ActivityPage']>();
const branches = ref<Record<string, Schema['ActivityPage']>>({});
const expanded = ref<Record<string, boolean>>({});
const messages = ref<Schema['MessageView'][]>();
const historyPanel = ref<InstanceType<typeof ActivityHistoryPanel>>();
const chatContent = ref<HTMLElement>();
const studyInput = ref<InstanceType<typeof StudyComposer>>();
const history = ref<Schema['ActivityView']>();
const evidenceReview = ref(false);
let liveReadingOffset: number | undefined;
const loadingHistory = ref(false);
const historyCursor = ref<string>();
const selectedMessage = computed(() => history.value?.first_message_ref);
const displayActivity = computed(() => active.value?.current_activity);
const pathLabels = computed(
  () => active.value?.path.map((item) => activityLabels[item.type]).join(' / ') || '学习对话',
);
const answerParentId = computed(() =>
  active.value?.current_activity?.type === 'question_answer'
    ? (active.value.current_activity.parent_id ?? undefined)
    : undefined,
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
const options = { params: { scope_id: opened.space.space_id }, session, signal: controller.signal };
const conversation = '/api/m1/learning-spaces/{scope_id}/conversation';
const reports = new Map<string, Schema['PresentationCommand']>();
const reported = new Set<string>();
let presentationObserver: IntersectionObserver | undefined;

// 呈现报告独立发送，刷新或重新连接不阻塞聊天。
function watchPresentations(items: Schema['MessageView'][], surface: 'chat' | 'history') {
  presentationObserver?.disconnect();
  if (compactView.value || !chatContent.value || !('IntersectionObserver' in window)) return;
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

watch(compactView, async (side) => {
  await nextTick();
  if (!side && messages.value) {
    watchPresentations(messages.value, selectedMessage.value ? 'history' : 'chat');
  } else {
    presentationObserver?.disconnect();
  }
});
onBeforeUnmount(() => presentationObserver?.disconnect());

watch(
  draft,
  (text) => {
    try {
      if (text) sessionStorage.setItem(draftKey, text);
      else sessionStorage.removeItem(draftKey);
    } catch {
      // 页内仍保留输入。
    }
  },
  { flush: 'sync' },
);

function persistPending(value?: Schema['LearningInputCommand']) {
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
    error.value = reason instanceof Error ? reason.message : '暂时无法读取对话，请重试。';
}

async function readActivities(parent?: string, cursor?: string, signal = controller.signal) {
  const result = await get(conversation, {
    ...options,
    signal,
    query: { view: 'activity_tree', activity_ref: parent, cursor },
  });
  if (signal.aborted) return;
  if (!('items' in result) || 'last_seq' in result) throw new Error('活动目录返回格式不正确。');
  const previous = parent ? branches.value[parent] : activities.value;
  const page =
    cursor && previous
      ? { items: [...previous.items, ...result.items], next_cursor: result.next_cursor }
      : result;
  if (parent) branches.value[parent] = page;
  else activities.value = page;
}

async function more(query: { parent?: string; cursor?: string }) {
  try {
    await readActivities(query.parent, query.cursor);
  } catch (reason) {
    showError(reason);
  }
}

async function toggle(id: string) {
  expanded.value[id] = !expanded.value[id];
  if (expanded.value[id] && !branches.value[id]) await more({ parent: id });
}

async function readMessages(
  after?: number,
  viewed?: Schema['ActivityView'],
  cursor?: string,
  signal = controller.signal,
) {
  // 快速切换活动时旧请求可能更晚返回，只有最新一次读取可以更新消息和滚动位置。
  const request = ++navigation;
  const result = await get(conversation, {
    ...options,
    signal,
    query: {
      view: 'messages',
      after_seq: after,
      activity_ref: viewed?.activity_ref.activity_id,
      cursor,
    },
  });
  if (signal.aborted) return;
  if (!('last_seq' in result)) throw new Error('聊天记录返回格式不正确。');
  if (request !== navigation) return;
  messages.value = cursor ? [...(messages.value ?? []), ...result.items] : result.items;

  loadingHistory.value = false;
  historyCursor.value = viewed ? (result.next_cursor ?? undefined) : undefined;
  await nextTick();
  if (signal.aborted || request !== navigation) return;
  if (chatContent.value && !cursor) {
    chatContent.value.scrollTop = viewed ? 0 : chatContent.value.scrollHeight;
  }
  watchPresentations(messages.value, viewed ? 'history' : 'chat');
}

async function locate(activity: Schema['ActivityView'], fromEvidence = false) {
  compactView.value = undefined;
  const previous = history.value;
  const previousMode = evidenceReview.value;
  const pane = chatContent.value;
  // 只在离开实时对话时记位置，回看其他活动时继续保留最初的返回点。
  if (!previous && pane?.clientHeight)
    liveReadingOffset =
      pane.scrollHeight - pane.scrollTop - pane.clientHeight > 2 ? pane.scrollTop : undefined;
  evidenceReview.value = fromEvidence;
  history.value = activity;
  loadingHistory.value = true;
  try {
    await readMessages(undefined, activity);
  } catch (reason) {
    if (history.value?.activity_ref.activity_id === activity.activity_ref.activity_id) {
      evidenceReview.value = previousMode;
      history.value = previous;
      loadingHistory.value = false;
      showError(reason);
    }
  }
}

async function readHistoryPage() {
  if (!history.value || !historyCursor.value) return;
  try {
    await readMessages(undefined, history.value, historyCursor.value);
  } catch (reason) {
    showError(reason);
  }
}

function readLatest(signal = controller.signal) {
  return readMessages(
    Math.max(0, (active.value?.latest_message_seq ?? 0) - 50),
    undefined,
    undefined,
    signal,
  );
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
    await Promise.all([readActivities(), history.value ? Promise.resolve() : readLatest()]);
  } catch (reason) {
    showError(reason);
  }
}

async function readCurrent(signal = controller.signal) {
  const result = await get(conversation, { ...options, signal, query: { view: 'current' } });
  if (signal.aborted) return;
  if (!('current' in result)) throw new Error('当前活动返回格式不正确。');
  const previous = active.value?.current_activity?.activity_ref.activity_id;
  active.value = result.current;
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
  if (previous !== result.current.current_activity?.activity_ref.activity_id) {
    const ancestors = result.current.path.slice(0, -1);
    for (const item of ancestors) expanded.value[item.activity_ref.activity_id] = true;
    await Promise.all(
      ancestors.map((item) => readActivities(item.activity_ref.activity_id, undefined, signal)),
    );
  }
}

function confirmAccepted(sent: Schema['LearningInputCommand']) {
  waitingForReceipt.value = false;
  if (draft.value === sent.input.text) draft.value = '';
  if (quotedContent.value?.source.id === sent.input.explicit_refs[0]?.id)
    quotedContent.value = undefined;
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
      const work: WorkRequest = { requestId: sent.request_id, action: 'interaction.handle_input' };
      const receipt = await readWork(work, signal);
      if (signal.aborted) return;
      if (receipt.receipt_state === 'not_found') {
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
      previous?.current_activity?.activity_ref.activity_id !==
      active.value?.current_activity?.activity_ref.activity_id
    ) {
      const parents = new Set(
        [...(previous?.path ?? []), ...(active.value?.path ?? [])]
          .map((item) => item.activity_ref.activity_id)
          .filter((id) => expanded.value[id]),
      );
      await Promise.all([
        readActivities(undefined, undefined, signal),
        ...[...parents].map((id) => readActivities(id, undefined, signal)),
      ]);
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

async function send() {
  if (saving.value || active.value?.active_input_id) return;
  const original = pending.value;
  if (!original && !draft.value.trim()) return;
  const sent = original ?? {
    request_id: crypto.randomUUID(),
    input: {
      text: draft.value,
      attachment_refs: [],
      explicit_refs: quotedContent.value ? [quotedContent.value.source] : [],
    },
  };
  persistPending(sent);
  retryChoice.value = undefined;
  error.value = '';
  workNotice.value = '';
  saving.value = true;
  try {
    await postAccepted('/api/m1/learning-spaces/{scope_id}/inputs', sent, options);
    confirmAccepted(sent);
    history.value = undefined;
    await refresh();
  } catch (reason) {
    if (reason instanceof ApiError && reason.status < 500 && reason.status !== 408) {
      persistPending();
      waitingForReceipt.value = false;
      showError(reason);
    } else {
      waitingForReceipt.value = true;
    }
  } finally {
    saving.value = false;
  }
  if (pending.value) void checkTurn();
}

async function answer(part: Schema['StudentQuestionPart']) {
  const identity = part.task_use_ref.id;
  const activity = active.value?.current_activity;
  const wording = answers.value[identity]?.trim();
  if (!activity || !wording || saving.value || active.value?.active_input_id) return;
  const round = part.purpose === 'detection' ? active.value?.current_round : null;
  if (
    part.purpose === 'detection' &&
    (!round || round.state !== 'open' || round.task_use_ref.id !== identity)
  )
    return;
  const command = answerRequests.get(identity) ?? {
    request_id: crypto.randomUUID(),
    submission_id: crypto.randomUUID(),
    task_use_ref: part.task_use_ref,
    activity_ref: activity.activity_ref,
    round_ref: round?.round_ref ?? null,
    expected_round_revision: round?.round_ref.revision ?? null,
    answer: { text: wording },
  };
  answerRequests.set(identity, command);
  error.value = '';
  saving.value = true;
  try {
    await post('/api/m1/learning-spaces/{scope_id}/answers', command, options);
    trackedWork.value = { requestId: command.request_id, action: 'interaction.submit_answer' };
    retryChoice.value = undefined;
    answerRequests.delete(identity);
    if (answers.value[identity]?.trim() === command.answer.text) answers.value[identity] = '';
    history.value = undefined;
    workNotice.value = '作答已提交，正在生成反馈。';
    await refresh();
  } catch (reason) {
    if (reason instanceof ApiError && reason.status < 500 && reason.status !== 408) {
      answerRequests.delete(identity);
    }
    showError(reason);
  } finally {
    saving.value = false;
  }
}

async function prepareRetest(suggestion: Schema['RetestSuggestion']) {
  if (saving.value || active.value?.active_input_id) return;
  saving.value = true;
  error.value = '';
  try {
    await postAccepted(
      '/api/m1/learning-spaces/{scope_id}/detection-plans',
      {
        request_id: suggestion.request_id,
        goal_item_id: suggestion.goal_item_id,
        aspect_code: suggestion.aspect_code as 'independent' | 'understanding' | 'transfer',
      },
      options,
    );
    trackedWork.value = {
      requestId: suggestion.request_id,
      action: 'interaction.prepare_detection',
    };
    retryChoice.value = undefined;
    deferRetest();
    history.value = undefined;
    await refresh();
  } catch (reason) {
    showError(reason);
  } finally {
    saving.value = false;
  }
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
    active.value = changed.result.current;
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

// 路径由当前空间的会话接口返回。仅补读祖先所在目录页，不切换活动状态。
async function reviewActivity(path: Schema['ActivityView'][]) {
  const target = path.at(-1);
  if (!target) return;
  historyPanel.value?.clear();
  try {
    let parent: string | undefined;
    for (const item of path) {
      const id = item.activity_ref.activity_id;
      const page = () => (parent ? branches.value[parent] : activities.value);
      if (!page()) await readActivities(parent);
      while (!page()?.items.some((a) => a.activity_ref.activity_id === id) && page()?.next_cursor) {
        await readActivities(parent, page()!.next_cursor!);
      }
      if (!page()?.items.some((a) => a.activity_ref.activity_id === id))
        throw new Error('未能在活动历史中定位这项活动。');
      if (id !== target.activity_ref.activity_id) expanded.value[id] = true;
      parent = id;
    }
    if (!compact.value && !activityOpen.value) setSide('history', true);
    await locate(target, true);
    if (history.value?.activity_ref.activity_id === target.activity_ref.activity_id) {
      document.querySelector('.activity.highlighted')?.scrollIntoView({ block: 'nearest' });
      document.querySelector<HTMLElement>('.history-notice button')?.focus({ preventScroll: true });
    }
  } catch (reason) {
    showError(reason);
  }
}
async function askAboutTask(name: string, method: string) {
  if (history.value) await returnToCurrent();
  compactView.value = undefined;
  await nextTick();
  const question = method ? `请讲解「${name}」的「${method}」方法。` : `请讲解「${name}」。`;
  draft.value = draft.value.trim() ? draft.value + '\n' + question : question;
  studyInput.value?.focus();
}
function startTopic(title: string) {
  if (draft.value.trim()) {
    studyInput.value?.focus();
    return;
  }
  draft.value = `请讲解「${title}」。`;
  studyInput.value?.focus();
}

async function setBookOpen(open: boolean) {
  setSide('book', open);
  await nextTick();
  document
    .getElementById(open ? 'study-hide-reader' : 'study-show-reader')
    ?.focus({ preventScroll: true });
}

function closeCompact(event: KeyboardEvent) {
  if (event.defaultPrevented) return;
  if (compactView.value === 'book') void setBookOpen(false);
  if (compactView.value === 'history') void setDirectoryOpen(false);
}

async function setDirectoryOpen(open: boolean) {
  setSide('history', open);
  await nextTick();
  const button = open ? hideDirectoryButton.value : showDirectoryButton.value;
  (button?.$el as HTMLElement | undefined)?.focus({ preventScroll: true });
}

void refresh();
</script>

<template>
  <section class="workspace" aria-label="学习工作区">
    <p v-if="error" class="workspace-error" role="alert">
      {{ error }} <Button variant="outline" size="sm" @click="refresh()">重试读取</Button>
    </p>
    <SplitterGroup
      direction="horizontal"
      class="panes"
      :class="{ compact }"
      @layout="rememberSizes"
      @keydown.esc="closeCompact"
    >
      <SplitterPanel
        id="study-directory"
        ref="directoryPanel"
        as="aside"
        :default-size="initialSizes[0]"
        :min-size="14"
        :max-size="33"
        collapsible
        class="pane activity-pane"
        :class="{ concealed: !activityOpen }"
        :inert="!activityOpen"
        aria-label="活动目录"
        @expand="directoryExpanded = true"
        @collapse="directoryExpanded = false"
      >
        <header class="pane-header">
          <h2>活动历史</h2>
          <Button
            ref="hideDirectoryButton"
            class="pane-icon"
            type="button"
            variant="ghost"
            size="icon-sm"
            aria-label="收起目录"
            title="收起目录"
            aria-expanded="true"
            aria-controls="study-directory"
            @click="setDirectoryOpen(false)"
          >
            <PanelLeftClose aria-hidden="true" />
          </Button>
        </header>
        <ActivityHistoryPanel
          ref="historyPanel"
          :scope="opened.space.space_id"
          :session="session"
          :page="activities"
          :expanded="expanded"
          :branches="branches"
          :current-id="active?.current_activity?.activity_ref.activity_id"
          :history-id="history?.activity_ref.activity_id"
          :answer-parent-id="answerParentId"
          @locate="locate"
          @toggle="toggle"
          @more="more"
        />
      </SplitterPanel>
      <SplitterResizeHandle
        v-show="activityOpen && !compact"
        class="divider"
        aria-label="调整活动历史宽度"
      />
      <SplitterPanel
        id="study-conversation"
        as="section"
        :default-size="initialSizes[1]"
        :min-size="36"
        class="pane dialogue-pane"
        :class="{ concealed: compact && compactView }"
        aria-label="学习对话"
      >
        <header class="dialogue-header">
          <div class="dialogue-column heading-row">
            <div class="dialogue-title">
              <Button
                v-if="!activityOpen"
                ref="showDirectoryButton"
                class="pane-icon"
                type="button"
                variant="ghost"
                size="icon-sm"
                aria-label="展开目录"
                title="展开目录"
                aria-expanded="false"
                aria-controls="study-directory"
                @click="setDirectoryOpen(true)"
              >
                <PanelLeftOpen aria-hidden="true" />
              </Button>
              <div class="journal-heading" :title="pathLabels">
                <p class="activity-path">{{ history ? '活动回顾' : '学习对话' }}</p>
                <h1>
                  {{ (history ? history.name : displayActivity?.name) ?? '自由交谈' }}
                </h1>
              </div>
            </div>
          </div>
        </header>
        <div id="study-chat-content" ref="chatContent" class="chat-content">
          <div class="dialogue-column message-list">
            <div v-if="history" class="history-notice">
              <span>正在回看 · {{ history.name }}</span>
              <Button type="button" variant="outline" size="sm" @click="returnToCurrent()"
                >回到当前学习</Button
              >
            </div>
            <p v-if="completedDisplay" class="past-state">{{ completedDisplay }}</p>
            <aside
              v-if="
                !history &&
                retest &&
                deferredRetest !== retest.request_id &&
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
              <h2 v-if="created">这是你在课程 v{{ opened.space.application_version }} 的新空间</h2>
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
              v-for="message in messages"
              v-show="!history || !loadingHistory"
              :id="'study-message-' + message.message_id"
              :key="message.message_id"
              :class="[message.role, { selected: selectedMessage === message.message_id }]"
            >
              <small v-if="message.role === 'assistant'" class="speaker"
                ><time :datetime="message.committed_at">{{
                  activityClock.format(new Date(message.committed_at))
                }}</time>
                <span>{{
                  message.parts.some((part) => part.type === 'question') ? '学习题目' : 'DeerMind'
                }}</span>
              </small>
              <template v-for="part in message.parts" :key="part.part_id">
                <QuestionCard
                  v-if="part.type === 'question'"
                  v-model:answer="answers[part.task_use_ref.id]"
                  :question="part"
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
                    !active?.current_round &&
                    message.activity_ref?.activity_id ===
                      active?.current_activity?.activity_ref.activity_id
                  "
                  :busy="saving || !!active?.active_input_id"
                  @start="
                    openRound('start_detection', {
                      plan_id: part.plan_ref.id,
                      revision: part.plan_ref.revision ?? 1,
                    })
                  "
                />
                <TutorText
                  v-else-if="part.type === 'text' && message.role === 'assistant'"
                  :text="part.text"
                />
                <p
                  v-else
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

        <div v-show="!history || !evidenceReview" class="composer-dock">
          <StudyComposer
            ref="studyInput"
            v-model="draft"
            class="dialogue-column"
            :citation="quotedContent?.title"
            :action="active?.active_input_id ? 'stop' : waitingForReceipt ? 'resend' : 'send'"
            :disabled="saving || (!active?.active_input_id && !waitingForReceipt && !!pending)"
            @send="send()"
            @stop="stop()"
            @remove-citation="quotedContent = undefined"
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
      </SplitterPanel>
      <SplitterResizeHandle
        v-show="readerOpen && !compact"
        class="divider"
        aria-label="调整教材宽度"
      />
      <SplitterPanel
        id="study-reader"
        ref="readerPanel"
        as="section"
        :default-size="initialSizes[2]"
        :min-size="21"
        :max-size="63"
        collapsible
        class="pane reader-pane"
        :class="{ concealed: !readerOpen }"
        :inert="!readerOpen"
        aria-label="教材"
        @expand="readerExpanded = true"
        @collapse="readerExpanded = false"
      >
        <header class="pane-header">
          <h2>教材</h2>
          <Button
            id="study-hide-reader"
            class="pane-icon"
            type="button"
            variant="ghost"
            size="icon-sm"
            aria-label="收起教材"
            title="收起教材"
            aria-controls="study-reader-content"
            :aria-expanded="readerOpen"
            @click="setBookOpen(false)"
          >
            <PanelRightClose aria-hidden="true" />
          </Button>
        </header>
        <div id="study-reader-content" ref="readerContent" class="reader-content">
          <BookReader
            :session="session"
            :space="opened.space.space_id"
            :adoption="opened.adoption"
            :goal-refresh="goalRefresh"
            @retest="offerRetest"
            @review="reviewActivity"
            @ask="askAboutTask"
          >
            <AdoptedChapter
              :session="session"
              :space="opened.space.space_id"
              :chapters="opened.adoption.snapshot.chapters"
              :reading="{ title: opened.space.textbook_title, selectionKey: key + ':chapter' }"
              allow-reference
              @reference="quoteMaterial"
          /></BookReader>
        </div>
      </SplitterPanel>
    </SplitterGroup>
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
  flex: 1 1 0;
  min-height: 0;
  background: var(--background);
}
.pane {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}
.activity-pane {
  container: activity-history / inline-size;
  background: var(--study-shell);
}
.reader-pane {
  background: var(--study-reader);
}
.concealed {
  visibility: hidden;
}
.divider {
  position: relative;
  flex: 0 0 1px;
  background: var(--border);
  touch-action: none;
}
.divider::before {
  position: absolute;
  inset: 0 -4px;
  content: '';
  z-index: 1;
  cursor: col-resize;
}
.divider::after {
  content: '';
  position: absolute;
  top: 50%;
  left: -1px;
  width: 3px;
  height: 24px;
  border-radius: 2px;
  background: var(--input);
  pointer-events: none;
}
.divider:hover,
.divider:focus-visible,
.divider[data-resize-handle-active] {
  background: var(--ring);
  box-shadow: 0 0 0 1px var(--ring);
}
.pane-header {
  display: flex;
  box-sizing: border-box;
  flex: 0 0 56px;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0 16px;
  border-bottom: 1px solid var(--border);
}
.pane-header h2 {
  margin: 0;
  font: var(--study-font-section);
}
.pane-icon {
  color: var(--muted-foreground);
}
.dialogue-header {
  display: grid;
  align-items: center;
  box-sizing: border-box;
  flex: 0 0 56px;
  padding: 0 var(--journal-inset);
  border-bottom: 1px solid var(--border);
}
.workspace {
  --journal-inset: clamp(24px, 3.5vw, 67px);
}
.dialogue-column {
  width: min(100%, 780px);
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
.activity-path {
  margin: 0;
  color: var(--muted-foreground);
  white-space: nowrap;
  font: var(--study-font-ui);
}
.journal-heading {
  display: flex;
  align-items: baseline;
  gap: 0.6rem;
  min-width: 0;
}
.dialogue-header h1 {
  margin: 0;
  font: var(--study-font-section);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.activity-path::after {
  content: '/';
  padding-left: 0.6rem;
  color: var(--input);
}
.reader-content,
.chat-content {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  overscroll-behavior: contain;
}

.reader-content {
  padding: 14px clamp(16px, 1.55vw, 30px) 28px;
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
.message-list:has(article)::before {
  content: '';
  position: absolute;
  top: 0.55rem;
  bottom: 0.55rem;
  left: -1rem;
  border-left: 1px solid var(--study-rail-line);
}
.message-list article {
  position: relative;
  display: grid;
  gap: 0.5rem;
  min-width: 0;
  font: var(--study-font-body);
  overflow-wrap: anywhere;
}
.message-list .assistant::before {
  content: '';
  position: absolute;
  top: 0.4rem;
  left: calc(-1rem - 4px);
  width: 9px;
  height: 9px;
  box-sizing: border-box;
  border: 1.5px solid var(--primary);
  border-radius: 50%;
  background: var(--background);
}
.message-list .assistant:has(.question-card)::before {
  background: var(--primary);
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
/* 窄屏切换通过样式隐藏其他栏，保留组件状态以便返回阅读位置。 */
.compact.panes {
  position: relative;
}
.compact .pane {
  position: absolute;
  inset: 0;
}
.compact .reader-pane {
  background: var(--study-reader);
}
.concealed {
  display: none;
}
@media (max-width: 41rem) {
  .dialogue-header,
  .chat-content,
  .composer-dock {
    padding-inline: 1rem;
  }
  .chat-content {
    padding-inline-start: 1.75rem;
  }
  .heading-row {
    flex-wrap: wrap;
  }
}
</style>
