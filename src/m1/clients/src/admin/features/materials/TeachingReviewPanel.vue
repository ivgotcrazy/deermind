<script setup lang="ts">
// 核对清单只作用于当前领域模型版本。点出处联动原页和内容树，处理结果以服务端回读为准。
import { computed, ref, watch } from 'vue';
import { ElButton, ElCollapse, ElCollapseItem, ElEmpty, ElInput, ElTag } from 'element-plus';
import { nodeText, type BookTypes, type Edition } from '../../../shared/book/editions';
import { forEditing, withoutTask, type Selection } from './modelEditing';

type Review = BookTypes['TeachingReview'];
const props = defineProps<{
  edition: Edition;
  tree: Edition;
  selected: string;
  busy: boolean;
  save: (extra: Partial<BookTypes['EditionCommand']>) => Promise<void>;
}>();
const emit = defineEmits<{ close: []; select: [string]; source: [string]; edit: [Selection] }>();
const filter = ref<'pending' | 'done'>('pending');
const choice = ref<'keep' | 'remove' | 'resolve' | 'reopen'>();
const reason = ref('');
const error = ref('');
const saving = ref(false);
const reviews = computed(() => props.edition.reviews ?? []);
const pending = computed(() =>
  reviews.value
    .filter((r) => r.kind !== 'note' && !r.resolution)
    .sort((a, b) => Number(b.kind === 'model') - Number(a.kind === 'model')),
);
const done = computed(() => reviews.value.filter((r) => r.resolution));
const notes = computed(() => reviews.value.filter((r) => r.kind === 'note' && !r.resolution));
const current = computed(() => reviews.value.find((r) => r.key === props.selected));
const draft = computed(() => props.edition.status === 'draft');
const model = computed(() => {
  const value = props.edition.teaching;
  return value && !Array.isArray(value) ? forEditing(value) : undefined;
});
const tasks = computed(
  () => model.value?.tasks.filter((t) => current.value?.task_keys?.includes(t.key)) ?? [],
);
const sources = computed(() => new Map(props.tree.nodes.map((n) => [n.node_id, n])));
const printed = computed(
  () =>
    new Map(
      props.tree.pages.map((p, i) => [
        p.page_id,
        p.printed ? '书页 ' + p.printed : '原页 ' + (i + 1),
      ]),
    ),
);
function sourcePages(item: Review) {
  const pages = new Set(
    (item.node_ids ?? [])
      .flatMap((id) => sources.value.get(id)?.covered_page_ids ?? [])
      .map((id) => printed.value.get(id))
      .filter(Boolean),
  );
  return [...pages].join('、');
}
function open(item: Review) {
  emit('select', item.key);
  if (item.node_ids?.[0]) emit('source', item.node_ids[0]);
}
watch(
  () => props.selected,
  () => {
    choice.value = undefined;
    reason.value = '';
    error.value = '';
  },
);
function start(action: 'keep' | 'remove' | 'resolve' | 'reopen') {
  choice.value = action;
  reason.value = '';
  error.value = '';
}
async function decide(decision: 'kept' | 'resolved' | 'reopen', remove = false) {
  const r = current.value;
  if (!r || saving.value || props.busy) return;
  error.value = '';
  saving.value = true;
  try {
    const extra: Partial<BookTypes['EditionCommand']> = {
      review_key: r.key,
      decision,
      reason: remove ? '已从草稿移出：' + tasks.value[0]?.name : reason.value.trim(),
    };
    if (remove) {
      if (!model.value || tasks.value.length !== 1) throw Error('请先选择要调整的具体任务。');
      extra.teaching = withoutTask(model.value, tasks.value[0]!);
    }
    await props.save(extra);
    choice.value = undefined;
    filter.value = decision === 'reopen' ? 'pending' : 'done';
  } catch (cause) {
    error.value = (cause as Error).message;
  } finally {
    saving.value = false;
  }
}
const bankLink = computed(() => {
  const q = new URLSearchParams({
    textbook: props.edition.textbook_id,
    bank_tree: props.tree.edition_id,
  });
  for (const id of current.value?.node_ids ?? []) q.append('bank_node', id);
  return '/admin/?' + q.toString() + '#textbooks';
});
</script>
<template>
  <section class="review" aria-label="草稿核对">
    <ElButton link type="primary" @click="current ? emit('select', '') : emit('close')">
      {{ current ? '‹ 返回核对清单' : '‹ 返回领域模型' }}
    </ElButton>
    <template v-if="!current">
      <h4>草稿核对</h4>
      <div class="switcher">
        <ElButton
          size="small"
          :aria-pressed="filter === 'pending'"
          :type="filter === 'pending' ? 'primary' : undefined"
          plain
          @click="filter = 'pending'"
          >待处理 {{ pending.length }}</ElButton
        >
        <ElButton
          size="small"
          :aria-pressed="filter === 'done'"
          :type="filter === 'done' ? 'primary' : undefined"
          plain
          @click="filter = 'done'"
          >已处理 {{ done.length }}</ElButton
        >
      </div>
      <ul>
        <li v-for="r in filter === 'pending' ? pending : done" :key="r.key">
          <strong>{{ r.title }}</strong>
          <div class="meta">
            {{
              r.resolution
                ? r.resolution === 'kept'
                  ? '已保留现状'
                  : '已解决'
                : r.kind === 'model'
                  ? '发布前处理'
                  : '题目核对'
            }}
            <span v-if="sourcePages(r)"> · {{ sourcePages(r) }}</span>
          </div>
          <ElButton link type="primary" @click="open(r)">{{
            r.resolution ? '查看记录' : r.node_ids?.length ? '核对原页' : '查看并处理'
          }}</ElButton>
        </li>
      </ul>
      <ElEmpty
        v-if="!(filter === 'pending' ? pending : done).length"
        :image-size="42"
        :description="filter === 'pending' ? '没有待处理事项' : '暂无处理记录'"
      />
      <ElCollapse v-if="notes.length"
        ><ElCollapseItem :title="'解析备注（' + notes.length + '）'">
          <div v-for="n in notes" :key="n.key" class="note">
            <ElButton link @click="open(n)">{{ n.title }}</ElButton>
          </div>
        </ElCollapseItem></ElCollapse
      >
    </template>
    <template v-else>
      <h4>{{ current.title }}</h4>
      <div class="meta">
        {{ sourcePages(current) }}
        <span v-if="current.kind === 'model' && !current.resolution"> · 发布前处理</span>
      </div>
      <p class="detail">{{ current.detail }}</p>
      <div v-if="current.node_ids?.length" class="sources">
        <b>教材出处</b>
        <ElButton
          v-for="id in current.node_ids"
          :key="id"
          link
          type="primary"
          @click="emit('source', id)"
        >
          {{ (sources.get(id) && nodeText(sources.get(id)!))?.slice(0, 50) || '查看教材节点' }}
        </ElButton>
      </div>
      <div v-if="tasks.length" class="objects">
        <b>关联知识与任务</b>
        <div v-for="t in tasks" :key="t.key">
          <ElButton
            v-if="t.knowledge_key"
            link
            type="primary"
            @click="emit('edit', { kind: 'knowledge', key: t.knowledge_key })"
          >
            {{ model?.knowledge.find((k) => k.key === t.knowledge_key)?.name }}
          </ElButton>
          <ElButton link type="primary" @click="emit('edit', { kind: 'tasks', key: t.key })">{{
            t.name
          }}</ElButton>
        </div>
      </div>
      <a v-if="current.kind === 'item'" :href="bankLink" target="_blank" rel="noopener"
        >在课程题库核对原题 ↗</a
      >
      <p v-if="error" role="alert" class="error">{{ error }}</p>
      <div v-if="current.resolution" class="record" role="status">
        <ElTag type="success">{{ current.resolution === 'kept' ? '已保留现状' : '已解决' }}</ElTag>
        <p v-if="current.reason">{{ current.reason }}</p>
        <small v-if="current.reviewed_at"
          >{{ new Date(current.reviewed_at).toLocaleString('zh-CN') }} · 管理员
          {{ current.reviewed_by }}</small
        >
        <ElButton
          v-if="draft && choice !== 'reopen'"
          :disabled="saving || busy"
          link
          @click="start('reopen')"
          >重新打开</ElButton
        >
        <div v-if="draft && choice === 'reopen'" class="confirm">
          <label
            >重新核对的原因<ElInput v-model="reason" type="textarea" :rows="2" maxlength="500"
          /></label>
          <ElButton :disabled="!reason.trim() || busy" :loading="saving" @click="decide('reopen')"
            >确认重新打开</ElButton
          >
          <ElButton :disabled="saving" @click="choice = undefined">取消</ElButton>
        </div>
      </div>
      <template v-else-if="draft && current.kind !== 'note'">
        <p v-if="current.reviewed_at" class="meta">已重新打开 · {{ current.reason }}</p>
        <div v-if="choice === 'remove'" class="confirm">
          <p>
            确认从此版草稿移出「{{ tasks[0]?.name }}」{{
              tasks[0]?.knowledge_key ? '及对应知识' : ''
            }}和该任务的配题？教材原文仍可查阅。
          </p>
          <ElButton type="danger" :loading="saving" @click="decide('resolved', true)"
            >确认移出并完成核对</ElButton
          >
          <ElButton :disabled="saving" @click="choice = undefined">取消</ElButton>
        </div>
        <div v-else-if="choice === 'keep' || choice === 'resolve'" class="confirm">
          <label
            >{{ choice === 'keep' ? '保留理由' : '处理说明'
            }}<ElInput
              v-model="reason"
              type="textarea"
              :rows="2"
              maxlength="500"
              placeholder="简述核对依据或已做的修改"
          /></label>
          <ElButton
            type="primary"
            :disabled="!reason.trim() || busy"
            :loading="saving"
            @click="decide(choice === 'keep' ? 'kept' : 'resolved')"
            >{{ choice === 'keep' ? '保留并完成核对' : '完成核对' }}</ElButton
          >
          <ElButton :disabled="saving" @click="choice = undefined">取消</ElButton>
        </div>
        <div v-else class="actions">
          <ElButton type="primary" plain :disabled="saving || busy" @click="start('resolve')"
            >确认已解决</ElButton
          >
          <ElButton :disabled="saving || busy" @click="start('keep')">保留现状…</ElButton>
          <ElButton
            v-if="current.kind === 'model' && tasks.length === 1"
            link
            type="danger"
            :disabled="saving || busy"
            @click="start('remove')"
            >{{ tasks[0]?.knowledge_key ? '移出这组知识和任务' : '移出这项任务' }}</ElButton
          >
        </div>
      </template>
    </template>
  </section>
</template>
<style scoped>
.review {
  min-width: 0;
  overflow-wrap: anywhere;
}
.review h4 {
  font-size: 16px;
  line-height: 1.5;
  margin: 12px 0 6px;
}
.switcher,
.actions,
.confirm {
  margin: 14px 0;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.switcher :deep(.el-button),
.actions :deep(.el-button),
.confirm :deep(.el-button) {
  margin: 0;
}
.review ul {
  list-style: none;
  margin: 0;
  padding: 0;
}
.review li,
.note {
  padding: 10px 0;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.meta,
.record small {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  margin: 4px 0;
}
.detail,
.confirm p {
  line-height: 1.65;
}
.sources,
.objects,
.objects > div,
.record {
  display: grid;
  justify-items: start;
  gap: 6px;
  margin: 12px 0;
}
.sources :deep(.el-button),
.objects :deep(.el-button),
.note :deep(.el-button) {
  white-space: normal;
  height: auto;
  text-align: left;
  line-height: 1.5;
  margin: 0;
}
.objects {
  background: var(--el-fill-color-light);
  padding: 12px;
  border-radius: 4px;
}
.objects > div {
  margin: 0;
}
.confirm label {
  width: 100%;
}
.confirm p {
  margin: 0;
  width: 100%;
}
.error {
  color: var(--el-color-danger);
}
</style>
