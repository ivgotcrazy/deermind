<script setup lang="ts">
import { computed, ref } from 'vue';
import { BookOpen, ChevronRight } from '@lucide/vue';
import { Button } from '../../components/ui/button';
import OriginalPage from '../../../shared/book/OriginalPage.vue';
import type { BookSession, BookTypes, Node } from '../../../shared/book/editions';
import type { Ability } from './goalProgress';
const props = defineProps<{
  title: string;
  sections: { node: Node; title: string; hasChildren: boolean }[];
  pages: BookTypes['ReadingPage'][];
  rows: { node: Node; title: string }[];
  entries: Ability[];
  current: string;
  space: string;
  session: BookSession;
}>();
const emit = defineEmits<{ original: [id: string]; tasks: [id: string] }>();
const expanded = ref(new Set<string>()),
  limit = ref(10);
const pageIndex = computed(
  () => new Map(props.pages.map((p, n) => [p.page_id, p.printed || String(n + 1)])),
);
const chapters = computed(() =>
  props.sections
    .filter((s) => !s.hasChildren)
    .map(({ node, title }) => {
      const id = node.node_id,
        pages = node.covered_page_ids;
      const first = pages[0] ?? '',
        last = pages.at(-1) ?? '';
      const items = props.entries.filter((r) => r.chapters.includes(id));
      const locations = props.rows.filter(
        (r) =>
          r.node.parent_id === id &&
          r.node.covered_page_ids[0] &&
          ['group', 'example', 'exercise'].includes(r.node.node_kind),
      );
      return { id, title, first, last, here: pages.includes(props.current), items, locations };
    }),
);
</script>
<template>
  <header>
    <h3>{{ sections.find((s) => s.node.node_kind === 'unit')?.title || title }}</h3>
    <Button variant="ghost" @click="emit('tasks', '')"
      >全部 {{ entries.length }} 项能力<ChevronRight
    /></Button>
    <Button class="back" variant="secondary" :disabled="!current" @click="emit('original', current)"
      ><BookOpen />继续阅读 · 第 {{ pageIndex.get(current) }} 页</Button
    >
  </header>
  <ol class="chapter-list" aria-label="教材目录">
    <li v-for="s in chapters.slice(0, limit)" :key="s.id">
      <div class="chapter">
        <Button
          class="read"
          variant="ghost"
          :aria-current="s.here ? 'location' : undefined"
          :disabled="!s.first"
          @click="emit('original', s.first)"
        >
          <span class="cover"
            ><OriginalPage
              v-if="s.first"
              :model-value="s.first"
              :pages="pages"
              :session="session"
              :url="'/api/m1/learning-spaces/' + space + '/book/pages'"
              ><template #page="{ image }"><img :src="image" alt="" /></template></OriginalPage
          ></span>
          <span class="heading"
            ><b>{{ s.title }}</b
            ><small v-if="s.here">正在阅读 · 第 {{ pageIndex.get(current) }} 页</small></span
          >
          <span class="summary">{{
            s.items
              .slice(0, 2)
              .map((a) => a.item.title)
              .join('、')
          }}</span>
          <small v-if="s.first" class="pages"
            >第 {{ pageIndex.get(s.first)
            }}{{ s.last === s.first ? '' : '–' + pageIndex.get(s.last) }} 页</small
          >
        </Button>
        <Button variant="ghost" class="skills" @click="emit('tasks', s.id)"
          >{{ s.items.length }} 项能力<ChevronRight
        /></Button>
      </div>
      <template v-if="s.locations.length"
        ><Button
          variant="ghost"
          :aria-expanded="expanded.has(s.id)"
          @click="expanded.has(s.id) ? expanded.delete(s.id) : expanded.add(s.id)"
          ><ChevronRight />本节内容 · {{ s.locations.length }} 处</Button
        >
        <template v-if="expanded.has(s.id)"
          ><Button
            v-for="item in s.locations"
            :key="item.node.node_id"
            class="location"
            variant="ghost"
            @click="emit('original', item.node.covered_page_ids[0]!)"
            >{{ item.title
            }}<small>第 {{ pageIndex.get(item.node.covered_page_ids[0]!) }} 页</small></Button
          ></template
        >
      </template>
    </li>
    <li v-if="chapters.length > limit">
      <Button variant="link" @click="limit += 10">查看更多章节</Button>
    </li>
    <li v-if="!chapters.length">暂时没有章节目录。</li>
  </ol>
</template>
<style scoped>
header,
.heading {
  display: flex;
  gap: 6px;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
}
header {
  padding: 12px 16px;
}
h3 {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  line-height: 28px;
}
button {
  color: #315ed8;
  min-height: 44px;
  gap: 3px;
  font-size: 16px;
  padding-inline: 6px;
}
ol {
  flex: 1;
  display: grid;
  align-content: start;
  gap: 12px;
  padding: 2px 16px 16px;
  margin: 0;
  overflow: auto;
  overscroll-behavior: contain;
  list-style: none;
}
.chapter {
  position: relative;
  min-width: 0;
}
.read {
  display: grid;
  width: 100%;
  height: 100%;
  grid-template-columns: auto minmax(0, 1fr);
  grid-template-rows: auto 1fr 44px;
  align-items: center;
  gap: 2px 16px;
  padding: 12px 16px 0;
  border: 1px solid #dae5fa;
  border-radius: 16px;
  color: #182c49;
  text-align: left;
  white-space: normal;
}
.read[aria-current] {
  background: #f0f6ff;
  border-color: #315ed8;
}
.cover {
  grid-row: 1/4;
  margin-bottom: 12px;
  width: 64px;
  aspect-ratio: 1087/1536;
  border-radius: 5px;
  background: white;
  box-shadow:
    0 0 0 1px #dae5fa,
    0 2px 5px #24395114;
  overflow: hidden;
}
.cover img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}
.cover :deep(.original-view) {
  overflow: hidden;
  height: 100%;
  pointer-events: none;
}
.heading b {
  font-size: 18px;
  line-height: 26px;
}
.heading small {
  color: #315ed8;
}
.summary {
  line-height: 24px;
  color: #344967;
}
.pages {
  padding-right: 106px;
  color: #536984;
}
.skills {
  position: absolute;
  right: 5px;
  bottom: 1px;
  padding-inline: 9px;
}
button[aria-expanded='true'] svg {
  transform: rotate(90deg);
}
.location {
  display: flex;
  width: 100%;
  justify-content: space-between;
  white-space: normal;
  height: auto;
  text-align: left;
}
.location small {
  flex: none;
}
@container textbook (max-width:550px) {
  header {
    display: grid;
    grid-template-columns: 1fr auto;
    padding-block: 10px 2px;
    gap: 4px;
  }
  .back {
    grid-column: 2;
    grid-row: 1/3;
    align-self: start;
    margin-top: 3px;
    padding-inline: 10px;
  }
  .read {
    padding: 12px 12px 0;
    column-gap: 12px;
  }
  .cover {
    width: 59px;
  }
}
@container textbook (max-width:410px) {
  .back svg {
    display: none;
  }
  h3 {
    margin: 0;
    font-size: 18px;
  }
  .read {
    column-gap: 10px;
  }
  .cover {
    width: 54px;
  }
}
@container textbook (min-width:706px) {
  ol {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
