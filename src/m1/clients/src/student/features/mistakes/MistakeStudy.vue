<script setup lang="ts">
// 点名始终发送收录引用。只讲某一问是讲解偏好，不能改变出题单位。
import { computed, inject, onBeforeUnmount, ref } from 'vue';
import { MessageCircle, RotateCcw, PencilLine } from '@lucide/vue';
import { ApiError, post } from '../../../shared/api/http';
import type { BookSession, BookTypes } from '../../../shared/book/editions';
import { Button } from '../../components/ui/button';
import Textarea from '../../components/ui/Textarea.vue';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../../components/ui/dialog';

type Action = BookTypes['MistakeAction'];
const props = defineProps<{
  entry: BookTypes['MistakeDetail'];
  scope: string;
  session: BookSession;
}>();
const emit = defineEmits<{ start: [text: string, mistake: Action]; busy: []; stale: [] }>();
const headers = inject<Record<string, string>>('study-page');
const labels = { explain: '讲讲这道题', redo: '重做原题', practice: '照这道题练一练' };
const mode = ref<Action['action']>();
const question = ref('');
const focus = ref('');
const message = ref('');
const problem = ref<'retry' | 'blocked'>();
const prompt = computed(() =>
  mode.value === 'explain'
    ? '想问什么？可以不填。'
    : '默认出一道同类新题。也可以告诉老师想怎么练。',
);
let timer: ReturnType<typeof setTimeout> | undefined;
let request: AbortController | undefined;
let requestId = '';
function close() {
  clearTimeout(timer);
  request?.abort();
  mode.value = undefined;
  message.value = '';
  problem.value = undefined;
  focus.value = '';
  question.value = '';
}
onBeforeUnmount(close);
function start() {
  if (!mode.value || props.entry.retired) return;
  const action = mode.value;
  const { entry_id, revision } = props.entry;
  const text = question.value.trim() || labels[action];
  const focus_unit_key = action === 'explain' && focus.value ? focus.value : undefined;
  close();
  emit('start', text, { entry_id, revision, action, focus_unit_key });
}

// 等待期间只查同一个准备请求。关闭、离开空间或切题后，旧回调不可再发起练习。
async function prepare() {
  const attempt = new AbortController();
  request = attempt;
  const { entry_id, revision } = props.entry;
  problem.value = undefined;
  message.value = '小鹿老师正在核对答案和解法…';
  try {
    const result = await post(
      '/api/m1/learning-spaces/{scope_id}/mistakes/entries/{entry_id}/prepare',
      { request_id: requestId, revision },
      {
        session: props.session,
        headers,
        params: { scope_id: props.scope, entry_id },
        signal: attempt.signal,
      },
    );
    if (attempt.signal.aborted) return;
    if (result.status === 'ready') start();
    else if (result.status === 'pending') timer = setTimeout(() => void prepare(), 1800);
    else {
      problem.value = 'blocked';
      message.value = result.message || '暂时无法确认答案和解法，可以先听听老师的分析。';
    }
  } catch (e) {
    if (attempt.signal.aborted) return;
    if (e instanceof ApiError && e.code === 'interaction_busy') {
      emit('busy');
      return;
    }
    if (e instanceof ApiError && [404, 409, 410].includes(e.status)) {
      close();
      emit('stale');
      return;
    }
    problem.value = 'retry';
    message.value = '暂时无法确认准备进度。可以重试，或返回原题。';
  }
}
function open(action: Action['action']) {
  close();
  mode.value = action;
  if (action === 'redo') {
    requestId = crypto.randomUUID();
    void prepare();
  }
}
</script>
<template>
  <div class="study-actions">
    <Button @click="open('explain')"><MessageCircle />讲讲这道题</Button>
    <Button variant="outline" @click="open('redo')"><RotateCcw />重做原题</Button>
    <Button variant="outline" @click="open('practice')"><PencilLine />照题练</Button>
  </div>
  <Dialog :open="!!mode" @update:open="!$event && close()">
    <DialogContent class="rounded-2xl sm:max-w-md">
      <DialogTitle>{{
        problem === 'blocked' ? '暂时不能重做这道题' : mode && labels[mode]
      }}</DialogTitle>
      <DialogDescription role="status">{{ mode === 'redo' ? message : prompt }}</DialogDescription>
      <div
        v-if="mode === 'explain' && entry.card.questions.length > 1"
        class="focus-list"
        role="group"
        aria-label="选择讲解的小问"
      >
        <Button :variant="focus ? 'outline' : 'default'" :aria-pressed="!focus" @click="focus = ''"
          >整道题</Button
        >
        <Button
          v-for="(q, index) in entry.card.questions"
          :key="q.key"
          :variant="focus === q.key ? 'default' : 'outline'"
          :aria-pressed="focus === q.key"
          @click="focus = q.key"
          >第 {{ index + 1 }} 问</Button
        >
      </div>
      <Textarea
        v-if="mode !== 'redo'"
        v-model="question"
        maxlength="500"
        :aria-label="mode === 'explain' ? '想问的问题' : '练习要求'"
        :placeholder="
          mode === 'explain' ? '比如，为什么这里要用除法？' : '比如，只练计算，或换成选择题。'
        "
      />
      <div class="dialog-actions">
        <Button variant="outline" @click="close">返回原题</Button>
        <Button v-if="problem === 'blocked'" @click="open('explain')">讲讲这道题</Button>
        <Button v-else-if="problem === 'retry'" @click="prepare">重试</Button>
        <Button v-else-if="mode !== 'redo'" @click="start">{{
          mode === 'explain' ? '开始讲解' : '开始练习'
        }}</Button>
      </div>
    </DialogContent>
  </Dialog>
</template>
<style scoped>
.study-actions,
.focus-list,
.dialog-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
.study-actions {
  margin-top: 20px;
  border-top: 1px solid #e2eafa;
  padding-top: 18px;
}
.study-actions button {
  height: 42px;
}
.focus-list {
  max-height: 26dvh;
  overflow: auto;
}
.dialog-actions {
  justify-content: flex-end;
}
@media (max-width: 900px) {
  .study-actions {
    gap: 6px;
  }
  .study-actions button {
    height: 40px;
    padding: 0 9px;
    gap: 4px;
  }
}
</style>
