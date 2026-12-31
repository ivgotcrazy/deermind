<script setup lang="ts">
// 编辑教材树草稿，按父节点维护同级顺序，并在保存成功后同步选择。
import { allowDiscard } from '../domain/catalogDisplay';
import { useEventListener } from '@vueuse/core';
import { computed, nextTick, ref, watch } from 'vue';
import {
  ElTree,
  ElButton,
  ElForm,
  ElFormItem,
  ElInput,
  ElSelect,
  ElOption,
  ElMessageBox,
  ElRadioGroup,
  ElRadioButton,
} from 'element-plus';
import {
  outline,
  nodeKinds,
  type Edition,
  type Node,
  type BookSession,
} from '../../../shared/book/editions';
import {
  bookOutline,
  reviewOutline,
  referenceClip,
  sourceClip,
  type SourceCheck,
  type ReviewRow,
  type BookRow,
  type PageClip,
} from './bookOutline';
import BookSourceChecks from './BookSourceChecks.vue';
import BookNodeDetail from './BookNodeDetail.vue';
import BookClipEditor from './BookClipEditor.vue';
const props = defineProps<{
  edition: Edition;
  session: BookSession;
  selected: string;
  busy: boolean;
  activeCheck: string;
  cropHost?: HTMLElement;
  save: (nodes: Node[], reviewKey?: string, target?: string) => Promise<void>;
}>();
const emit = defineEmits<{
  select: [string];
  page: [string];
  locate: [SourceCheck];
  compare: [SourceCheck];
  correct: [SourceCheck];
  decide: [SourceCheck, 'kept' | 'reopen'];
}>();
const outlineData = computed(() => bookOutline(props.edition.nodes));
const records = ref(false);
const onlyPending = ref(false);
const pageNames = computed(
  () =>
    new Map(
      props.edition.pages.map((p, i) => [
        p.page_id,
        p.printed ? '第 ' + p.printed + ' 页' : '原件第 ' + (i + 1) + ' 页',
      ]),
    ),
);
function directoryNote(row: BookRow) {
  if (row.node.node_kind === 'section') {
    const numbers = props.edition.pages
      .filter((p) => row.node.covered_page_ids.includes(p.page_id))
      .map((p) => p.printed);
    if (numbers.length && numbers.every(Boolean)) {
      const contiguous = numbers.every(
        (n, i) => i === 0 || Number(n) === Number(numbers[i - 1]) + 1,
      );
      if (numbers.length === 1) return '第 ' + numbers[0] + ' 页';
      if (contiguous) return '第 ' + numbers[0] + '–' + numbers.at(-1) + ' 页';
    }
  }
  if (
    row.children.length &&
    row.children.every((c) => ['subquestion', 'exercise', 'example'].includes(c.node.node_kind))
  )
    return row.children.length + ' 题';
  return '';
}
// 筛选只裁剪展示树，保留待核对项的整个祖先路径，不改动草稿节点。
function pendingBranches(items: ReviewRow[]): ReviewRow[] {
  return items
    .filter((item) => item.pending.length)
    .map((item) => ({ ...item, children: pendingBranches(item.children) }));
}
const rows = computed(() => {
  const all = reviewOutline(
    outlineData.value.roots,
    props.edition,
    records.value,
    props.activeCheck,
  );
  return onlyPending.value ? pendingBranches(all) : all;
});
const currentRow = computed(() => outlineData.value.byId.get(props.selected));
function reviewNodeName(id?: string | null) {
  const byId = outlineData.value.byId;
  const row = id ? byId.get(id) : undefined;
  if (!row) return;
  for (let parent = row.node.parent_id; parent;) {
    const owner = byId.get(parent);
    if (!owner || owner.directory) break;
    if (['exercise', 'example'].includes(owner.node.node_kind))
      return owner.label + ' › ' + row.label;
    parent = owner.node.parent_id;
  }
  return row.label;
}
// 从核对入口定位题内公式时，目录高亮承载它的题目。
const visibleSelection = computed(() => {
  if (props.activeCheck) return 'check:' + props.activeCheck;
  let row = outlineData.value.byId.get(props.selected);
  for (let p = row?.node.parent_id; p;) {
    const parent = outlineData.value.byId.get(p);
    if (!parent) break;
    if (!parent.directory) row = parent;
    p = parent.node.parent_id;
  }
  return row?.id;
});
const expanded = computed(() => {
  const path = new Set(rows.value.map((root) => root.id));
  let first: BookRow | undefined = [...outlineData.value.byId.values()].find(
    (r) => r.node.node_kind === 'section',
  );
  while (first) {
    path.add(first.id);
    first = first.node.parent_id ? outlineData.value.byId.get(first.node.parent_id) : undefined;
  }
  return [...path];
});
const treeControl = ref<InstanceType<typeof ElTree>>();
function showCheck(key: string) {
  // 等子树和展开的说明完成排版，标题上方留一行给所属节点。
  requestAnimationFrame(() => {
    if (!key || key !== props.activeCheck) return;
    const el = treeControl.value?.$el as HTMLElement | undefined;
    const card = el?.querySelector<HTMLElement>('.tree-check.opened');
    if (!el || !card) return;
    const bounds = el.getBoundingClientRect();
    const offset = Math.min(42, Math.max(0, bounds.height - card.offsetHeight - 8));
    el.scrollTop += card.getBoundingClientRect().top - bounds.top - offset;
    // 断线提示会压缩视口，滚动到末项时还需要让外层页面露出核对操作。
    if (card.getBoundingClientRect().bottom > window.innerHeight)
      card.scrollIntoView({ block: 'nearest' });
  });
}
function locate(check: SourceCheck) {
  emit('locate', check);
  showCheck(check.key);
}
watch(
  [visibleSelection, treeControl, rows],
  async ([id, tree]) => {
    if (!id || !tree) return;
    tree.setCurrentKey(id);
    const current = tree.getNode(id);
    for (let p = current?.parent; p?.level; p = p.parent) p.expand();
    await nextTick();
    if (props.activeCheck) {
      showCheck(props.activeCheck);
      return;
    }
    const el = tree.$el as HTMLElement;
    const row = el.querySelector<HTMLElement>('.is-current > .el-tree-node__content');
    if (row) {
      const bounds = el.getBoundingClientRect(),
        box = row.getBoundingClientRect();
      if (box.top < bounds.top) el.scrollTop += box.top - bounds.top;
      else if (box.bottom > bounds.bottom) el.scrollTop += box.bottom - bounds.bottom;
    }
  },
  { flush: 'post' },
);
const detailId = ref(''),
  shortTitle = ref(''),
  teachingRole = ref(''),
  clip = ref<PageClip>();
const detail = computed(() => outlineData.value.byId.get(detailId.value));
function choose(
  item: ReviewRow,
  treeNode: { expanded: boolean; expand: () => void; collapse: () => void },
) {
  if (item.check) {
    locate(item.check);
    return;
  }
  if (!item.row) return;
  emit('select', item.id);
  if (!item.row.directory) detailId.value = item.id;
  else if (treeNode.expanded) treeNode.collapse();
  else treeNode.expand();
}
const open = ref(false),
  mode = ref<'edit' | 'add'>('edit'),
  place = ref<'child' | 'sibling'>('child');
const draft = ref<Node>(),
  base = ref<Node>(),
  text = ref(''),
  structure = ref(''),
  error = ref(''),
  saving = ref(false);
const editable = computed(() => props.edition.status === 'draft');
watch(
  () => props.edition.edition_id,
  () => {
    open.value = false;
    detailId.value = '';
    records.value = false;
    onlyPending.value = false;
  },
);
const correcting = ref('');
const reference = computed(() =>
  referenceClip(props.edition.source_checks?.find((c) => c.key === correcting.value)),
);
const adjustClip = ref(false);
let initialDraft = '';
function snapshot() {
  return JSON.stringify([
    place.value,
    draft.value,
    text.value,
    shortTitle.value,
    teachingRole.value,
    structure.value,
    clip.value,
  ]);
}
async function closeEditor() {
  if (saving.value) return;
  if (snapshot() !== initialDraft && !(await allowDiscard())) return;
  open.value = false;
}
useEventListener(window, 'beforeunload', (event) => {
  if (open.value && snapshot() !== initialDraft) event.preventDefault();
});

function adjust(id: string) {
  start('edit', id);
  adjustClip.value = true;
}
function start(type: 'edit' | 'add', id = props.selected, pageId = '', reviewKey = '') {
  const node = outlineData.value.byId.get(id)?.node;
  if (!node) return;
  correcting.value = reviewKey;
  adjustClip.value = !!reference.value;
  mode.value = type;
  base.value = node;
  detailId.value = '';
  place.value = 'child';
  error.value = '';
  draft.value =
    type === 'edit'
      ? JSON.parse(JSON.stringify(node))
      : {
          node_id: crypto.randomUUID(),
          parent_id: node.node_id,
          node_kind: 'paragraph',
          sibling_order: 1,
          content: null,
          covered_page_ids: pageId ? [pageId] : [...node.covered_page_ids],
        };
  text.value = String(draft.value?.content?.text ?? '');
  shortTitle.value = String(draft.value?.content?.short_title ?? '');
  teachingRole.value = String(draft.value?.content?.teaching_role ?? '');
  clip.value = draft.value ? sourceClip(draft.value) : undefined;
  structure.value = draft.value?.content?.structure
    ? JSON.stringify(draft.value.content.structure, null, 2)
    : '';
  initialDraft = snapshot();
  open.value = true;
}
async function submit() {
  if (!draft.value || !base.value || saving.value) return;
  saving.value = true;
  error.value = '';
  try {
    const value = { ...draft.value },
      nodes = props.edition.nodes.map((n) => ({ ...n }));
    const content = { ...value.content };
    if (
      teachingRole.value &&
      ['paragraph', 'example', 'exercise', 'solution', 'subquestion'].includes(value.node_kind)
    )
      content.teaching_role = teachingRole.value;
    else delete content.teaching_role;
    if (!shortTitle.value.trim() && text.value.trim().length > 26)
      throw Error('请用短标题概括这段内容。');
    if (shortTitle.value.trim()) content.short_title = shortTitle.value.trim();
    else delete content.short_title;
    if (clip.value) content.source_clip = { page_id: clip.value.page_id, box: clip.value.box };
    else delete content.source_clip;
    if (text.value.trim()) content.text = text.value;
    else delete content.text;
    if (structure.value.trim()) {
      const parsed = JSON.parse(structure.value);
      if (!parsed || Array.isArray(parsed) || typeof parsed !== 'object')
        throw Error('结构化内容须为对象。');
      content.structure = parsed;
    } else delete content.structure;
    value.content = Object.keys(content).length ? content : null;
    if (mode.value === 'edit') nodes[nodes.findIndex((n) => n.node_id === value.node_id)] = value;
    else {
      value.parent_id = place.value === 'child' ? base.value.node_id : base.value.parent_id;
      value.sibling_order =
        place.value === 'child'
          ? Math.max(
              0,
              ...nodes.filter((n) => n.parent_id === value.parent_id).map((n) => n.sibling_order),
            ) + 1
          : base.value.sibling_order + 1;
      for (const n of nodes)
        if (n.parent_id === value.parent_id && n.sibling_order >= value.sibling_order)
          n.sibling_order++;
      nodes.push(value);
    }
    await props.save(nodes, correcting.value, value.node_id);
    open.value = false;
    if (!correcting.value) emit('select', value.node_id);
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    saving.value = false;
  }
}
async function remove(id = props.selected) {
  const node = outlineData.value.byId.get(id)?.node;
  if (!node?.parent_id) return;
  // 目录按父节点先行的顺序展开，一次遍历即可得到确认框和删除操作共用的整个子树。
  const ids = new Set([node.node_id]);
  for (const row of outline(props.edition.nodes))
    if (row.node.parent_id && ids.has(row.node.parent_id)) ids.add(row.node.node_id);
  try {
    await ElMessageBox.confirm(
      '教材内容 v' +
        props.edition.number +
        ' · ' +
        node.covered_page_ids
          .map((id) => pageNames.value.get(id))
          .filter(Boolean)
          .join('、') +
        '。将删除「' +
        (reviewNodeName(node.node_id) || node.node_kind) +
        '」及其 ' +
        (ids.size - 1) +
        ' 个子节点。',
      '删除内容节点',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消', autofocus: false },
    );
  } catch {
    return;
  }
  try {
    await props.save(props.edition.nodes.filter((n) => !ids.has(n.node_id)));
    detailId.value = '';
    emit('select', node.parent_id);
  } catch (e) {
    error.value = (e as Error).message;
  }
}
const editor = ref<HTMLElement>();
watch(open, async (visible) => {
  if (!visible) return;
  await nextTick();
  editor.value?.focus({ preventScroll: true });
});
defineExpose({ start, editing: open, cropping: computed(() => open.value && adjustClip.value) });
</script>
<template>
  <div v-if="!open && edition.source_checks?.length" class="record-control">
    <ElButton
      link
      type="primary"
      :aria-pressed="onlyPending"
      @click="
        onlyPending = !onlyPending;
        records = false;
      "
      >{{ onlyPending ? '显示全部节点' : '只看待核对' }}</ElButton
    >
    <ElButton
      link
      :aria-pressed="records"
      @click="
        records = !records;
        onlyPending = false;
      "
      >{{ records ? '收起已核对记录' : '显示已核对记录' }}</ElButton
    >
  </div>
  <ElTree
    v-show="!open"
    ref="treeControl"
    aria-label="教材内容"
    :empty-text="onlyPending ? '当前没有待核对项' : '暂无内容'"
    :data="rows"
    node-key="id"
    :current-node-key="visibleSelection"
    :indent="12"
    highlight-current
    :default-expanded-keys="expanded"
    :expand-on-click-node="false"
    @node-click="choose"
  >
    <template #default="{ data, node: treeNode }">
      <BookSourceChecks
        v-if="data.check"
        :check="data.check"
        :page="pageNames.get(data.check.page_id) || '原页'"
        :node-name="reviewNodeName(data.check.node_id)"
        :expanded="activeCheck === data.check.key"
        :editable="editable"
        :busy="busy"
        @locate="locate(data.check)"
        @compare="emit('compare', data.check)"
        @reveal="showCheck(data.check.key)"
        @close="emit('select', selected)"
        @correct="emit('correct', data.check)"
        @decide="(decision) => emit('decide', data.check, decision)"
      />
      <template v-else>
        <span class="node-kind">{{ data.row.kind }}</span>
        <span
          class="node-label"
          :data-node-id="data.id"
          :class="{ directory: data.row.directory }"
          :title="data.label"
          >{{ data.label }}</span
        >
        <ElButton
          v-if="data.pending.length && (!treeNode.expanded || !data.row.directory)"
          class="check-badge"
          size="small"
          type="warning"
          plain
          :aria-label="data.label + '，待核对 ' + data.pending.length + ' 项'"
          @click.stop="emit('locate', data.pending[0])"
          >待核对 {{ data.pending.length }}</ElButton
        >
        <span v-else-if="!data.row.directory" class="open-detail" aria-hidden="true">›</span>
        <span v-else-if="!editable || data.id !== selected" class="directory-note">{{
          directoryNote(data.row)
        }}</span>
        <span v-if="editable && data.id === selected && data.row.directory" class="node-actions">
          <ElButton link type="primary" :disabled="busy" @click.stop="start('edit', data.id)"
            >编辑</ElButton
          >
          <ElButton link type="primary" :disabled="busy" @click.stop="start('add', data.id)"
            >添加</ElButton
          >
          <ElButton
            link
            type="danger"
            :disabled="busy || !data.row.node.parent_id"
            @click.stop="remove(data.id)"
            >删除</ElButton
          >
        </span>
      </template>
    </template>
  </ElTree>
  <section v-if="!open && currentRow && !activeCheck" class="node-preview">
    <strong>{{ currentRow.kind }} · {{ currentRow.label }}</strong>
    <div>
      <ElButton v-if="!currentRow.directory" link type="primary" @click="detailId = currentRow.id"
        >查看详情</ElButton
      >
      <ElButton v-if="editable" :disabled="busy" @click="start('edit', currentRow.id)"
        >编辑内容</ElButton
      >
      <ElButton
        v-if="editable && sourceClip(currentRow.node)"
        :disabled="busy"
        @click="adjust(currentRow.id)"
        >调整选区</ElButton
      >
    </div>
  </section>
  <BookNodeDetail
    v-if="detail"
    :row="detail"
    :edition="edition"
    :session="session"
    :editable="editable && !busy"
    @close="detailId = ''"
    @page="
      (id) => {
        detailId = '';
        emit('page', id);
      }
    "
    @edit="(id) => start('edit', id)"
    @add="(id) => start('add', id)"
    @remove="remove"
  />
  <p v-if="error && !open" role="alert">{{ error }}</p>
  <section
    v-if="open && draft"
    ref="editor"
    class="node-editor"
    tabindex="-1"
    aria-labelledby="node-heading"
    @keydown.esc.stop="!$event.defaultPrevented && closeEditor()"
  >
    <h3 id="node-heading">{{ mode === 'add' ? '新增节点' : '编辑节点' }}</h3>
    <ElForm label-position="top">
      <ElFormItem v-if="mode === 'add'" label="添加位置"
        ><ElRadioGroup v-model="place"
          ><ElRadioButton value="child">子节点</ElRadioButton
          ><ElRadioButton value="sibling" :disabled="!base?.parent_id"
            >同级节点</ElRadioButton
          ></ElRadioGroup
        ></ElFormItem
      >
      <ElFormItem label="类型"
        ><ElSelect v-model="draft.node_kind" :disabled="!draft.parent_id"
          ><ElOption
            v-for="(label, key) in nodeKinds"
            :key="key"
            :label="label"
            :value="key"
            :disabled="key === 'book'" /></ElSelect
      ></ElFormItem>
      <ElFormItem
        v-if="
          ['paragraph', 'example', 'exercise', 'solution', 'subquestion'].includes(draft.node_kind)
        "
        label="教学性质"
      >
        <ElSelect v-model="teachingRole" clearable placeholder="沿用节点类型"
          ><ElOption label="原理讲解" value="principle" /><ElOption
            label="开放提问"
            value="open_question"
        /></ElSelect>
      </ElFormItem>
      <ElFormItem label="目录短标题"
        ><ElInput
          v-model="shortTitle"
          :maxlength="40"
          placeholder="用短语概括本节点，如“把 4/5 张纸平分成两份”"
      /></ElFormItem>
      <ElFormItem label="正文"><ElInput v-model="text" type="textarea" :rows="4" /></ElFormItem>
      <ElFormItem
        v-if="structure || ['table', 'chart', 'formula', 'diagram'].includes(draft.node_kind)"
        label="结构化内容（JSON）"
        ><ElInput v-model="structure" type="textarea" :rows="3"
      /></ElFormItem>
      <ElFormItem label="来源页"
        ><ElSelect v-model="draft.covered_page_ids" multiple
          ><ElOption
            v-for="(p, i) in edition.pages"
            :key="p.page_id"
            :value="p.page_id"
            :label="p.printed ? '书页 ' + p.printed : '原页 ' + (i + 1)" /></ElSelect
      ></ElFormItem>
      <ElFormItem label="原图选区">
        <p v-if="adjustClip">在教材原页上调整选区，保存节点后生效。</p>
        <Teleport :to="cropHost ?? 'body'" :disabled="!adjustClip || !cropHost">
          <BookClipEditor
            v-model="clip"
            v-model:adjust="adjustClip"
            :reference="reference"
            :edition="edition"
            :session="session"
            :pages="draft.covered_page_ids" /></Teleport
      ></ElFormItem>
    </ElForm>
    <p v-if="error" role="alert">{{ error }}</p>
    <footer>
      <ElButton :disabled="saving" @click="closeEditor">取消</ElButton
      ><ElButton type="primary" :loading="saving" @click="submit">{{
        correcting ? '保存并完成核对' : '保存节点'
      }}</ElButton>
    </footer>
  </section>
</template>
<style scoped>
.node-editor {
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
}
.node-editor h3,
.node-editor footer {
  padding: 12px 16px;
  margin: 0;
  flex: none;
}
.node-editor h3 {
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.node-editor footer {
  text-align: right;
  border-top: 1px solid var(--el-border-color-lighter);
}
.node-editor > .el-form {
  overflow: auto;
  min-height: 0;
  flex: 1;
  padding: 16px;
  overscroll-behavior: contain;
}
.node-editor [role='alert'] {
  margin: 8px 16px;
  color: var(--el-color-danger);
}

.node-preview {
  padding: 14px 18px;
  border-top: 1px solid var(--color-line);
  max-height: 30%;
  overflow: auto;
}
.node-preview div {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 8px;
}
.node-preview .el-button {
  margin: 0;
}
.record-control {
  position: absolute;
  right: 12px;
  top: 14px;
  display: flex;
  justify-content: flex-end;
  margin-bottom: 3px;
}
.check-badge {
  flex: none;
  margin: 0 3px 0 auto;
  height: 22px;
  padding-inline: 5px;
}
.node-actions {
  display: flex;
  gap: 6px;
  flex: 0 0 auto;
  margin-left: auto;
  padding-left: 6px;
}
.el-tree :deep(.el-tree-node.is-current > .el-tree-node__content) {
  border-radius: 6px;
  background: var(--admin-selected);
  color: var(--el-color-primary);
}
.node-label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.directory {
  font-weight: 600;
}
.node-kind {
  flex: none;
  color: var(--el-text-color-secondary);
  font-size: 12px;
  padding: 0 4px;
  line-height: 18px;
  border-radius: 3px;
  background: #edf3fc;
  color: #416094;
  margin-right: 6px;
}
.open-detail {
  margin-left: auto;
  padding: 0 7px;
  color: var(--el-text-color-secondary);
}
.directory-note {
  margin-left: auto;
  flex: none;
  color: var(--el-text-color-secondary);
  font-size: 12px;
  padding-right: 6px;
}
.el-tree :deep(.el-tree-node__content) {
  min-width: 0;
  min-height: 34px;
  height: auto;
  padding-block: 2px;
}
.el-tree {
  max-height: 60vh;
  overflow: auto;
  overflow-anchor: none;
}
.el-tree :deep(.el-tree-node__label) {
  overflow: hidden;
  text-overflow: ellipsis;
}
/* 核对卡仍挂在对应题下，展开的正文使用列宽，避免深层节点缩进挤窄说明。 */
.el-tree :deep(.el-tree-node__content:has(> .tree-check.opened)) {
  padding-inline: 6px !important;
  background: transparent;
}
.el-tree :deep(.el-tree-node__content:has(> .tree-check.opened) > .el-tree-node__expand-icon) {
  display: none;
}
@media (max-width: 520px) {
  .record-control {
    position: static;
    padding: 0 12px;
    flex-wrap: wrap;
  }
  .node-actions {
    gap: 2px;
  }
  .node-actions .el-button {
    margin: 0;
  }
}
</style>
