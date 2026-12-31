<script setup lang="ts">
// 设置按范围暂存，检查与历史恢复统一进入同一确认面板。
import AdminDisclosure from '../../components/AdminDisclosure.vue';
import { computed, onMounted, onBeforeUnmount, ref } from 'vue';
import {
  ElMessageBox,
  ElSelect,
  ElOption,
  ElTableColumn,
  ElButton,
  ElDrawer,
  ElMessage,
  ElTag,
  ElInput,
  ElAlert,
} from 'element-plus';
import {
  Layers,
  BookOpen,
  Files,
  Network,
  ListChecks,
  Library,
  MessagesSquare,
  ChartNoAxesCombined,
  History,
  Image as ImageIcon,
  CircleCheck,
} from '@lucide/vue';
import PagedTable from '../PagedTable.vue';
import { ApiError, get, post } from '../../../shared/api/http';
import type { DomainSession } from '../domain/api';
import ResourceList from './ResourceList.vue';
import {
  type View,
  type Assignment,
  type Step,
  blocked,
  diff,
  effective,
  impacted,
  power,
  scope,
  source,
} from './settings';

const resources = ref<InstanceType<typeof ResourceList>>();
const uncertain = ref(false),
  stale = ref(false);
const locked = computed(() => uncertain.value || stale.value);
let requestId = '';
const props = defineProps<{ session: DomainSession }>();
const tabs = ['模型分配', '模型列表', '供应商'];
const icons = [
  Layers,
  BookOpen,
  Files,
  BookOpen,
  Network,
  ListChecks,
  Library,
  MessagesSquare,
  ChartNoAxesCombined,
  Files,
];
const tab = ref(0),
  scene = ref('domain'),
  draft = ref<Assignment>({}),
  view = ref<View>();
const error = ref(''),
  busy = ref(false),
  note = ref(''),
  panel = ref(''),
  key = ref(''),
  choice = ref('');
const changed = computed(() => diff(view.value?.assignments ?? {}, draft.value));
const scenes = computed(
  () => ({ all: '全部步骤', ...view.value?.scenes }) as Record<string, string>,
);
const steps = computed(
  () => view.value?.steps.filter((s) => scene.value === 'all' || s.scene === scene.value) ?? [],
);
function sceneCount(id: string) {
  return view.value?.steps.filter((s) => id === 'all' || s.scene === id).length ?? 0;
}
function marked(s: Step) {
  return (
    !!view.value &&
    (changes.value.includes(s) || source(s, draft.value) !== source(s, view.value.assignments))
  );
}
function sceneDirty(id: string) {
  return (
    changed.value.includes(id) ||
    view.value?.steps.some((s) => (id === 'all' || s.scene === id) && marked(s))
  );
}
const changes = computed(() =>
  view.value ? impacted(view.value, view.value.assignments, draft.value) : [],
);
const selectedStep = computed(() => view.value?.steps.find((s) => s.key === key.value));
const parent = computed(() =>
  selectedStep.value
    ? (draft.value[selectedStep.value.scene] ?? draft.value.global)
    : draft.value.global,
);
const after = computed(() => select(choice.value));
function select(id: string) {
  const a = { ...draft.value };
  if (id) a[key.value] = id;
  else delete a[key.value];
  return a;
}
function title(id?: string) {
  return id ? (view.value?.models[id]?.name ?? '原模型不可用') : '沿用上级';
}
async function preventLeave() {
  if (busy.value || (await resources.value?.preventLeave())) return true;
  if (uncertain.value) {
    panel.value = '检查更改';
    return true;
  }
  if (!changed.value.length) return false;
  return ElMessageBox.confirm('还有未生效的模型分配，确认放弃并离开？', '离开模型管理', {
    confirmButtonText: '放弃并离开',
    cancelButtonText: '留下',
  }).then(
    () => false,
    () => true,
  );
}
defineExpose({ preventLeave });
function beforeClose(e: BeforeUnloadEvent) {
  if (changed.value.length || busy.value || resources.value?.dirty) e.preventDefault();
}
onMounted(() => {
  window.addEventListener('beforeunload', beforeClose);
  void load();
});
onBeforeUnmount(() => window.removeEventListener('beforeunload', beforeClose));
async function load() {
  if (view.value && (await preventLeave())) return;
  error.value = '';
  try {
    view.value = await get('/api/m1/model-settings', { session: props.session });
    draft.value = { ...view.value.assignments };
  } catch (e) {
    error.value = (e as Error).message;
  }
}
function choose(k: string) {
  key.value = k;
  choice.value = draft.value[k] ?? '';
  panel.value = '设置模型';
}
async function refreshAssignments() {
  if (!view.value || busy.value) return;
  busy.value = true;
  try {
    const fresh: View = await get('/api/m1/model-settings', { session: props.session });
    const proposed = { ...fresh.assignments };
    for (const k of changed.value) {
      const id = draft.value[k];
      if (id) proposed[k] = id;
      else delete proposed[k];
    }
    view.value = fresh;
    draft.value = proposed;
    stale.value = false;
    requestId = '';
    error.value = blocked(fresh, proposed) || '已重新读取配置，请核对最新差异。';
    if (!changed.value.length) {
      panel.value = '';
      error.value = '';
      ElMessage.info('当前分配已与暂存一致');
    }
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
function check() {
  if (locked.value) {
    panel.value = '检查更改';
    return;
  }
  error.value = '';
  panel.value = '检查更改';
}
function restore(a: Assignment) {
  if (!view.value) return;
  const reason = blocked(view.value, a);
  if (changed.value.length || reason) {
    ElMessage.warning(reason || '请先处理当前未生效的更改。');
    return;
  }
  draft.value = { ...a };
  tab.value = 0;
  check();
}
async function discard() {
  if (
    await ElMessageBox.confirm('已保存的模型和供应商会保留。', '放弃所有未生效的分配？', {
      confirmButtonText: '放弃更改',
      cancelButtonText: '取消',
    }).then(
      () => true,
      () => false,
    )
  )
    draft.value = { ...view.value?.assignments };
}
async function publish() {
  if (
    !view.value ||
    busy.value ||
    stale.value ||
    !changed.value.length ||
    blocked(view.value, draft.value)
  )
    return;
  requestId ||= crypto.randomUUID();
  busy.value = true;
  try {
    view.value = await post(
      '/api/m1/model-settings',
      {
        request_id: requestId,
        action: 'assign',
        revision: view.value.revision,
        assignments: draft.value,
        note: note.value,
      },
      { session: props.session },
    );
    draft.value = { ...view.value.assignments };
    panel.value = '';
    error.value = '';
    uncertain.value = false;
    requestId = '';
    note.value = '';
    ElMessage.success('模型分配已生效，仅用于新受理的执行。');
  } catch (e) {
    uncertain.value = !(e instanceof ApiError) || e.status >= 500;
    stale.value = e instanceof ApiError && e.code === 'stale_models';
    if (!uncertain.value) requestId = '';
    error.value = uncertain.value
      ? '提交结果待核对，请按原请求核对，勿重复调整。'
      : (e as Error).message;
  } finally {
    busy.value = false;
  }
}
function preview(s: Step) {
  const model = view.value?.models[effective(s, draft.value)];
  return model && s.limit && s.limit < model.output ? '此步骤输出上限为 ' + s.limit + ' Token' : '';
}
</script>
<template>
  <Teleport to="#admin-path"
    ><nav class="admin-crumb" aria-label="面包屑">
      <b>AI 模型管理</b>
    </nav></Teleport
  >
  <section class="models">
    <div v-if="error && !panel" role="alert">
      {{ error }} <ElButton @click="load">重新加载</ElButton>
    </div>
    <template v-if="view">
      <div class="spread bar box">
        <div class="line">
          <ElButton
            v-for="(t, i) in tabs"
            :key="t"
            class="tab"
            :disabled="locked && tab !== i"
            :aria-pressed="tab === i"
            @click="tab = i"
          >
            {{ t }}
            <ElTag v-if="!i && changed.length" type="warning">{{ changed.length }} 项暂存</ElTag>
          </ElButton>
        </div>
        <ElButton link type="primary" :disabled="locked" :icon="History" @click="panel = '变更记录'"
          >变更记录</ElButton
        >
      </div>
      <template v-if="tab === 0">
        <div class="box spread global">
          <div class="line">
            <span class="tile"><Layers :size="20" /></span>
            <div>
              <b>全局默认模型 <i v-if="changed.includes('global')" /></b
              ><small>未指定模型的场景和步骤沿用此配置</small>
            </div>
          </div>
          <div class="line">
            <strong
              >{{ title(draft.global)
              }}<small v-if="changed.includes('global')"
                >生效中 · {{ title(view.assignments.global) }}</small
              ></strong
            ><ElButton :disabled="locked" @click="choose('global')">更换模型</ElButton>
          </div>
        </div>
        <div class="work">
          <div class="box scenes">
            <div class="spread"><b>业务场景</b>{{ Object.keys(view.scenes).length }} 个</div>
            <ElButton
              v-for="(name, k, i) in scenes"
              :key="k"
              :aria-pressed="scene === k"
              @click="scene = k"
            >
              <component :is="icons[i] ?? Layers" :size="17" />{{ name
              }}<i v-if="sceneDirty(k)" aria-label="有暂存更改" /><span>{{ sceneCount(k) }}</span>
            </ElButton>
          </div>
          <div class="box panel">
            <div class="spread heading">
              <div>
                <h2>
                  {{ scenes[scene] }} <small>{{ steps.length }} 步</small>
                </h2>
                <ElSelect v-model="scene" class="compact-scenes" aria-label="切换业务场景"
                  ><ElOption
                    v-for="(name, k) in scenes"
                    :key="k"
                    :value="k"
                    :label="
                      name + ' · ' + sceneCount(k) + ' 步' + (sceneDirty(k) ? ' · 有更改' : '')
                    "
                /></ElSelect>
                <div v-if="scene === 'all'">同时查看各场景实际采用的模型和来源</div>
                <div v-else class="line">
                  <span>场景默认</span>{{ title(draft[scene] ?? draft.global)
                  }}<ElTag v-if="!draft[scene]" type="info">沿用全局</ElTag>
                </div>
              </div>
              <ElButton v-if="scene !== 'all'" :disabled="locked" @click="choose(scene)"
                >设置场景默认</ElButton
              >
            </div>
            <PagedTable
              :filter-key="scene"
              :data="steps"
              :row-class-name="({ row }: { row: Step }) => (marked(row) ? 'dirty' : '')"
            >
              <ElTableColumn label="处理步骤" min-width="140"
                ><template #default="{ row: s }"
                  >{{ s.label }}
                  <ImageIcon v-if="s.image" aria-label="需要图片输入" :size="15" /><small
                    v-if="scene === 'all'"
                    >{{ view.scenes[s.scene] }}</small
                  ></template
                ></ElTableColumn
              >
              <ElTableColumn
                :label="changed.length ? '采用模型 · 含暂存' : '生效模型'"
                min-width="150"
                ><template #default="{ row: s }">
                  {{ title(effective(s as Step, draft))
                  }}<small v-if="changes.includes(s as Step)"
                    >生效中 · {{ title(effective(s as Step, view.assignments)) }}</small
                  >
                </template></ElTableColumn
              >
              <ElTableColumn label="配置来源" width="112"
                ><template #default="{ row: s }"
                  >{{ source(s as Step, draft)
                  }}<small v-if="source(s as Step, draft) !== source(s as Step, view.assignments)"
                    >原为{{ source(s as Step, view.assignments) }}</small
                  ></template
                ></ElTableColumn
              >
              <ElTableColumn label="操作" width="98"
                ><template #default="{ row: s }"
                  ><ElButton
                    link
                    type="primary"
                    :aria-label="'设置 · ' + s.label"
                    :disabled="locked"
                    @click="choose(s.key)"
                    >设置</ElButton
                  ></template
                ></ElTableColumn
              >
            </PagedTable>
          </div>
        </div>
      </template>
      <ResourceList
        v-else
        ref="resources"
        :key="tab"
        :models="tab === 1"
        :session="session"
        :view="view"
        :draft="draft"
        @saved="view = $event"
        @jump="tab = $event"
      />
      <div v-if="changed.length" class="spread apply">
        <div>
          <strong>{{
            uncertain
              ? '提交结果待核对'
              : stale
                ? '配置已由其他管理员更新'
                : changed.length + ' 项分配已暂存'
          }}</strong>
          {{
            locked
              ? '请先核对当前配置'
              : (changes.length ? '将切换 ' + changes.length + ' 个步骤的模型' : '实际模型不变') +
                ' · 尚未生效'
          }}
        </div>
        <div>
          <ElButton v-if="!locked" @click="discard">放弃更改</ElButton
          ><ElButton type="primary" @click="check">{{ locked ? '查看状态' : '检查更改' }}</ElButton>
        </div>
      </div>
      <ElDrawer
        :model-value="!!panel"
        :title="panel"
        size="min(500px, 96vw)"
        :close-on-click-modal="false"
        :before-close="
          () => {
            if (!busy) panel = '';
          }
        "
      >
        <template v-if="panel === '设置模型'">
          <h3>{{ scope(view, key) }}</h3>
          <p>
            {{
              key === 'global'
                ? '只调整沿用全局默认的步骤。'
                : selectedStep
                  ? selectedStep.image
                    ? '这个步骤需要图片输入和结构化输出。'
                    : '这个步骤需要结构化输出。'
                  : '单独指定的步骤保持原设置。'
            }}
          </p>
          <ElButton
            v-if="key !== 'global'"
            class="option"
            :aria-pressed="!choice"
            :disabled="!!blocked(view, select(''))"
            @click="choice = ''"
          >
            <span
              >{{ selectedStep ? '沿用场景默认' : '沿用全局默认'
              }}<small>{{ title(parent) }} {{ blocked(view, select('')) }}</small></span
            ><CircleCheck v-if="!choice" :size="18" />
          </ElButton>
          <ElButton
            v-for="(m, id) in view.models"
            :key="id"
            class="option"
            :aria-pressed="choice === id"
            :disabled="!m.enabled || !!blocked(view, select(id))"
            @click="choice = id"
          >
            <span
              >{{ m.name
              }}<small
                >{{ view.providers[m.provider]?.name }} · {{ m.image ? '文字和图片' : '仅文字' }} ·
                推理{{ power[m.thinking] }} {{ blocked(view, select(id)) }}</small
              ></span
            ><CircleCheck v-if="choice === id" :size="18" />
          </ElButton>
          <ElAlert :closable="false" type="info"
            >本次选择将切换
            {{ impacted(view, draft, after).length }} 个步骤的模型。暂存后可一起检查。</ElAlert
          >
        </template>
        <template v-if="panel === '检查更改'">
          <ElAlert type="info" :closable="false"
            >确认后只影响新受理的执行。正在运行、重试或续跑的执行继续沿用原配置。</ElAlert
          >
          <p>调整 {{ changed.length }} 项配置，实际切换 {{ changes.length }} 个步骤。</p>
          <div v-for="k in changed" :key="k" class="entry">
            <b>{{ scope(view, k) }}</b><small
              >{{ title(view.assignments[k]) }} → {{ title(draft[k]) }}</small
            >
          </div>
          <h3>模型发生变化的步骤</h3>
          <div v-for="s in changes" :key="s.key" class="entry">
            {{ scope(view, s.key)
            }}<small
              >{{ title(effective(s, view.assignments)) }} →
              {{ title(effective(s as Step, draft)) }}</small
            ><small v-if="preview(s)">{{ preview(s) }}</small>
          </div>
          <p v-if="!changes.length">只改变配置来源，当前实际模型不变。</p>
          <p>变更说明（可选）</p>
          <ElInput
            v-model="note"
            :disabled="busy || locked"
            maxlength="100"
            placeholder="例如，调整前置判断的推理能力"
          />
          <ElAlert v-if="error" :title="error" type="error" :closable="false" />
        </template>
        <template v-if="panel === '变更记录'"
          ><p>恢复只针对模型分配，先暂存，再检查确认。</p>
          <p v-if="!view.changes.length">暂无变更记录</p>
          <AdminDisclosure
            v-for="(r, i) in view.changes"
            :key="r.revision"
            :default-open="i === 0"
            :title="r.summary + ' · ' + new Date(r.created_at).toLocaleString()"
          >
            <small>管理员 {{ r.actor }}</small>
            <p style="white-space: pre-line">{{ r.details }}</p>
            <ElButton
              v-if="r.previous"
              type="primary"
              link
              :disabled="!diff(r.previous, view.assignments).length"
              @click="restore(r.previous)"
              >恢复到此次变更前</ElButton
            >
          </AdminDisclosure>
          <div class="entry">初始化部署配置</div></template
        >
        <template #footer
          ><template v-if="panel === '设置模型'"
            ><ElButton @click="panel = ''">取消</ElButton
            ><ElButton
              type="primary"
              :disabled="!diff(draft, after).length"
              @click="
                draft = after;
                panel = '';
              "
              >暂存更改</ElButton
            ></template
          >
          <template v-if="panel === '检查更改'"
            ><ElButton :disabled="busy" @click="panel = ''">返回调整</ElButton
            ><ElButton
              type="primary"
              :loading="busy"
              :disabled="!stale && !!blocked(view, draft)"
              @click="stale ? refreshAssignments() : publish()"
              >{{ stale ? '重新读取并核对' : uncertain ? '核对原请求' : '确认生效' }}</ElButton
            ></template
          ></template
        >
      </ElDrawer>
    </template>
    <p v-else-if="!error">正在读取模型配置…</p>
  </section>
</template>
<style scoped>
.models {
  font-size: 14px;
  color: var(--el-text-color-primary);
  min-width: 0;
}
.line,
.spread,
.option,
.scenes button {
  display: flex;
  align-items: center;
  gap: 12px;
}
.spread,
.option {
  justify-content: space-between;
}
.spread {
  flex-wrap: wrap;
}
.bar {
  border-bottom: 1px solid var(--el-border-color);
  margin-bottom: 16px;
  height: 54px;
  padding: 0 20px;
}
.bar .line {
  gap: 24px;
}
.tab,
.scenes button,
.option {
  border: 0;
  background: transparent;
  height: auto;
  margin-left: 0;
  color: inherit;
  white-space: normal;
}
.scenes button :deep(> span),
.option :deep(> span) {
  display: flex;
  width: 100%;
  gap: 10px;
  align-items: center;
  justify-content: flex-start;
}
.option :deep(> span) {
  justify-content: space-between;
}

.tab {
  border-radius: 0;
  padding: 0;
  height: 54px;
  padding-top: 3px;
  border-bottom: 3px solid transparent;
}
.tab[aria-pressed='true'] {
  color: var(--el-color-primary);
  border-color: currentColor;
  font-weight: 600;
}
i {
  display: inline-block;
  width: 6px;
  height: 6px;
  vertical-align: middle;
  border-radius: 100%;
  background: #e49b1c;
}
.box {
  border-radius: 8px;
  background: white;
  border: 1px solid var(--el-border-color-light);
}
.global,
.heading {
  padding: 14px 20px;
}
.global {
  margin-bottom: 16px;
}
small,
.tip {
  display: block;
  color: var(--el-text-color-secondary);
  font-size: 12px;
  line-height: 1.65;
  margin-top: 0;
}
.tile {
  display: inline-grid;
  place-items: center;
  background: #eff4ff;
  color: var(--el-color-primary);
  border-radius: 7px;
  padding: 6px;
}
.global .tile {
  padding: 10px;
}
.work {
  display: grid;
  grid-template-columns: 224px minmax(0, 1fr);
  gap: 16px;
  align-items: stretch;
}
.scenes {
  padding: 10px;
}
.scenes .spread,
.scenes small {
  padding: 12px;
}
.scenes button {
  width: 100%;
  text-align: left;
  padding: 0 10px;
  min-height: 40px;
  border-radius: 8px;
  margin-bottom: 2px;
}
.scenes button :deep(span span) {
  margin-left: auto;
  font-size: 12px;
}
.scenes button:hover,
.option:hover {
  background: #f6f8fc;
}
.scenes button[aria-pressed='true'],
.option[aria-pressed='true'] {
  background: var(--admin-selected);
  color: var(--el-color-primary);
  font-weight: 600;
  border-color: currentColor;
}
.scenes small {
  border-top: 1px solid var(--el-border-color-light);
  margin-top: 16px;
}
h2 {
  font-size: 16px;
  margin: 0 0 4px;
}
.heading .line,
.tip {
  font-size: 13px;
  gap: 8px;
  flex-wrap: wrap;
}
.panel {
  overflow: auto;
}
.panel :deep(.dirty) {
  --el-table-tr-bg-color: #fffbf2;
}
.panel :deep(.el-table__cell) {
  padding: 0;
}
.panel :deep(.el-button.is-link) {
  white-space: nowrap;
}

svg {
  vertical-align: middle;
  flex-shrink: 0;
}
.tip {
  display: flex;
  padding: 12px 16px;
  margin: 0;
}
.apply {
  position: sticky;
  z-index: 5;
  bottom: 0;
  background: white;
  border-top: 1px solid var(--el-border-color);
  box-shadow: 0 -5px 20px #182f530b;
  padding: 14px 20px;
  margin-top: 14px;
}
.option {
  width: 100%;
  border: 1px solid var(--el-border-color);
  margin: 12px 0;
  border-radius: 8px;
  padding: 15px;
  text-align: left;
  overflow-wrap: anywhere;
}
.option:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}
.entry {
  padding: 14px 0;
  border-bottom: 1px solid var(--el-border-color-light);
  overflow-wrap: anywhere;
}

.compact-scenes {
  display: none;
}
.heading h2 small {
  display: inline;
  font-weight: 400;
}
.panel {
  padding: 0 20px 12px;
}
.heading {
  padding-inline: 0;
}
@media (max-width: 1199px) {
  .work {
    grid-template-columns: 196px minmax(0, 1fr);
  }
  .scenes {
    padding-inline: 6px;
  }
  .panel {
    padding-inline: 16px;
  }
  .panel :deep(.el-table__cell) {
    padding: 0;
  }
  .bar {
    padding-inline: 16px;
  }
}
@media (max-width: 900px) {
  .work {
    grid-template-columns: minmax(0, 1fr);
  }
  .scenes,
  .heading h2 {
    display: none;
  }
  .compact-scenes {
    display: block;
    width: 180px;
    margin-bottom: 8px;
  }
}
.global {
  min-height: 72px;
}
.global strong {
  font-weight: 500;
}
.heading {
  min-height: 82px;
}
.scenes {
  padding: 0 10px;
}
.scenes .spread {
  height: 54px;
  padding: 0 10px;
}
.scenes b {
  font-size: 16px;
}
.models .panel :deep(.el-table) {
  border: 0;
  border-radius: 0;
}
.models .panel :deep(.el-table td.el-table__cell) {
  height: 48px;
  padding: 4px 0;
}
.models .panel :deep(.el-table th.el-table__cell) {
  padding: 4px 0;
}
.global .el-button,
.heading .el-button {
  height: 36px;
  border-color: #8194ba;
}
@media (max-width: 1199px) {
  .global {
    padding: 12px 16px;
  }
  .global .el-button,
  .heading .el-button {
    height: 40px;
  }
  .models .panel :deep(.el-table td.el-table__cell) {
    height: 54px;
  }
  .scenes {
    padding: 0 6px;
  }
}
@media (max-width: 900px) {
  .heading {
    min-height: 98px;
  }
  .compact-scenes :deep(.el-select__wrapper) {
    min-height: 40px;
  }
}
</style>
