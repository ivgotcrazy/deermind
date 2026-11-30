<script setup lang="ts">
// 按知识与方法的具体版本展示检验路径，按账号、领域和任务版本恢复待确认请求。
import AdminDisclosure from '../../components/AdminDisclosure.vue';
import { ElButton, ElDialog, ElInput, ElOption, ElSelect } from 'element-plus';
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { ApiError } from '../../../shared/api/http';
import { readKCPathReceipt, saveKCPath } from './api';
import type {
  ConfirmKCPathRequest,
  DomainSession,
  KnowledgeUse,
  MemberRef,
  TaskDependencies,
} from './api';

const props = defineProps<{
  dependencies: TaskDependencies;
  caption: (reference: MemberRef) => string;
  domainId: string;
  session: DomainSession;
  disabled: boolean;
}>();
const emit = defineEmits<{ changed: [] }>();
const signal = new AbortController();
const task = props.dependencies.task_ref;
const storageKey = `deermind-kc-path:${props.session.account.account_id}:${props.domainId}:${task.object_id}:v${task.version}`;
const form = ref(false);
const use = ref<KnowledgeUse>();
const observed = ref('');
const examples = ref('');
const judgment = ref<'direct' | 'insufficient'>('direct');
const reason = ref('');
const busy = ref(false);
const message = ref('');
const issues = ref<string[]>([]);
const pending = ref<ConfirmKCPathRequest>();
const canRetry = ref(false);
const storageFailed = ref(false);

function matchingPaths(entry: KnowledgeUse) {
  return props.dependencies.kc_test_paths.filter(
    (path) =>
      path.kc_ref.object_id === entry.kc_ref.object_id &&
      path.kc_ref.version === entry.kc_ref.version &&
      path.solution_ref.object_id === entry.method_ref.object_id &&
      path.solution_ref.version === entry.method_ref.version,
  );
}

function open(entry: KnowledgeUse) {
  use.value = entry;
  observed.value = '';
  examples.value = '';
  judgment.value = 'direct';
  reason.value = '';
  message.value = '';
  issues.value = [];
  form.value = true;
}

function remember(value?: ConfirmKCPathRequest) {
  pending.value = value;
  try {
    if (value) sessionStorage.setItem(storageKey, JSON.stringify(value));
    else sessionStorage.removeItem(storageKey);
  } catch {
    storageFailed.value = true;
  }
}

function confirmed() {
  remember();
  form.value = false;
  message.value = '检验路径已确认。';
  emit('changed');
}

// 按待确认请求查收据。仅未查到记录时才开放按原请求重试。
async function recover() {
  const existing = pending.value;
  if (!existing || busy.value) return;
  busy.value = true;
  canRetry.value = false;
  try {
    const receipt = await readKCPathReceipt(
      props.domainId,
      existing.request_id,
      props.session,
      signal.signal,
    );
    if (
      receipt.receipt_state === 'completed' &&
      receipt.result &&
      'confirmation_ref' in receipt.result
    ) {
      confirmed();
    } else if (receipt.receipt_state === 'rejected' && receipt.error) {
      message.value = receipt.error.message;
      issues.value = receipt.error.issues
        .filter((issue) => issue.code !== 'basis')
        .map((issue) => issue.message);
      remember();
      form.value = false;
    } else if (receipt.receipt_state === 'not_found') {
      canRetry.value = true;
      message.value = '未查到结果，可以用原请求重试。';
    } else {
      message.value = '暂时无法确认保存结果。';
    }
  } catch (error) {
    if (!signal.signal.aborted)
      message.value = error instanceof Error ? error.message : '读取收据失败。';
  } finally {
    busy.value = false;
  }
}

async function submit(body?: ConfirmKCPathRequest) {
  if (busy.value) return;
  if (!body) {
    const entry = use.value;
    const insufficient = examples.value
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean);
    const why = reason.value.trim();
    if (
      !entry ||
      !observed.value.trim() ||
      !insufficient.length ||
      (judgment.value === 'insufficient' && !why)
    )
      return;
    body = {
      request_id: crypto.randomUUID(),
      kc_ref: entry.kc_ref,
      task_ref: task,
      solution_ref: entry.method_ref,
      observable_behavior: observed.value.trim(),
      insufficient_examples: insufficient,
      not_direct_reason: judgment.value === 'insufficient' ? why : null,
    };
  }
  busy.value = true;
  message.value = '';
  issues.value = [];
  canRetry.value = false;
  remember(body);
  try {
    await saveKCPath(props.domainId, body, props.session, signal.signal);
    confirmed();
  } catch (error) {
    if (error instanceof ApiError && error.status < 500 && error.code !== 'not_ready') {
      remember();
      message.value = error.message;
    } else {
      busy.value = false;
      await recover();
    }
  } finally {
    busy.value = false;
  }
}

onMounted(() => {
  try {
    const stored = sessionStorage.getItem(storageKey);
    if (stored) {
      pending.value = JSON.parse(stored) as ConfirmKCPathRequest;
      void recover();
    }
  } catch {
    storageFailed.value = true;
  }
});
onBeforeUnmount(() => signal.abort());
</script>

<template>
  <section v-if="dependencies.kc_sources.length" class="paths" aria-label="知识成分及检验路径">
    <h5>知识成分及来源方法</h5>
    <p v-if="message && !form" role="status">{{ message }}</p>
    <ul v-if="issues.length && !form" aria-label="检验依据不足">
      <li v-for="(issue, index) in issues" :key="index">{{ issue }}</li>
    </ul>
    <ElButton v-if="pending" :disabled="busy || disabled" @click="form = true">
      核对保存结果
    </ElButton>
    <ul class="groups">
      <li v-for="group in dependencies.kc_sources" :key="group.kc_id">
        <ul>
          <li v-for="entry in group.uses" :key="entry.method_ref.object_id" class="item">
            <span>{{ caption(entry.kc_ref) }}（{{ caption(entry.method_ref) }}）</span>
            <template v-for="path in matchingPaths(entry)" :key="path.confirmation_ref.id">
              <AdminDisclosure title="查看已确认的检验依据">
                <dl>
                  <dt>应观察到的表现</dt>
                  <dd>{{ path.observable_behavior }}</dd>
                  <dt>不足示例</dt>
                  <dd>
                    <ul>
                      <li v-for="example in path.insufficient_examples" :key="example">
                        {{ example }}
                      </li>
                    </ul>
                  </dd>
                  <dt>依据编号</dt>
                  <dd>{{ path.basis_ref.id }}</dd>
                  <dt>确认人和时间</dt>
                  <dd>
                    {{ path.confirmed_by.id }} ·
                    {{ new Date(path.confirmed_at).toLocaleString('zh-CN') }}
                  </dd>
                </dl>
              </AdminDisclosure>
            </template>
            <template v-if="!matchingPaths(entry).length">
              <small>仅引用，待确认</small>
              <ElButton :disabled="busy || disabled || !!pending" @click="open(entry)">
                核对检验路径
              </ElButton>
            </template>
          </li>
        </ul>
      </li>
    </ul>

    <ElDialog
      v-model="form"
      class="admin-form-dialog"
      :title="pending ? '核对保存结果' : '核对直接检验路径'"
      :show-close="false"
      :close-on-click-modal="false"
      :close-on-press-escape="!busy"
      width="min(560px, 94vw)"
    >
      <form @submit.prevent="submit()">
        <template v-if="!pending">
          <p v-if="use">{{ caption(use.kc_ref) }}（{{ caption(use.method_ref) }}）</p>
          <label
            >应观察到的表现<ElInput v-model="observed" type="textarea" required :rows="3"
          /></label>
          <label
            >不足示例（每行一条）<ElInput v-model="examples" type="textarea" required :rows="2"
          /></label>
          <label>
            核对结论
            <ElSelect v-model="judgment">
              <ElOption value="direct" label="能直接检验" />
              <ElOption value="insufficient" label="检验依据不足" />
            </ElSelect>
          </label>
          <label v-if="judgment === 'insufficient'"
            >不足原因<ElInput v-model="reason" type="textarea" required :rows="2" />
          </label>
        </template>
        <p v-if="message" role="alert">{{ message }}</p>
        <p v-if="storageFailed && pending">浏览器无法暂存请求，请在刷新前核对。</p>
        <div class="actions">
          <ElButton :disabled="busy" @click="form = false">
            {{ pending ? '关闭' : '取消' }}
          </ElButton>
          <ElButton v-if="!pending" type="primary" native-type="submit" :disabled="busy">
            {{ judgment === 'direct' ? '保存确认' : '记录不足' }}
          </ElButton>
          <template v-else>
            <ElButton :disabled="busy" @click="recover">查询保存结果</ElButton>
            <ElButton v-if="canRetry" :disabled="busy" @click="submit(pending)">
              用原请求重试
            </ElButton>
          </template>
        </div>
      </form>
    </ElDialog>
  </section>
</template>

<style scoped>
.paths,
.item,
form,
label {
  display: grid;
  gap: 0.45rem;
}
h5,
p,
dl,
dd,
ul {
  margin: 0;
}
.groups,
.groups > li > ul {
  list-style: none;
  padding: 0;
}
.item {
  margin-block: 0.55rem;
}
.item button {
  justify-self: start;
}
.item details {
  padding-inline-start: 0.5rem;
}
dt {
  font-weight: 600;
  margin-top: 0.35rem;
}
summary {
  cursor: pointer;
  color: var(--el-color-primary);
}
small {
  color: var(--el-text-color-secondary);
}
.actions {
  display: flex;
  gap: 0.55rem;
  justify-content: flex-end;
}
</style>
