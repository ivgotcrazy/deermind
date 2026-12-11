<script setup lang="ts">
// 阅读原文子树；配图直接按已核对的选区展示，按来源页联动工作台。
import { computed, ref } from 'vue';
import {
  ElButton,
  ElDialog,
  ElCollapse,
  ElCollapseItem,
  ElDropdown,
  ElDropdownMenu,
  ElDropdownItem,
} from 'element-plus';
import { Ellipsis } from '@lucide/vue';
import { detailParts, sourceClip, type BookRow, type PageClip } from './bookOutline';
import { useBookPageImages } from './bookPageImages';
import type { Edition, BookSession } from '../../../shared/book/editions';
const props = defineProps<{
  row: BookRow;
  edition: Edition;
  session: BookSession;
  editable: boolean;
}>();
const emit = defineEmits<{
  close: [];
  page: [string];
  edit: [string];
  add: [string];
  remove: [string];
}>();
const sections = computed(() =>
  [{ row: props.row, depth: 0, heading: '原文' }, ...detailParts(props.row)].map((part) => ({
    ...part,
    clip: sourceClip(part.row.node),
  })),
);
const ids = computed(() => sections.value.flatMap((s) => (s.clip ? [s.clip.page_id] : [])));
const { images, errors } = useBookPageImages(
  ids,
  () => props.edition.textbook_id,
  () => props.session,
);
const ratios = ref<Record<string, number>>({});
const showStemImage = ref(false);
const foldStem = computed(() =>
  Boolean(sections.value[0]?.clip && sections.value.slice(1).some((s) => s.clip)),
);
const pages = computed(() =>
  props.edition.pages.filter((p) => props.row.node.covered_page_ids.includes(p.page_id)),
);
function loaded(e: Event, id: string) {
  const img = e.target as HTMLImageElement;
  ratios.value[id] = img.naturalWidth / img.naturalHeight;
}
function boxStyle(b: PageClip['box']) {
  return {
    left: (-100 * b[0]) / (b[2] - b[0]) + '%',
    top: (-100 * b[1]) / (b[3] - b[1]) + '%',
    width: 100000 / (b[2] - b[0]) + '%',
  };
}
</script>
<template>
  <ElDialog
    :model-value="true"
    :title="row.label"
    width="min(660px,94vw)"
    align-center
    append-to-body
    @close="emit('close')"
  >
    <div class="source-links">
      <strong>{{ row.kind }}</strong><ElButton
        v-for="p in pages"
        :key="p.page_id"
        link
        type="primary"
        @click="emit('page', p.page_id)"
        >查看{{ p.printed ? '第 ' + p.printed + ' 页原件' : p.name }}</ElButton
      >
    </div>
    <div class="parts">
      <section
        v-for="(s, i) in sections"
        :key="s.row.id"
        :data-part-id="s.row.id"
        :class="{ nested: s.depth > 0 }"
      >
        <header>
          <strong
            >{{ s.heading }}{{ i && s.row.label !== s.heading ? ' · ' + s.row.label : '' }}</strong
          >
          <ElDropdown v-if="editable" trigger="click">
            <ElButton link :aria-label="s.heading + '节点操作'"
              ><Ellipsis :size="18" aria-hidden="true"
            /></ElButton>
            <template #dropdown
              ><ElDropdownMenu>
                <ElDropdownItem @click="emit('edit', s.row.id)">编辑</ElDropdownItem>
                <ElDropdownItem @click="emit('add', s.row.id)">添加</ElDropdownItem>
                <ElDropdownItem divided @click="emit('remove', s.row.id)">删除</ElDropdownItem>
              </ElDropdownMenu></template
            >
          </ElDropdown>
        </header>
        <p v-if="s.row.node.content?.text">{{ s.row.node.content.text }}</p>
        <ElButton
          v-if="i === 0 && foldStem"
          link
          type="primary"
          :aria-expanded="showStemImage"
          @click="showStemImage = !showStemImage"
          >{{ showStemImage ? '收起题干原图' : '查看题干原图' }}</ElButton
        >
        <ElCollapse v-if="s.row.node.content?.structure"
          ><ElCollapseItem title="查看结构化原文">
            <pre>{{ JSON.stringify(s.row.node.content.structure, null, 2) }}</pre>
          </ElCollapseItem></ElCollapse
        >
        <template v-if="s.clip && (i > 0 || !foldStem || showStemImage)">
          <figure
            v-if="images[s.clip.page_id]"
            :style="{
              aspectRatio:
                ((ratios[s.clip.page_id] || 1) * (s.clip.box[2] - s.clip.box[0])) /
                (s.clip.box[3] - s.clip.box[1]),
            }"
          >
            <img
              :src="images[s.clip.page_id]"
              :alt="s.heading + '对应的教材原图'"
              :style="boxStyle(s.clip.box)"
              @load="loaded($event, s.clip.page_id)"
            />
          </figure>
          <p v-else role="status">
            {{ errors[s.clip.page_id] ? '原图暂时无法读取。' : '正在读取原图…' }}
          </p>
        </template>
      </section>
    </div>
  </ElDialog>
</template>
<style scoped>
.source-links,
.actions,
header {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.source-links {
  color: var(--el-text-color-secondary);
  margin-bottom: 12px;
}
.parts {
  max-height: 65vh;
  overflow: auto;
}
section {
  padding: 14px 4px;
  border-top: 1px solid var(--el-border-color-lighter);
}
section.nested {
  margin-left: 14px;
  padding-left: 12px;
  border-left: 2px solid var(--el-border-color-light);
}
header {
  justify-content: space-between;
  color: var(--el-text-color-primary);
}
p,
pre {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  margin: 6px 0 0;
  line-height: 1.65;
}
figure {
  position: relative;
  margin: 8px 0 0;
  overflow: hidden;
  width: 100%;
  background: white;
}
figure img {
  position: absolute;
  max-width: none;
  height: auto;
}
</style>
