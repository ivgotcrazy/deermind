<script setup lang="ts">
// 两处视图使用相同的千分坐标。参考线向外错开，重合时仍能看清实线选区。
import type { PageClip } from './bookOutline';
defineProps<{ box: PageClip['box'] }>();
</script>
<template>
  <span
    class="reference-mark"
    aria-label="核对参考范围"
    :style="{
      left: box[0] / 10 + '%',
      top: box[1] / 10 + '%',
      width: (box[2] - box[0]) / 10 + '%',
      height: (box[3] - box[1]) / 10 + '%',
    }"
  ></span>
</template>
<style scoped>
.reference-mark {
  position: absolute;
  outline: 2px dashed #ac5700;
  outline-offset: 3px;
  pointer-events: none;
}
</style>
