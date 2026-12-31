<script setup lang="ts">
// 相邻段落的教学作用须人工辨认。按点击顺序组成题面，显式点选各条原解。
import { computed, onBeforeUnmount, ref } from 'vue';
import { ElButton, ElFormItem, ElOption, ElSelect } from 'element-plus';
import { get } from '../../../shared/api/http';
import {
  editionPath,
  nodeText,
  nodeKinds,
  outline,
  type BookSession,
  type BookTypes,
  type Node,
} from '../../../shared/book/editions';
const props = defineProps<{ book: string; tree: string; session: BookSession }>();
const emit = defineEmits<{ create: [BookTypes['BankItemView']['content']] }>();
const options = ref<{ node: Node; label: string }[]>([]);
const promptIds = ref<string[]>([]),
  solutionIds = ref<string[]>([]),
  open = ref(false),
  error = ref('');
const request = new AbortController();
const byId = computed(() => new Map(options.value.map((o) => [o.node.node_id, o.node])));
const face = computed(() =>
  promptIds.value.map((id) => byId.value.get(id)).filter((n): n is Node => !!n),
);
const worked = computed(() =>
  solutionIds.value.map((id) => byId.value.get(id)).filter((n): n is Node => !!n),
);
async function toggle() {
  open.value = !open.value;
  if (!open.value || options.value.length) return;
  try {
    const edition = await get(editionPath, {
      session: props.session,
      signal: request.signal,
      params: { book: props.book, edition: props.tree },
    });
    options.value = outline(edition.nodes)
      .filter(
        (o) =>
          o.node.content &&
          !['book', 'unit', 'section', 'chapter', 'group', 'heading'].includes(o.node.node_kind) &&
          typeof o.node.content.text === 'string',
      )
      .map((o) => ({
        node: o.node,
        label:
          '　'.repeat(Math.min(o.depth, 4)) +
          nodeKinds[o.node.node_kind] +
          ' · ' +
          String(o.node.content?.short_title || o.title).slice(0, 36),
      }));
  } catch (cause) {
    if (!request.signal.aborted)
      error.value = cause instanceof Error ? cause.message : String(cause);
  }
}
onBeforeUnmount(() => request.abort());
function compose() {
  const nodes = [...face.value, ...worked.value];
  const statement = face.value.map(nodeText).join('\n');
  emit('create', {
    title: statement.slice(0, 100),
    statement,
    source: {
      kind: 'textbook',
      tree_id: props.tree,
      node_ids: nodes.map((n) => n.node_id),
      page_ids: [...new Set(nodes.flatMap((n) => n.covered_page_ids))],
    },
    structured: false,
    units: [
      {
        key: 'whole',
        prompt: '',
        draw: false,
        answer_basis: null,
        responses: [{ key: 'r1', kind: 'free' }],
        answer_key: {},
        solutions: worked.value.map((n) => ({
          origin: 'textbook',
          content: nodeText(n),
          source_node_id: n.node_id,
          kc_refs: [],
        })),
      },
    ],
    missing_materials: face.value.some((n) =>
      ['diagram', 'image', 'chart', 'table'].includes(n.node_kind),
    )
      ? ['请核对所选图表在学生题面中完整呈现。']
      : [],
  });
}
</script>
<template>
  <ElButton link @click="toggle">{{ open ? '收起原文选择' : '手选原文与教材解法' }}</ElButton>
  <section v-if="open">
    <ElFormItem label="题干和素材（依次选择）"
      ><ElSelect v-model="promptIds" multiple filterable popper-class="bank-source-options"
        ><ElOption
          v-for="o in options.filter((o) => !solutionIds.includes(o.node.node_id))"
          :key="o.node.node_id"
          :value="o.node.node_id"
          :label="o.label" /></ElSelect
    ></ElFormItem>
    <ElFormItem label="教材原解（每条单独选择）"
      ><ElSelect v-model="solutionIds" multiple filterable popper-class="bank-source-options"
        ><ElOption
          v-for="o in options.filter((o) => !promptIds.includes(o.node.node_id))"
          :key="o.node.node_id"
          :value="o.node.node_id"
          :label="o.label" /></ElSelect
    ></ElFormItem>
    <p v-if="error" role="alert">{{ error }}</p>
    <ElButton :disabled="!face.length" @click="compose">以所选原文创建候选</ElButton>
  </section>
</template>
<style scoped>
:global(.bank-source-options) {
  max-width: min(700px, 86vw);
}
:global(.bank-source-options .el-select-dropdown__item) {
  max-width: min(690px, 84vw);
  white-space: normal;
  height: auto;
  overflow-wrap: anywhere;
  line-height: 1.6;
  padding-block: 7px;
}
section {
  margin: 16px 0;
  background: var(--el-fill-color-lighter);
  padding: 14px;
}
</style>
