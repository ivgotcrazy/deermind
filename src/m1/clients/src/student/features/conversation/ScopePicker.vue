<script setup lang="ts">
// 仅从已采用目标中选择主题。实际能测的题量和缺口以服务端返回的题单为准。
import { computed, ref, watch } from 'vue';
import { Check, ChevronRight } from '@lucide/vue';
import type { BookTypes } from '../../../shared/book/editions';
import { Button } from '../../components/ui/button';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../../components/ui/dialog';
import Input from '../../components/ui/Input.vue';
const props = defineProps<{
  tasks: BookTypes['GoalItem'][];
  chapters: { node: BookTypes['ContentNode']; title: string }[];
  goal: string;
  busy: boolean;
}>();
const emit = defineEmits<{
  choose: [
    value: string,
    scope?: Pick<BookTypes['PrepareDetectionCommand'], 'chapter_ids' | 'goal_item_ids'>,
  ];
}>();
const open = defineModel<boolean>({ required: true });
const tab = ref('按章节');
const search = ref('');
const limit = ref(10);
watch([search, tab, open], () => {
  limit.value = 10;
});
const selected = ref<string[]>([]);
watch(open, () => {
  tab.value = '按章节';
  search.value = '';
  selected.value = [];
});
const sections = computed(() =>
  props.chapters.filter((c) => props.tasks.some((t) => t.chapter_refs.includes(c.node.node_id))),
);
const matches = computed(() => props.tasks.filter((t) => t.title.includes(search.value.trim())));
function choose(
  title: string,
  scope?: Pick<BookTypes['PrepareDetectionCommand'], 'chapter_ids' | 'goal_item_ids'>,
) {
  if (!title.trim() || props.busy) return;
  open.value = false;
  emit('choose', title.trim(), scope);
}
function toggle(name: string) {
  selected.value = selected.value.includes(name)
    ? selected.value.filter((s) => s !== name)
    : [...selected.value, name];
}
</script>
<template>
  <Dialog v-model:open="open">
    <DialogContent class="scope-picker">
      <DialogTitle>想测一测什么？</DialogTitle><DialogDescription>{{ goal }}</DialogDescription>
      <nav>
        <Button
          v-for="t in ['按章节', '按能力', '自己说']"
          :key="t"
          variant="ghost"
          :aria-pressed="t === tab"
          @click="
            tab = t;
            search = '';
          "
          >{{ t }}</Button
        >
      </nav>
      <div v-if="tab === '按章节'" class="list">
        <Button variant="ghost" :disabled="busy" @click="choose('整个学习目标', {})"
          >全部章节<ChevronRight
        /></Button>
        <Button
          v-for="chapter in sections"
          :key="chapter.node.node_id"
          variant="ghost"
          :disabled="busy"
          @click="choose(chapter.title, { chapter_ids: [chapter.node.node_id] })"
          >{{ chapter.title }}<ChevronRight
        /></Button>
      </div>
      <template v-else-if="tab === '按能力'">
        <Input v-model="search" placeholder="搜索能力" aria-label="搜索能力" />
        <div class="list">
          <Button
            v-for="task in matches.slice(0, limit)"
            :key="task.item_id"
            variant="ghost"
            :aria-pressed="selected.includes(task.item_id)"
            @click="toggle(task.item_id)"
            >{{ task.title }}<Check v-if="selected.includes(task.item_id)"
          /></Button>
          <Button v-if="matches.length > limit" variant="link" @click="limit += 10"
            >查看更多能力</Button
          >
          <p v-if="!matches.length">没有找到匹配的能力。</p>
        </div>
        <Button
          :disabled="busy || !selected.length"
          @click="
            choose(
              tasks
                .filter((t) => selected.includes(t.item_id))
                .map((t) => t.title)
                .join('、'),
              { goal_item_ids: selected },
            )
          "
          >确认范围（{{ selected.length }}）</Button
        >
      </template>
      <template v-else>
        <Input
          v-model="search"
          maxlength="500"
          aria-label="想检测的内容"
          placeholder="比如，我想测测分数除以整数"
        />
        <Button :disabled="busy || !search.trim()" @click="choose(search)">请老师准备</Button>
      </template>
    </DialogContent>
  </Dialog>
</template>
<style scoped>
:global(.scope-picker) {
  max-height: 88dvh;
  overflow: auto;
  display: flex;
  flex-direction: column;
  border-radius: 22px;
}
nav {
  display: flex;
  padding: 4px;
  background: #eff4fc;
  border-radius: 12px;
}
nav button {
  flex: 1;
}
.scope-picker :is(button, input) {
  min-height: 44px;
  font-size: 16px;
}
nav button[aria-pressed='true'] {
  background: white;
  color: #315ed8;
}
.list {
  overflow: auto;
  min-height: 100px;
  max-height: 46vh;
}
.list button {
  width: 100%;
  white-space: normal;
  text-align: left;
  min-height: 54px;
  height: auto;
  justify-content: space-between;
  border-bottom: 1px solid #edf2fa;
  font-size: 16px;
}
.list button[aria-pressed='true'] {
  color: #315ed8;
  background: #eef4ff;
}
</style>
