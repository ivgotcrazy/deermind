<script setup lang="ts">
import { ElButton } from 'element-plus';
import type { BookTypes } from '../../../shared/book/editions';

defineProps<{
  intents: BookTypes['TeachingIntent'][];
  sourceName: (id: string) => string;
  formatReason: (text: string) => string;
}>();
defineEmits<{ source: [id: string] }>();
</script>

<template>
  <section aria-label="教学意图与原文依据" class="intent-evidence">
    <article v-for="intent in intents" :key="intent.section_id + '/' + intent.id">
      <div>{{ intent.basis.join(' · ') }}</div>
      <h3>{{ intent.description }}</h3>
      <p>{{ formatReason(intent.reason) }}</p>
      <ul aria-label="原文依据">
        <li v-for="node in intent.source_nodes" :key="node">
          <ElButton link type="primary" @click="$emit('source', node)">{{
            sourceName(node)
          }}</ElButton>
        </li>
      </ul>
    </article>
  </section>
</template>

<style scoped>
.intent-evidence article {
  padding: 16px 0;
  overflow-wrap: anywhere;
}
.intent-evidence article + article {
  border-top: 1px solid var(--el-border-color-lighter);
}
.intent-evidence article div {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.intent-evidence h3,
.intent-evidence p {
  margin: 8px 0;
  line-height: 1.7;
}
.intent-evidence h3 {
  font-size: 15px;
}
.intent-evidence ul {
  list-style: none;
  padding: 0;
  margin: 8px 0 0;
}
.intent-evidence button {
  white-space: normal;
  text-align: left;
  line-height: 1.6;
}
</style>
