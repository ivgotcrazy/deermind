<script setup lang="ts">
// 核对清单只作用于当前领域模型版本。点出处联动原页和内容树，处理结果以服务端回读为准。
import { computed, ref, watch } from 'vue';
import { ElButton, ElInput, ElTag } from 'element-plus';
import { nodeKinds, type BookTypes, type Edition } from '../../../shared/book/editions';
import {
  coverageSources,
  forEditing,
  reviewTitle,
  removalIssue,
  knowledgeTasks,
  withoutTask,
  type Selection,
  type TaskSources,
} from './modelEditing';

type Review = BookTypes['TeachingReview'];
const props = defineProps<{
  edition: Edition;
  tree: Edition;
  review: Review;
  sourceName: (id: string) => string;
  formatReason: (text: string) => string;
  ownerKey?: string;
  expanded: boolean;
  busy: boolean;
  save?: (extra: Partial<BookTypes['EditionCommand']>) => Promise<void>;
}>();
const emit = defineEmits<{
  toggle: [];
  source: [string];
  edit: [Selection];
  correct: [];
  supplement: [kind: 'knowledge' | 'composite', sources: TaskSources];
}>();
const choice = ref<'keep' | 'remove' | 'resolve' | 'reopen'>();
const reason = ref('');
const error = ref('');
const saving = ref(false);
const current = computed(() => props.review);
const draft = computed(() => props.edition.status === 'draft' && !!props.save);
const model = computed(() => {
  const value = props.edition.teaching;
  return value && !Array.isArray(value) ? forEditing(value) : undefined;
});
const tasks = computed(
  () => model.value?.tasks.filter((t) => current.value?.task_keys?.includes(t.key)) ?? [],
);
// 联合核对项不可通过移除任一成员直接关闭，单项也须精确对应到当前任务。
const owner = computed(() => tasks.value.find((t) => t.key === props.ownerKey));
const removable = computed(
  () => current.value.kind === 'model' && current.value.task_keys.length === 1 && owner.value,
);
const issue = computed(() =>
  model.value && owner.value ? removalIssue(model.value, owner.value) : '',
);
// 只有未挂任务的教学缺口可以就地补建。已关联的合并争议仍从任务本身编辑。
const supplement = computed(() => {
  const r = current.value;
  return r.kind === 'model' && !r.task_keys.length && r.category === 'coverage' && !r.resolution
    ? coverageSources(props.tree.nodes, r.node_ids)
    : undefined;
});
const sources = computed(() => new Map(props.tree.nodes.map((n) => [n.node_id, n])));
const title = computed(() =>
  reviewTitle(current.value.title, current.value.node_ids, (id) =>
    sources.value.has(id) ? props.sourceName(id) : undefined,
  ),
);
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
watch(
  () => [props.review.key, props.expanded],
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
  if (!props.save || saving.value || props.busy) return;
  error.value = '';
  saving.value = true;
  try {
    const extra: Partial<BookTypes['EditionCommand']> = {
      review_key: r.key,
      decision,
      reason: remove ? '已从草稿移出：' + owner.value?.name : reason.value.trim(),
    };
    if (remove) {
      if (!model.value || !removable.value) throw Error('请先选择要调整的具体任务。');
      extra.teaching = withoutTask(model.value, removable.value);
    }
    await props.save(extra);
    choice.value = undefined;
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
  <article class="review" :data-review-key="current.key">
    <div class="summary">
      <ElButton class="review-title" link :aria-expanded="expanded" @click="emit('toggle')">{{
        title
      }}</ElButton>
      <ElTag
        size="small"
        effect="plain"
        :type="current.resolution ? 'success' : current.kind === 'note' ? 'info' : 'warning'"
        >{{
          current.resolution
            ? '已处理'
            : current.kind === 'model'
              ? '发布前处理'
              : current.kind === 'item'
                ? '题目核对'
                : '备注'
        }}</ElTag
      >
    </div>
    <div v-if="expanded" class="body">
      <div class="meta">
        {{ sourcePages(current) }}
      </div>
      <p class="detail">{{ formatReason(current.detail) }}</p>
      <div
        v-for="k in model?.knowledge.filter((x) => current.knowledge_keys?.includes(x.key))"
        :key="k.key"
      >
        <ElButton link type="primary" @click="emit('edit', { kind: 'knowledge', key: k.key })">{{
          k.name
        }}</ElButton>
      </div>
      <div v-if="current.node_ids?.length" class="sources">
        <b>教材出处</b>
        <ElButton
          v-for="id in current.node_ids"
          :key="id"
          link
          type="primary"
          @click="emit('source', id)"
        >
          对照原页 ·
          {{
            sources.get(id)?.content?.short_title ||
            (sources.get(id) && nodeKinds[sources.get(id)!.node_kind]) ||
            '教材节点'
          }}
        </ElButton>
      </div>
      <div v-if="tasks.some((t) => t.key !== ownerKey)" class="objects">
        <b>同一事项涉及的其他任务</b>
        <div v-for="t in tasks.filter((t) => t.key !== ownerKey)" :key="t.key">
          <ElButton link type="primary" @click="emit('edit', { kind: 'tasks', key: t.key })">{{
            t.name
          }}</ElButton>
        </div>
      </div>
      <a v-if="current.kind === 'item'" :href="bankLink" target="_blank" rel="noopener"
        >查看这处原文的题目 ↗</a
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
        <div v-if="choice === 'remove' && removable && model" class="confirm">
          <p v-if="issue" role="alert" class="error">{{ issue }}</p>
          <p v-else>
            仅移出「{{ removable.name }}」，教材原文仍可查阅。
            <span v-if="removable.knowledge_key"
              >原知识将保留
              {{ knowledgeTasks(model, removable.knowledge_key).direct.length - 1 }}
              项直接考查任务。</span
            >
          </p>
          <ElButton
            v-if="!issue"
            type="danger"
            :disabled="busy"
            :loading="saving"
            @click="decide('resolved', true)"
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
          <div v-if="supplement" class="supplement">
            <span>确认有遗漏时，可带入教材出处补建。保存后请另行完成核对。</span>
            <ElButton
              type="primary"
              plain
              :disabled="saving || busy"
              @click="emit('supplement', 'knowledge', supplement)"
              >补建知识理解任务</ElButton
            >
            <ElButton
              :disabled="saving || busy"
              @click="emit('supplement', 'composite', supplement)"
              >补建知识运用任务</ElButton
            >
          </div>
          <ElButton
            v-if="ownerKey && current.kind === 'model'"
            type="primary"
            :disabled="saving || busy"
            @click="emit('correct')"
            >编辑任务</ElButton
          >
          <p
            v-if="current.category === 'missing_understanding' && !current.allowed_actions?.length"
            role="status"
          >
            请在对应知识的「直接考查」中补建知识理解任务，保存后再核对。
          </p>
          <ElButton
            v-if="current.allowed_actions?.includes('resolved')"
            type="primary"
            plain
            :disabled="saving || busy"
            @click="start('resolve')"
            >确认已解决</ElButton
          >
          <ElButton
            v-if="current.allowed_actions?.includes('kept')"
            :disabled="saving || busy"
            @click="start('keep')"
            >保留现状…</ElButton
          >
          <ElButton
            v-if="removable"
            link
            type="danger"
            :disabled="saving || busy"
            @click="start('remove')"
            >移出这项任务</ElButton
          >
        </div>
      </template>
    </div>
  </article>
</template>
<style scoped>
.review {
  min-width: 0;
  overflow-wrap: anywhere;
}
.summary {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 4px 10px;
}
.review {
  border-left: 3px solid var(--el-border-color);
  padding: 8px 12px;
  margin: 6px 0;
}
.review:has([aria-expanded='true']) {
  background: var(--el-fill-color-lighter);
  border-left-color: var(--el-color-warning);
}
.review-title.el-button {
  white-space: normal;
  height: auto;
  text-align: left;
  line-height: 1.55;
  font-weight: 600;
  padding: 2px 0;
}
.actions,
.supplement,
.confirm {
  margin: 14px 0;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.supplement {
  width: 100%;
  margin: 0 0 4px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color);
}
.supplement span {
  flex-basis: 100%;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.6;
}
.actions :deep(.el-button),
.confirm :deep(.el-button) {
  margin: 0;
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
.objects :deep(.el-button) {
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
