<script setup lang="ts">
// 读取可选课程及已有空间，凭打开请求的结果进入对应学习空间。
import SpaceDirectory from './SpaceDirectory.vue';
import { BookOpen, ChevronDown, ChevronRight, LogOut, X } from '@lucide/vue';
import { DialogClose } from 'reka-ui';
import { computed, onUnmounted, ref } from 'vue';
import type { components } from '../../../contracts/generated/http/schema';
import { ApiError, get, post } from '../shared/api/http';
import type { Realtime, RealtimeState } from '../shared/realtime/client';
import { Button } from './components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from './components/ui/dialog';
import LearningWorkspace from './layouts/LearningWorkspace.vue';

type Schema = components['schemas'];
type SpaceRequest = Schema['CreateSpace'] | Schema['EnterSpace'];
const props = defineProps<{
  realtime: Pick<Realtime, 'watch'>;
  session: Pick<Schema['SessionView'], 'session_id' | 'csrf_token'> & {
    account: Pick<Schema['SessionView']['account'], 'account_id' | 'display_name'>;
  };
  signOut: () => Promise<void>;
  signingOut: boolean;
  authError: string;
  realtimeState: RealtimeState;
  storageUnavailable: boolean;
  reconnect: () => void;
}>();
const courses = ref<Schema['CourseOption'][]>();
const spaces = ref<Schema['SpaceRow'][]>([]);
const opened = ref<Schema['SpaceWorkspace']>();
const current = computed(() => opened.value?.space);
const workspace = ref<InstanceType<typeof LearningWorkspace>>();

const pages = [
  { id: 'home', label: '首页' },
  { id: 'study', label: '学习室' },
  { id: 'mistakes', label: '错题本' },
  { id: 'learning', label: '学习档案' },
] as const;
const modal = ref<'spaces' | 'account' | 'exit'>();
const sectionTitle = ref('我的学习空间');
const initializing = ref(true);
const created = ref(false);
let pickerTrigger: HTMLElement | undefined;
const pending = ref<SpaceRequest>();
const retryable = ref(false);
const busy = ref(false);
const error = ref('');
const requests = new AbortController();
const { signal } = requests;
onUnmounted(() => requests.abort());
const pickerTitle = computed(() =>
  current.value
    ? `${current.value.target_title} · 采用版本 v${current.value.application_version} · 目标修订 v${current.value.target_revision}`
    : '选择学习空间',
);
const directory = computed(() => {
  const active = current.value;
  const all = active
    ? [active, ...spaces.value.filter((s) => s.space_id !== active.space_id)]
    : spaces.value;
  const openedIds = new Set(all.map((s) => s.application_ref.id));
  return {
    current: active,
    spaces: all,
    courses: (courses.value ?? []).filter((c) => !openedIds.has(c.application_ref.id)),
    busy: busy.value,
    error: error.value,
    pending: pending.value,
    retryable: retryable.value,
  };
});

// 服务端按游标提供目录，先拿齐空间的采用标识，避免在后页重复显示已创建的目标。
async function readSpaces() {
  const rows: Schema['SpaceRow'][] = [];
  let cursor: string | undefined;
  let recent: string | null = null;
  do {
    const result: Schema['SpaceList'] = await get('/api/m1/learning-spaces', {
      session: props.session,
      signal,
      query: { cursor, limit: 100 },
    });
    if (!cursor) recent = result.recent_space_id;
    rows.push(...result.items);
    cursor = result.next_cursor ?? undefined;
  } while (cursor);
  spaces.value = rows;
  return recent;
}
async function readCourses() {
  const rows: Schema['CourseOption'][] = [];
  let cursor: string | undefined;
  do {
    const result: Schema['CourseOptions'] = await get('/api/m1/course-options', {
      session: props.session,
      signal,
      query: { cursor, limit: 100 },
    });
    rows.push(...result.items);
    cursor = result.next_cursor ?? undefined;
  } while (cursor);
  courses.value = rows;
}
async function load() {
  if (busy.value || pending.value) return;
  busy.value = true;
  error.value = '';
  try {
    await readSpaces();
    await readCourses();
  } catch (caught) {
    error.value = (caught as Error).message;
  } finally {
    busy.value = false;
  }
}
function showSpace(space: Schema['SpaceWorkspace'] | Schema['SpaceOpenResult']) {
  if (signal.aborted) return;
  created.value = 'created' in space && space.created;
  opened.value = space;
  modal.value = undefined;
  const url = new URL(window.location.href);
  url.searchParams.set('space', space.space.space_id);
  window.history.replaceState(window.history.state, '', url);
}

async function initialize() {
  busy.value = true;
  error.value = '';
  try {
    const recent = await readSpaces();
    const selected = new URL(window.location.href).searchParams.get('space');
    if (selected) {
      try {
        showSpace(
          await get('/api/m1/learning-spaces/{space_id}/workspace', {
            session: props.session,
            params: { space_id: selected },
            signal,
          }),
        );
        return;
      } catch (caught) {
        if (!(caught instanceof ApiError) || caught.status !== 404) throw caught;
      }
    }
    if (selected) error.value = '原来的空间已无法打开，请选择一个可用的空间。';
    if (!selected && recent && spaces.value.some((s) => s.space_id === recent))
      await enterSpace(recent);
    if (!opened.value && !pending.value) await readCourses();
  } catch (caught) {
    error.value = (caught as Error).message;
  } finally {
    initializing.value = false;
    busy.value = false;
  }
}

/** 保留原请求，以便响应丢失后查询收据或用相同参数重试。 */
async function send(command: SpaceRequest) {
  pending.value = command;
  retryable.value = false;
  busy.value = true;
  error.value = '';
  try {
    const response = await post('/api/m1/learning-spaces/open', command, {
      session: props.session,
      signal,
    });
    pending.value = undefined;
    showSpace(response.result);
  } catch (caught) {
    if (caught instanceof ApiError && caught.status < 500 && caught.status !== 408) {
      pending.value = undefined;
      error.value = caught.message;
      if (caught.code === 'application_changed') {
        try {
          await readCourses();
          error.value = '学习目标的采用版本已更新。请核对后重新选择。';
        } catch {
          courses.value = [];
          error.value = '暂时无法刷新学习目标，请重新读取。';
        }
      }
    } else {
      error.value = '暂时无法确认是否已进入空间，请查询本次结果。';
    }
  } finally {
    busy.value = false;
  }
}

async function checkRequest() {
  if (!pending.value || busy.value) return;
  retryable.value = false;
  busy.value = true;
  try {
    const receipt = await get('/api/m1/requests/receipt', {
      session: props.session,
      signal,
      query: {
        action: 'product.open_learning_space',
        resource_kind: 'account',
        resource_id: props.session.account.account_id,
        request_id: pending.value.request_id,
      },
    });
    const result = receipt.result;
    if (receipt.receipt_state === 'completed' && result && 'entry_event_ref' in result) {
      pending.value = undefined;
      error.value = '';
      showSpace(result);
    } else {
      retryable.value = receipt.receipt_state === 'not_found';
      error.value = retryable.value
        ? '暂时没查到结果，可能还在处理。可以再次查询，或用原请求重试。'
        : '请求尚未完成，请稍后查询。';
    }
  } catch {
    error.value = '查询失败，请稍后再次查询。';
  } finally {
    busy.value = false;
  }
}

function selectCourse(course: Schema['CourseOption']) {
  return send({
    request_id: crypto.randomUUID(),
    action: 'create',
    textbook_id: course.textbook_id,
    target_id: course.target_ref.target_id,
    expected_application_ref: course.application_ref,
  });
}

function enterSpace(id: string) {
  return send({ request_id: crypto.randomUUID(), action: 'enter', space_id: id });
}

function retry() {
  if (pending.value && retryable.value && !busy.value) void send(pending.value);
}
function openAccount(event: MouseEvent) {
  if (event.currentTarget instanceof HTMLElement) pickerTrigger = event.currentTarget;
  modal.value = 'account';
}
function openPicker(event: MouseEvent) {
  if (!modal.value && event.currentTarget instanceof HTMLElement)
    pickerTrigger = event.currentTarget;
  sectionTitle.value = '我的学习空间';
  modal.value = 'spaces';
  void load();
}
function restorePickerFocus(event: Event) {
  if (!pickerTrigger?.isConnected) return;
  event.preventDefault();
  pickerTrigger.focus();
  pickerTrigger = undefined;
}
void initialize();
</script>
<template>
  <section class="student-shell" aria-label="学生学习空间">
    <header class="space-header">
      <strong class="wordmark"
        ><img src="./assets/brand.svg" width="34" height="34" alt="" />DeerMind</strong
      >
      <nav v-if="current" aria-label="学习导航">
        <Button
          v-for="item in pages"
          :key="item.id"
          variant="ghost"
          :disabled="item.id === 'mistakes' && !workspace?.canReadMistakes"
          :aria-current="workspace?.page === item.id ? 'page' : undefined"
          @click="item.id === 'home' ? workspace?.showHome() : workspace?.openArea(item.id)"
          >{{ item.label }}</Button
        >
      </nav>
      <div class="account-actions">
        <template v-if="current">
          <Button
            variant="ghost"
            class="space-trigger"
            aria-label="切换学习空间"
            aria-haspopup="dialog"
            :title="pickerTitle"
            :aria-expanded="modal === 'spaces'"
            @click="openPicker"
          >
            <BookOpen /><span>{{ current.target_title }}</span
            ><b>采用版本 v{{ current.application_version }}</b
            ><ChevronDown />
          </Button>
          <Button
            variant="ghost"
            class="avatar"
            aria-label="账号"
            aria-haspopup="dialog"
            @click="openAccount"
          >
            <img src="./assets/avatar.svg" width="36" height="36" alt="" />
          </Button>
        </template>
        <template v-else>
          <img src="./assets/avatar.svg" width="36" height="36" alt="" /><span>{{
            session.account.display_name
          }}</span>
          <Button variant="ghost" @click="modal = 'exit'"><LogOut />退出登录</Button>
        </template>
      </div>
    </header>
    <div
      v-if="
        authError ||
        storageUnavailable ||
        realtimeState === 'reconnecting' ||
        realtimeState === 'unavailable'
      "
      class="connection"
    >
      <p v-if="authError" role="alert">{{ authError }}</p>
      <p v-if="storageUnavailable" role="status">待核对的消息暂存在本页，刷新后可能丢失。</p>
      <p v-if="realtimeState === 'reconnecting'" role="status">实时连接中断，正在重连…</p>
      <p v-else-if="realtimeState === 'unavailable'" role="status">
        实时连接暂不可用。<Button variant="outline" @click="reconnect">重新连接</Button>
      </p>
    </div>
    <div v-if="!opened" class="first-entry">
      <SpaceDirectory
        v-if="!initializing"
        v-bind="directory"
        @create="selectCourse"
        @enter="enterSpace"
        @reload="load"
        @retry="retry"
        @check="checkRequest"
      />
      <p v-else role="status">正在读取学习空间…</p>
    </div>
    <LearningWorkspace
      v-else
      :key="opened.space.space_id"
      ref="workspace"
      :session="session"
      :account-id="session.account.account_id"
      :student-name="session.account.display_name"
      :realtime="realtime"
      :opened="opened"
      :created="created"
    />
    <Dialog
      :open="!!modal"
      @update:open="
        (v) => {
          if (!v) modal = undefined;
        }
      "
    >
      <DialogContent
        :class="['space-panel', { 'is-directory': modal === 'spaces' }]"
        :show-close-button="false"
        @close-auto-focus="restorePickerFocus"
      >
        <div class="dialog-title">
          <DialogTitle>{{
            modal === 'exit' ? '要退出登录吗？' : modal === 'account' ? '我的账号' : sectionTitle
          }}</DialogTitle>
          <DialogClose as-child
            ><Button variant="ghost" aria-label="关闭"><X /></Button
          ></DialogClose>
        </div>
        <DialogDescription class="sr-only">每个空间单独保存学习记录。</DialogDescription>
        <template v-if="modal === 'exit'">
          <p>
            {{
              pending
                ? '这次操作还没核对完。退出不会撤销已经提交的请求，下次登录后请重新核对。'
                : current
                  ? '本页未发送的内容将不会保留。已经保存的学习记录还在。'
                  : '退出后需要重新登录。'
            }}
          </p>
          <div class="actions">
            <DialogClose as-child><Button>暂不退出</Button></DialogClose
            ><Button variant="ghost" :disabled="signingOut" @click="signOut">退出登录</Button>
          </div>
        </template>
        <template v-else-if="modal === 'account'">
          <div class="profile">
            <img src="./assets/avatar.svg" width="54" height="54" alt="" />
            <div>
              <strong>{{ session.account.display_name }}</strong>
              <p>{{ pickerTitle }}</p>
            </div>
          </div>
          <Button variant="ghost" @click="openPicker"
            ><BookOpen />切换学习空间<ChevronRight
          /></Button>
          <Button variant="ghost" @click="modal = 'exit'"><LogOut />退出登录</Button>
        </template>
        <SpaceDirectory
          v-else-if="modal === 'spaces'"
          v-bind="directory"
          @title="sectionTitle = $event"
          @close="modal = undefined"
          @create="selectCourse"
          @enter="enterSpace"
          @check="checkRequest"
          @retry="retry"
          @reload="load"
        />
      </DialogContent>
    </Dialog>
  </section>
</template>

<style scoped>
.student-shell {
  display: flex;
  flex-direction: column;
  height: 100dvh;
  min-height: 27rem;
  --study-nav-height: 64px;
}
.space-header,
.wordmark,
nav,
.account-actions,
.dialog-title,
.actions,
.profile {
  display: flex;
  align-items: center;
}
.space-header,
.space-panel {
  font:
    16px/24px 'Microsoft YaHei',
    'PingFang SC',
    sans-serif;
  color: #1c2b45;
  background: white;
}
.space-header {
  flex: none;
  height: 64px;
  padding-inline: 24px;
  border-bottom: 1px solid #dce5f1;
  gap: 32px;
}
.wordmark {
  gap: 10px;
  font:
    700 24px/24px Arial,
    sans-serif;
  letter-spacing: -0.65px;
}
nav {
  flex: none;
  gap: 12px;
  height: 100%;
}
.space-header button,
.space-panel button {
  font: inherit;
  min-height: 44px;
  padding-inline: 12px;
  box-shadow: none;
}
nav button {
  position: relative;
  height: 100%;
  border-radius: 0;
}
nav button[aria-current] {
  font-weight: 600;
  color: #315ed8;
}
nav button[aria-current]::after {
  content: '';
  position: absolute;
  inset: auto 8px 0;
  height: 4px;
  border-radius: 4px 4px 0 0;
  background: currentColor;
}
.account-actions {
  margin-left: auto;
  gap: 12px;
  min-width: 0;
}
.space-trigger {
  min-width: 0;
  flex-shrink: 1;
  color: #354e6d;
}
.space-trigger span,
.account-actions span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.space-trigger b {
  font-size: 14px;
  font-weight: 500;
}
button.avatar {
  padding: 4px;
}
.first-entry {
  overflow: auto;
  min-height: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 32px 24px;
  background: #f5f8fe;
}
.first-entry > p {
  margin: auto;
}
.connection {
  padding: 8px 20px;
  background: #fff4dc;
  color: #755118;
}
.connection p {
  margin: 0;
}
.space-panel {
  max-height: calc(100dvh - 48px);
  overflow: auto;
  padding: 24px;
  gap: 16px;
  border-radius: 18px;
  border: 1px solid #dce5f1;
}
.space-panel.is-directory {
  max-width: min(744px, calc(100% - 40px));
}
.space-panel > button {
  justify-content: flex-start;
  gap: 12px;
}
.space-panel p {
  margin: 0;
  color: #526580;
}
.dialog-title {
  justify-content: space-between;
  gap: 12px;
}
.dialog-title :deep(h2) {
  font-size: 22px;
  line-height: 32px;
  font-weight: 700;
}
.profile {
  gap: 16px;
  overflow-wrap: anywhere;
}
.actions {
  justify-content: flex-end;
  gap: 16px;
}
button:focus-visible {
  outline: 3px solid #315ed8;
  outline-offset: 1px;
}
@media (max-width: 1100px) {
  .space-header {
    padding-inline: 16px;
    gap: 16px;
  }
  nav {
    gap: 4px;
  }
  .space-header button {
    padding-inline: 8px;
  }
  .account-actions {
    gap: 4px;
  }
  .wordmark {
    font-size: 21px;
  }
}
@media (max-width: 959px) {
  .wordmark {
    font-size: 0;
    gap: 0;
  }
  .first-entry {
    padding: 24px 20px;
  }
  .space-trigger :deep(svg:first-child) {
    display: none;
  }
}
</style>
