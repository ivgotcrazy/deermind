<script setup lang="ts">
// 长教材只读取当前缩略栏附近的原页。移出范围后由图片组件释放临时链接。
import { computed, ref } from 'vue';
import { useElementVisibility } from '@vueuse/core';
import type { BookSession } from '../../../shared/book/editions';
import { useBookPageImages } from './bookPageImages';
const props = defineProps<{ book: string; session: BookSession; id: string }>();
const tile = ref<HTMLElement>();
const visible = useElementVisibility(tile, { rootMargin: '180px' });
const { images, errors } = useBookPageImages(
  computed(() => (visible.value ? [props.id] : [])),
  () => props.book,
  () => props.session,
);
</script>
<template>
  <span ref="tile" class="tile">
    <img v-if="images[id]" :src="images[id]" alt="" />
    <span v-else-if="errors[id]">缩略图不可用</span>
  </span>
</template>
<style scoped>
.tile {
  display: grid;
  place-items: center;
  aspect-ratio: 0.75;
  background: white;
  border-radius: 3px;
  box-shadow: 0 1px 4px #15233920;
  overflow: hidden;
}
.tile img {
  width: 100%;
  height: 100%;
  min-height: 0;
  object-fit: contain;
}
</style>
