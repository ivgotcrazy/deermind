<script setup lang="ts">
// 后台与学生题卡共用同一数学文本展示逻辑。
import QuestionText from '../../../shared/QuestionText.vue';
defineProps<{ text: string }>();
</script>
<template><QuestionText :text="text" /></template>
