<script setup lang="ts">
// 按题干、具体设问和教材解法回看提取时固定的选区。
import { computed, ref } from 'vue';
import { ElButton } from 'element-plus';
import type { BookSession, BookTypes } from '../../../shared/book/editions';
import { useBookPageImages } from './bookPageImages';
const props = defineProps<{
  initial?: boolean;
  source: BookTypes['TextbookOrigin'];
  units: BookTypes['BankUnit'][];
  book: string;
  session: BookSession;
}>();
const emit = defineEmits<{ page: [string] }>();
const clips = computed(() =>
  (props.source.clips ?? []).flatMap((c) => {
    const [x, y, right, bottom] = c.box;
    if (
      x === undefined ||
      y === undefined ||
      right === undefined ||
      bottom === undefined ||
      right <= x ||
      bottom <= y
    )
      return [];
    const solution = c.solution_node_id
      ? props.units
          .flatMap((u) => u.solutions ?? [])
          .findIndex((s) => s.source_node_id === c.solution_node_id)
      : -1;
    return [
      {
        ...c,
        x,
        y,
        width: right - x,
        height: bottom - y,
        solution: solution < 0 ? '' : ' · 解法 ' + (solution + 1),
      },
    ];
  }),
);
const { images, errors } = useBookPageImages(
  computed(() => clips.value.map((c) => c.page_id)),
  () => props.book,
  () => props.session,
);
const ratios = ref<Record<string, number>>({});
const role = { statement: '题干原图', unit: '设问原图', solution: '教材解法原图' };
function loaded(event: Event, id: string) {
  const img = event.target as HTMLImageElement;
  ratios.value[id] = img.naturalWidth / img.naturalHeight;
}
</script>
<template>
  <section
    v-for="clip in clips"
    :key="[clip.node_id, clip.role, clip.unit_key, clip.page_id, ...clip.box].join('/')"
    class="source-clip"
  >
    <header>
      <strong
        >{{ role[clip.role] }}{{ clip.role === 'solution' ? clip.solution : ''
        }}<template v-if="clip.unit_key">
          · 第
          {{ initial ? clip.unit_key : units.findIndex((u) => u.key === clip.unit_key) + 1 }}
          问</template
        ></strong
      >
      <ElButton link type="primary" @click="emit('page', clip.page_id)">查看所在原页</ElButton>
    </header>
    <figure
      v-if="images[clip.page_id]"
      :style="{
        aspectRatio: ((ratios[clip.page_id] || 1) * clip.width) / clip.height,
      }"
    >
      <img
        :src="images[clip.page_id]"
        :alt="role[clip.role]"
        :style="{
          left: (-100 * clip.x) / clip.width + '%',
          top: (-100 * clip.y) / clip.height + '%',
          width: 100000 / clip.width + '%',
        }"
        @load="loaded($event, clip.page_id)"
      />
    </figure>
    <p v-else role="status">{{ errors[clip.page_id] ? '原图暂时无法读取。' : '正在读取原图…' }}</p>
  </section>
</template>
<style scoped>
.source-clip {
  max-width: 42em;
  margin: 12px 0;
}
header {
  display: flex;
  align-items: baseline;
  gap: 8px;
}
figure {
  position: relative;
  overflow: hidden;
  margin: 6px 0;
  background: white;
}
img {
  position: absolute;
  height: auto;
  max-width: none;
}
</style>
