<script setup lang="ts">
defineOptions({ name: 'StudentInput' });
const value = defineModel<string>();
</script>
<template>
  <input
    v-model="value"
    data-slot="input"
    class="block w-full rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50 h-10"
  />
</template>
