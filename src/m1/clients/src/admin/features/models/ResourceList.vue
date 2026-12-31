<script setup lang="ts">
// 共用供应商和模型的测试、启停和只读引用检查。密钥仅在当前抽屉暂存。
import { computed, ref, watch, onBeforeUnmount } from 'vue';
import {
  ElButton,
  ElDrawer,
  ElInput,
  ElTag,
  ElTableColumn,
  ElSelect,
  ElOption,
  ElMessage,
  ElMessageBox,
  ElAlert,
} from 'element-plus';
import { Plus, Layers, Cpu } from '@lucide/vue';
import PagedTable from '../PagedTable.vue';
import { ApiError, post } from '../../../shared/api/http';
import type { DomainSession } from '../domain/api';
import {
  type Assignment,
  type View,
  type Model,
  type Provider,
  type Command,
  power,
  effective,
  scope,
  source,
} from './settings';

const props = defineProps<{
  session: DomainSession;
  models: boolean;
  draft: Assignment;
  view: View;
}>();
const emit = defineEmits<{ saved: [v: View]; jump: [n: number] }>();
const query = ref(''),
  filter = ref(''),
  drawer = ref(''),
  busy = ref(false),
  error = ref(''),
  ticket = ref('');
const id = ref(''),
  credential = ref(''),
  mode = ref<'edit' | 'test' | 'status' | 'usage'>('edit');
const request = ref(''),
  model = ref<Model>(),
  provider = ref<Provider>();
const current = computed(() => (props.models ? model.value : provider.value));
const locked = computed(
  () =>
    props.models &&
    !!id.value &&
    (props.view.locked.includes(id.value) || Object.values(props.draft).includes(id.value)),
);
const hits = computed(() =>
  Object.entries(props.models ? props.view.models : props.view.providers)
    .map(([key, v]) => ({ ...v, id: key }))
    .filter((x) => {
      const text = x.name + ' ' + ('model' in x ? x.model : x.url);
      return (
        text.toLowerCase().includes(query.value.trim().toLowerCase()) &&
        (!filter.value || filter.value === (x.enabled ? 'on' : 'off'))
      );
    }),
);
function uses(key: string) {
  return props.models
    ? props.view.steps
        .filter((s) => effective(s, props.view.assignments) === key)
        .map((s) => scope(props.view, s.key) + ' · ' + source(s, props.view.assignments))
    : Object.values(props.view.models)
        .filter((m) => m.provider === key)
        .map((m) => m.name + (m.enabled ? ' · 已启用' : ' · 已停用'));
}
function refs(key: string) {
  if (!props.models)
    return Object.values(props.view.models)
      .filter((m) => m.provider === key && m.enabled)
      .map((m) => m.name);
  return [
    ...new Set(
      [props.view.assignments, props.draft].flatMap((d) =>
        Object.keys(d)
          .filter((k) => d[k] === key)
          .map((k) => scope(props.view, k)),
      ),
    ),
  ];
}
const blocked = computed(() =>
  mode.value === 'status' && !current.value?.enabled ? refs(id.value) : [],
);
const disabledProvider = computed(
  () =>
    props.models && model.value?.enabled && !props.view.providers[model.value.provider]?.enabled,
);
const kind = computed(() => (props.models ? '模型' : '供应商'));
let expiry: number | undefined;
const uncertain = ref(false),
  edited = ref(false);
const dirty = computed(() => !!drawer.value && (busy.value || uncertain.value || edited.value));
async function preventLeave() {
  if (busy.value || uncertain.value) return true;
  if (!dirty.value) return false;
  return ElMessageBox.confirm('放弃当前填写的内容？已保存的配置会保留。', '还有未保存的更改', {
    confirmButtonText: '放弃更改',
    cancelButtonText: '留下',
  }).then(
    () => false,
    () => true,
  );
}
defineExpose({ dirty, preventLeave });
onBeforeUnmount(() => window.clearTimeout(expiry));
function open(action: typeof mode.value, key = '', copy = false) {
  edited.value = uncertain.value = false;
  mode.value = action;
  request.value = crypto.randomUUID();
  id.value = copy ? '' : key;
  credential.value = '';
  error.value = '';
  ticket.value = '';
  const v = props.view;
  if (props.models) {
    const sourceModel = v.models[key];
    model.value = sourceModel
      ? { ...sourceModel }
      : {
          name: '',
          model: '',
          provider: Object.keys(v.providers).find((x) => v.providers[x]?.enabled) ?? '',
          image: false,
          thinking: 'provider_default',
          enabled: true,
          output: 8192,
          timeout: 160,
        };
    if (copy) {
      model.value.name = model.value.name.slice(0, 30) + ' · 副本';
      model.value.enabled = true;
    }
  } else {
    const p = v.providers[key];
    provider.value = p
      ? { ...p }
      : {
          name: '',
          url: v.endpoints.openai_chat ?? '',
          adapter: 'openai_chat',
          enabled: true,
          generation: 1,
        };
  }
  if (!current.value) return;
  if (action === 'status') current.value.enabled = !current.value.enabled;
  drawer.value =
    action === 'usage'
      ? props.models
        ? '生效步骤'
        : '关联模型'
      : action === 'test'
        ? '测试连接'
        : action === 'status'
          ? blocked.value.length
            ? '暂时无法停用'
            : (current.value.enabled ? '启用' : '停用') + current.value.name
          : copy
            ? '复制为新模型'
            : key
              ? props.models
                ? '模型配置'
                : '管理供应商'
              : '添加' + kind.value;
}
watch(
  [model, provider, credential],
  () => {
    if (drawer.value && mode.value === 'edit') {
      edited.value = true;
      request.value = crypto.randomUUID();
    }
    window.clearTimeout(expiry);
    ticket.value = '';
    error.value = '';
  },
  { deep: true, flush: 'sync' },
);
async function close() {
  if (await preventLeave()) return;
  window.clearTimeout(expiry);
  drawer.value = '';
  credential.value = '';
  ticket.value = '';
  error.value = '';
}
function command(): Command {
  return {
    request_id: request.value,
    revision: props.view.revision,
    target: id.value || null,
    note: '',
    action: props.models ? 'model' : 'provider',
    model: model.value,
    provider: provider.value,
    credential: credential.value || null,
    ticket: ticket.value || null,
  };
}
async function perform(save: boolean) {
  if (busy.value || !current.value) return;
  error.value = '';
  if (
    !current.value.name.trim() ||
    (model.value && !model.value.model.trim()) ||
    (provider.value && !id.value && !credential.value)
  ) {
    error.value = '请完整填写名称、模型 ID 或供应商密钥。';
    return;
  }
  if (
    model.value &&
    (!Number.isInteger(model.value.timeout) ||
      !Number.isInteger(model.value.output) ||
      model.value.timeout < 1 ||
      model.value.timeout > 600 ||
      model.value.output < 1 ||
      model.value.output > 65536)
  ) {
    error.value = '输出上限为 1–65536，超时为 1–600 秒，均需填写整数。';
    return;
  }
  busy.value = true;
  let writing = false;
  try {
    if (!uncertain.value && (!save || (mode.value === 'status' && current.value.enabled))) {
      ticket.value = '';
      ticket.value = await post('/api/m1/model-settings/probe', command(), {
        session: props.session,
      });
      window.clearTimeout(expiry);
      expiry = window.setTimeout(() => {
        if (!uncertain.value && !busy.value) {
          ticket.value = '';
          error.value = '测试已过期，请重新测试。';
        }
      }, 300000);
    }
    if (save) {
      writing = true;
      const result = await post('/api/m1/model-settings', command(), { session: props.session });
      emit('saved', result);
      window.clearTimeout(expiry);
      uncertain.value = false;
      edited.value = false;
      drawer.value = '';
      credential.value = '';
      ElMessage.success('配置已保存');
    }
  } catch (e) {
    uncertain.value = writing && (!(e instanceof ApiError) || e.status >= 500);
    error.value = uncertain.value
      ? '保存结果待核对。请按原请求核对，避免重复保存。'
      : (e as Error).message;
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <div class="catalog">
    <div class="toolbar">
      <ElInput
        v-model="query"
        clearable
        :placeholder="models ? '搜索模型名称或模型 ID' : '搜索供应商名称或地址'"
        aria-label="搜索"
      />
      <ElSelect v-model="filter" aria-label="启用状态" placeholder="全部状态"
        ><ElOption label="全部状态" value="" /><ElOption label="已启用" value="on" /><ElOption
          label="已停用"
          value="off"
      /></ElSelect>
      <ElButton link type="primary" @click="query = filter = ''">重置</ElButton>
      <ElButton type="primary" :icon="Plus" style="margin-left: auto" @click="open('edit')"
        >添加{{ kind }}</ElButton
      >
    </div>
    <PagedTable
      :data="hits"
      :filter-key="query + filter"
      empty-text="未找到匹配项，请更换关键词或重置筛选。"
    >
      <ElTableColumn :label="models ? '模型 / 模型 ID' : '供应商'" min-width="175"
        ><template #default="{ row }"
          ><b
            ><component :is="row.image ? Layers : Cpu" v-if="models" :size="17" /> {{ row.name }}</b
          ><small v-if="models">{{ row.model }}</small></template
        ></ElTableColumn
      >
      <template v-if="models">
        <ElTableColumn label="供应商" min-width="105"
          ><template #default="{ row }">{{
            view.providers[row.provider]?.name
          }}</template></ElTableColumn
        >
        <ElTableColumn label="输入能力" min-width="100"
          ><template #default="{ row }">{{
            row.image ? '文字、图片' : '文字'
          }}</template></ElTableColumn
        >
        <ElTableColumn label="推理强度" min-width="105"
          ><template #default="{ row }">{{
            power[row.thinking as Model['thinking']]
          }}</template></ElTableColumn
        >
      </template>
      <template v-else>
        <ElTableColumn label="接口协议" min-width="145"
          ><template #default="{ row }">{{
            row.adapter === 'openai_responses' ? 'Responses' : 'Chat Completions'
          }}</template></ElTableColumn
        >
        <ElTableColumn label="API 地址" prop="url" min-width="175" />
        <ElTableColumn label="凭据" min-width="80"
          ><template #default="{ row }">•••• · {{ row.generation }}</template></ElTableColumn
        >
      </template>
      <ElTableColumn :label="models ? '生效步骤' : '关联模型'" min-width="86"
        ><template #default="{ row }"
          ><ElButton link type="primary" @click="open('usage', row.id)"
            >{{ uses(row.id).length }} 个</ElButton
          ></template
        ></ElTableColumn
      >
      <ElTableColumn label="状态" width="89"
        ><template #default="{ row }"
          ><ElTag :type="row.enabled ? 'success' : 'info'">{{
            row.enabled ? '已启用' : '已停用'
          }}</ElTag></template
        ></ElTableColumn
      >
      <ElTableColumn label="操作" fixed="right" width="180"
        ><template #default="{ row }">
          <ElButton link type="primary" @click="open('edit', row.id)">{{
            models ? '配置' : '管理'
          }}</ElButton>
          <ElButton link type="primary" @click="open('test', row.id)">测试</ElButton>
          <ElButton link type="primary" @click="open('status', row.id)">{{
            row.enabled ? '停用' : '启用'
          }}</ElButton>
        </template></ElTableColumn
      >
    </PagedTable>
  </div>
  <ElDrawer
    :model-value="!!drawer"
    :title="drawer"
    :before-close="close"
    :show-close="!busy && !uncertain"
    :close-on-click-modal="false"
    size="min(500px, 96vw)"
  >
    <template v-if="current">
      <template v-if="mode === 'usage' || blocked.length">
        <b>{{ current.name }}</b>
        <p v-if="blocked.length">
          {{ models ? '请先调整已生效和暂存的分配。' : '请先停用以下模型。' }}
        </p>
        <p v-if="!uses(id).length && !blocked.length">暂无使用记录</p>
        <div v-for="s in blocked.length ? blocked : uses(id)" :key="s" class="entry">{{ s }}</div>
      </template>
      <template v-else-if="mode === 'edit'">
        <ElAlert v-if="locked" type="info" :closable="false"
          >该模型有分配或历史引用，请复制后调整参数，再到模型分配中切换。</ElAlert
        >
        <fieldset :disabled="busy || uncertain || locked">
          <label
            >{{ models ? '显示名称' : '供应商名称'
            }}<ElInput
              v-model="current.name"
              :disabled="busy || uncertain || locked"
              maxlength="36"
              placeholder="在列表中显示的名称"
          /></label>
          <template v-if="model">
            <label
              >供应商<ElSelect
                v-model="model.provider"
                :disabled="busy || uncertain || locked"
                @change="model.thinking = 'provider_default'"
                ><ElOption
                  v-for="(p, k) in view.providers"
                  :key="k"
                  :value="k"
                  :label="p.name"
                  :disabled="!p.enabled" /></ElSelect
            ></label>
            <label
              >模型 ID<ElInput
                v-model="model.model"
                :disabled="busy || uncertain || locked"
                maxlength="96"
                placeholder="供应商提供的模型标识"
            /></label>
            <div class="pair">
              <label
                >推理强度<ElSelect v-model="model.thinking" :disabled="busy || uncertain || locked"
                  ><ElOption
                    v-for="(label, k) in power"
                    :key="k"
                    :label="label"
                    :value="k"
                    :disabled="
                      view.providers[model.provider]?.adapter === 'openai_responses' &&
                      k !== 'provider_default'
                    " /></ElSelect
              ></label>
              <label
                >输入能力<ElSelect v-model="model.image" :disabled="busy || uncertain || locked"
                  ><ElOption label="仅文字" :value="false" /><ElOption
                    label="文字和图片"
                    :value="true" /></ElSelect
              ></label>
            </div>
            <div class="pair">
              <label
                >输出上限（Token）<ElInput
                  v-model.number="model.output"
                  type="number"
                  :disabled="busy || uncertain || locked"
                  min="1"
                  max="65536" /></label
              ><label
                >超时（秒）<ElInput
                  v-model.number="model.timeout"
                  type="number"
                  :disabled="busy || uncertain || locked"
                  min="1"
                  max="600"
              /></label>
            </div>
            <small>实际执行仍受业务预算限制。模型必须支持结构化输出。</small>
          </template>
          <template v-if="provider">
            <label
              >接口协议<ElSelect
                v-model="provider.adapter"
                :disabled="busy || uncertain || !!id"
                @change="provider.url = view.endpoints[provider.adapter] ?? ''"
                ><ElOption value="openai_chat" label="Chat Completions · DeepSeek" />
                <ElOption value="zhipu_chat" label="Chat Completions · 智谱" />
                <ElOption value="openai_responses" label="Responses · OpenAI" /></ElSelect
            ></label>
            <label>API 地址<ElInput v-model="provider.url" readonly /></label>
            <small>仅允许已适配的受信任地址。修改目标地址请新增连接。</small>
            <label
              >API Key<ElInput
                v-model="credential"
                type="password"
                autocomplete="new-password"
                :disabled="busy || uncertain || !provider.enabled"
                :placeholder="id ? '留空保留当前凭据' : '填写供应商密钥'"
            /></label>
            <small v-if="id"
              >更换凭据会影响此连接下的
              {{ uses(id).length }} 个模型，包括正在运行的任务。保存后无法查看原密钥。</small
            >
          </template>
        </fieldset>
      </template>
      <template v-else
        ><b v-if="mode === 'test'">{{ current.name }}</b>
        <p v-if="mode === 'status'">
          {{
            current.enabled
              ? '验证通过后启用，不会自动改变业务分配。'
              : '停用后不能再用于新分配，已受理的执行仍使用原设置。'
          }}
        </p></template
      >
      <template v-if="!blocked.length && mode !== 'usage' && !(mode === 'edit' && locked)">
        <p v-if="disabledProvider">请先启用关联的供应商。</p>
        <small v-else-if="mode === 'test' || current.enabled">{{
          models
            ? '测试使用固定样例，可能产生少量调用费用，不发送业务数据。'
            : '测试只检查连接与授权，不提交教材或学生数据。'
        }}</small>
        <ElAlert v-if="ticket" type="success" :closable="false"
          >测试通过，五分钟内有效。当前模型分配未更改。</ElAlert
        >
        <ElAlert v-if="error" role="alert" type="error" :closable="false" :title="error" />
      </template>
    </template>
    <template #footer>
      <ElButton v-if="uncertain" type="primary" :loading="busy" @click="perform(true)"
        >核对原请求</ElButton
      >
      <template v-else
        ><ElButton :disabled="busy" @click="close">{{
          mode === 'edit' && !locked ? '取消' : '关闭'
        }}</ElButton>
        <ElButton v-if="blocked.length" type="primary" @click="emit('jump', models ? 0 : 1)">{{
          models ? '查看分配' : '查看模型'
        }}</ElButton>
        <ElButton
          v-else-if="mode === 'edit' && locked"
          type="primary"
          @click="open('edit', id, true)"
          >复制为新模型</ElButton
        >
        <ElButton
          v-else-if="mode !== 'usage' && disabledProvider"
          type="primary"
          @click="emit('jump', 2)"
          >查看供应商</ElButton
        >
        <ElButton v-else-if="mode === 'test'" type="primary" :loading="busy" @click="perform(false)"
          >开始测试</ElButton
        >
        <ElButton
          v-else-if="mode === 'status'"
          type="primary"
          :loading="busy"
          @click="perform(true)"
          >{{ current?.enabled ? '测试并启用' : '确认停用' }}</ElButton
        >
        <template v-else-if="mode === 'edit'">
          <ElButton v-if="current?.enabled" :loading="busy" @click="perform(false)"
            >测试连接</ElButton
          >
          <ElButton
            type="primary"
            :disabled="current?.enabled && !ticket"
            :loading="busy"
            @click="perform(true)"
            >{{ id ? '保存更改' : '保存并启用' }}</ElButton
          >
        </template>
      </template></template
    >
  </ElDrawer>
</template>
<style scoped>
.catalog {
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  padding: 0 20px 12px;
  background: white;
}
.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px;
  padding: 18px 0;
}
.toolbar .el-input {
  width: 240px;
}
.toolbar .el-select {
  width: 135px;
}
small {
  display: block;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.65;
  margin-top: 5px;
}
svg {
  vertical-align: middle;
  color: var(--el-color-primary);
}
fieldset {
  border: 0;
  padding: 0;
  margin: 0;
  min-width: 0;
}
label {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 12px 0;
  font-weight: 600;
}
.pair {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.entry {
  padding-block: 12px;
  border-bottom: 1px solid var(--el-border-color-light);
}
.el-alert {
  margin-top: 14px;
}
</style>
