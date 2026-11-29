<script setup lang="ts">
defineOptions({ name: 'StudentTextarea' });
const value = defineModel<string>();
</script>
<template>
  <textarea
    v-model="value"
    data-slot="textarea"
    class="block w-full rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50 min-h-20 resize-y"
  />
</template>
