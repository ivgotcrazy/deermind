<script setup lang="ts">
// 展示学生账号尚缺的使用确认，按原请求核对决定后通知上层重读会话。
import { LogOut, RotateCcw, Clock3 } from '@lucide/vue';
import { Button } from './components/ui/button';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from './components/ui/dialog';
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { ApiError, get, post } from '../shared/api/http';
import type { components } from '../../../contracts/generated/http/schema';

type Usage = components['schemas']['UsageView'];
type Command = components['schemas']['ConfirmUsageRequest'];
const props = defineProps<{
  name: string;
  authError: string;
  sessionId: string;
  csrfToken: string;
}>();
const emit = defineEmits<{ changed: []; exit: [] }>();
const view = ref<Usage | null>(null);
const busy = ref(false);
const error = ref('');
const approving = ref(false);
const rereading = ref(false);
const retryable = ref(false);
const checked = ref(false);
const guardian = computed(() => view.value?.gaps.find((gap) => gap.path.startsWith('guardian')));
const reading = computed(
  () =>
    view.value?.can_confirm &&
    (rereading.value || !view.value.gaps.some((g) => g.code === 'student_assent_declined')),
);
const waiting = computed(() => {
  if (view.value?.can_confirm)
    return ['已选择暂不使用', '现在不用进入学习空间。以后想参与测试，可以重新阅读条件再选择。'];
  if (guardian.value?.code === 'guardian_verification_required')
    return ['还需要核实监护关系', '请联系管理员核实你和监护人的关系。'];
  if (guardian.value?.code === 'guardian_consent_declined')
    return ['监护人还没有同意', '现在还不能进入学习空间。可以先和监护人商量。'];
  return ['你的选择已记录', '还需要监护人确认。完成后，点下方按钮再检查一次。'];
});
const read = new AbortController();
let disposed = false;
const pending = ref<Command | null>(null);
const session = () => ({ session_id: props.sessionId, csrf_token: props.csrfToken });

async function load() {
  busy.value = true;
  error.value = '';
  rereading.value = false;
  try {
    const value = await get('/api/m1/usage-conditions', {
      session: session(),
      signal: read.signal,
    });
    if (!disposed) {
      checked.value = Boolean(view.value && !view.value.can_confirm && !value.can_confirm);
      view.value = value;
      if (value.allowed) emit('changed');
    }
  } catch (cause) {
    if (!disposed) {
      view.value = null;
      error.value = cause instanceof Error ? cause.message : '暂时无法读取使用条件。';
    }
  } finally {
    if (!disposed) busy.value = false;
  }
}

async function recover() {
  const command = pending.value;
  if (!command || disposed) return;
  retryable.value = false;
  try {
    const receipt = await get('/api/m1/requests/receipt', {
      session: session(),
      signal: read.signal,
      query: {
        action: 'product.record_usage_confirmation',
        resource_kind: 'account',
        resource_id: command.confirmation.student_id,
        request_id: command.request_id,
      },
    });
    if (disposed) return;
    if (receipt.receipt_state === 'completed' && receipt.result) {
      pending.value = null;
      emit('changed');
    } else {
      retryable.value = receipt.receipt_state === 'not_found';
      error.value =
        receipt.receipt_state === 'not_found'
          ? '暂未查到这次确认。可以再次查询，或用原请求重试。'
          : '请求尚未完成，请稍后查询。';
    }
  } catch {
    retryable.value = true;
    if (!disposed) error.value = '暂时查不到结果，请保留页面，稍后再次查询。';
  }
}

// 保存失败后区分明确拒绝与未知结果；后者只查询原请求，确认生效后再重读会话。
async function submit() {
  const command = pending.value;
  if (!command || busy.value) return;
  busy.value = true;
  error.value = '';
  try {
    await post('/api/m1/usage-confirmations', command, { session: session() });
    if (!disposed) {
      pending.value = null;
      emit('changed');
    }
  } catch (cause) {
    if (disposed) return;
    if (cause instanceof ApiError && cause.status < 500) {
      pending.value = null;
      error.value = cause.message;
      if ([401, 403, 409].includes(cause.status)) emit('changed');
      else {
        await load();
        error.value = cause.message;
      }
    } else await recover();
  } finally {
    if (!disposed) busy.value = false;
  }
}

async function confirm(decision: 'accepted' | 'declined') {
  if (!view.value || busy.value || pending.value) return;
  approving.value = false;
  const current = view.value;
  pending.value = {
    request_id: crypto.randomUUID(),
    expected_revision: current.revision,
    confirmation: {
      student_id: current.student_id,
      kind: 'student_assent',
      notice_ref: current.notice_ref,
      source_ref: current.source_ref,
      decision,
    },
  };
  await submit();
}

async function checkResult() {
  if (busy.value) return;
  busy.value = true;
  try {
    await recover();
  } finally {
    if (!disposed) busy.value = false;
  }
}

onMounted(load);
onBeforeUnmount(() => {
  disposed = true;
  read.abort();
});
</script>

<template>
  <div class="conditions">
    <header>
      <strong><img src="./assets/brand.svg" alt="" width="34" height="34" />DeerMind</strong>
      <img src="./assets/avatar.svg" alt="" width="36" height="36" /><span>{{ name }}</span>
      <Button variant="ghost" :disabled="busy" @click="emit('exit')"
        ><LogOut :size="18" />退出登录</Button
      >
    </header>
    <div class="center">
      <section
        v-if="reading && view && !pending"
        class="terms"
        aria-labelledby="usage-title"
        :aria-busy="busy"
      >
        <div class="title">
          <img src="./assets/story.svg" alt="" width="86" height="75" />
          <div>
            <h1 id="usage-title">使用确认</h1>
            <p>合成账号测试</p>
          </div>
        </div>
        <p v-if="authError || error" role="alert">{{ authError || error }}</p>
        <div class="notice">
          <p v-for="(line, index) in view.notice_text.split(/\n+/)" :key="index">{{ line }}</p>
        </div>
        <div v-if="guardian" class="hint">
          <Clock3 :size="20" />即使你同意参与，也要等管理员补齐监护确认。
        </div>
        <div class="actions">
          <Button variant="ghost" :disabled="busy" @click="confirm('declined')">暂不使用</Button>
          <Button class="primary" :disabled="busy" @click="approving = true">我愿意参与测试</Button>
        </div>
      </section>
      <section v-else aria-live="polite" :aria-busy="busy">
        <img src="./assets/story.svg" alt="" width="86" height="75" />
        <p v-if="authError" role="alert">{{ authError }}</p>
        <template v-if="pending">
          <h1>
            {{ pending.confirmation.decision === 'accepted' ? '参与测试' : '暂不使用' }}的结果待确认
          </h1>
          <p>{{ busy ? '正在核对本次操作…' : error }}</p>
          <div class="actions">
            <Button v-if="retryable" variant="ghost" :disabled="busy" @click="submit"
              >用原请求重试</Button
            >
            <Button class="primary" :disabled="busy" @click="checkResult">查询本次结果</Button>
          </div>
        </template>
        <template v-else-if="view && !view.allowed">
          <h1>{{ waiting[0] }}</h1>
          <p>{{ waiting[1] }}{{ checked ? '刚刚检查过，情况还没有变化。' : '' }}</p>
          <Button v-if="view.can_confirm" class="primary" :disabled="busy" @click="rereading = true"
            >重新阅读使用条件</Button
          >
          <Button v-else class="primary" :disabled="busy" @click="load"
            ><RotateCcw :size="17" />重新检查</Button
          >
        </template>
        <template v-else-if="error">
          <h1>暂时读不到使用条件</h1>
          <p role="alert">{{ error }}</p>
          <Button class="primary" :disabled="busy" @click="load"
            ><RotateCcw :size="17" />重新检查</Button
          >
        </template>
        <h1 v-else>{{ view?.allowed ? '正在进入学习空间…' : '正在读取使用条件…' }}</h1>
      </section>
    </div>
    <Dialog v-model:open="approving">
      <DialogContent class="consent-dialog" :show-close-button="false">
        <DialogTitle>确认参与测试吗？</DialogTitle>
        <DialogDescription
          >确认后，系统会记下你的选择。这里不能撤回已同意的决定。</DialogDescription
        >
        <div class="actions">
          <Button class="primary" @click="approving = false">返回阅读</Button
          ><Button variant="ghost" :disabled="busy" @click="confirm('accepted')">确认参与</Button>
        </div>
      </DialogContent>
    </Dialog>
  </div>
</template>
<style scoped>
.conditions,
.consent-dialog {
  color: #1c2b45;
  font:
    16px/24px 'Microsoft YaHei',
    'PingFang SC',
    sans-serif;
}
.conditions {
  height: 100dvh;
  display: grid;
  grid-template-rows: 64px minmax(0, 1fr);
  background: #f5f8fe;
}
header,
header strong,
.actions,
.title,
.hint {
  display: flex;
  align-items: center;
  gap: 10px;
}
header {
  background: white;
  border-bottom: 1px solid #dce5f1;
  padding: 0 24px;
}
header span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
header strong {
  font:
    700 24px/24px Arial,
    sans-serif;
  letter-spacing: -0.65px;
  margin-right: auto;
}
.center {
  display: flex;
  flex-direction: column;
  padding: 32px 24px;
  overflow: auto;
}
section {
  margin: auto;
  background: white;
  border: 1px solid #dce5f1;
  border-radius: 18px;
  width: min(100%, 516px);
  padding: 28px;
  display: grid;
  gap: 14px;
  justify-items: center;
  text-align: center;
  box-shadow: 0 8px 34px #20467609;
}
.terms {
  width: min(660px, 100%);
  text-align: left;
  justify-items: stretch;
  gap: 20px;
}
h1,
.consent-dialog :deep(h2) {
  font-size: 24px;
  line-height: 34px;
  margin: 0;
  font-weight: 700;
}
p {
  margin: 0;
  color: #526580;
  line-height: 28px;
}
.title {
  gap: 16px;
}
.title p {
  margin-top: 4px;
  line-height: 26px;
}
.notice {
  display: grid;
  gap: 12px;
}
.notice p {
  font-size: 18px;
  line-height: 1.75;
  color: #1c2b45;
}
.hint {
  border-radius: 12px;
  background: #edf3ff;
  color: #294779;
  padding: 12px 16px;
}
.actions {
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 16px;
}
.terms .actions {
  border-top: 1px solid #dce5f1;
  padding-top: 18px;
}
button {
  min-height: 44px;
  font: inherit;
  border-radius: 10px;
  color: #315ed8;
}
header button {
  color: #526580;
}
button.primary {
  min-height: 48px;
  padding-inline: 20px;
  background: #315ed8;
  color: white;
  font-weight: 600;
}
button.primary:hover {
  background: #254fc6;
}
button:focus-visible {
  outline: 3px solid #315ed8;
  outline-offset: 1px;
}
[role='alert'] {
  color: #755118;
  background: #fff4dc;
  padding: 12px;
  border-radius: 12px;
}
@media (max-width: 959px) {
  h1 {
    font-size: 22px;
    line-height: 32px;
  }
  header {
    padding: 0 20px;
  }
  header strong {
    font-size: 22px;
  }
  .center {
    padding: 24px 20px;
  }
}
</style>
