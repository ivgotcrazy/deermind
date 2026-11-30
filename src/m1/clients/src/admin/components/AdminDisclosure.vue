<script setup lang="ts">
// 在管理端以本地展开状态承载共用详情区。
import { ref } from 'vue';
import { ElCollapse, ElCollapseItem } from 'element-plus';

const props = defineProps<{ title: string; defaultOpen?: boolean }>();
const expanded = ref(props.defaultOpen ? ['content'] : []);
</script>
<template>
  <ElCollapse v-model="expanded">
    <ElCollapseItem name="content" :title="title"><slot /></ElCollapseItem>
  </ElCollapse>
</template>
