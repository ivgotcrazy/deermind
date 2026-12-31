<script setup lang="ts">
import { Button } from './ui/button';
import { ref, watch } from 'vue';
import { Footprints, Sprout, CheckCheck } from '@lucide/vue';
import { get } from '../../shared/api/http';
import type { BookSession, BookTypes } from '../../shared/book/editions';
import { badgeLabels } from '../features/book/growth';
import { Dialog, DialogContent, DialogTitle } from './ui/dialog';
import medal from '../assets/medal.svg';
const props = defineProps<{ space: string; session: BookSession }>();
const groups = ['days', 'redo', 'ability'] as const;
const icons = { days: Footprints, ability: Sprout, redo: CheckCheck };
const badges = ref<BookTypes['GrowthBadge'][]>();
const selected = ref<BookTypes['GrowthBadge']>();
const retry = ref(0),
  failed = ref(false);
function earned(at: string) {
  return new Date(at).toLocaleDateString('zh-CN', { timeZone: 'Asia/Shanghai' });
}
watch(
  [() => props.space, retry],
  async (_, __, cleanup) => {
    const ctrl = new AbortController();
    cleanup(() => ctrl.abort());
    failed.value = false;
    badges.value = undefined;
    try {
      const result = await get('/api/m1/learning-spaces/{space_id}/growth', {
        params: { space_id: props.space },
        session: props.session,
        signal: ctrl.signal,
      });
      if (!ctrl.signal.aborted) badges.value = result.badges;
    } catch {
      if (!ctrl.signal.aborted) failed.value = true;
    }
  },
  { immediate: true },
);
</script>
<template>
  <section class="wall">
    <Button v-if="failed" variant="ghost" @click="retry++">成就暂时没连上，重新查看</Button>
    <p v-else-if="!badges" role="status">正在加载成就…</p>
    <template v-else
      ><section
        v-for="key in groups.filter((k) => badges?.some((b) => b.category === k))"
        :key="key"
      >
        <h3>{{ badgeLabels[key].title }}</h3>
        <Button
          v-for="b in badges.filter((b) => b.category === key)"
          :key="b.badge"
          variant="ghost"
          :class="{ muted: !b.earned_at }"
          @click="selected = b"
        >
          <span><img :src="medal" alt="" /><component :is="icons[key]" :size="20" /></span>
          <b>{{ b.threshold }} {{ badgeLabels[key].unit }}</b>
          <small>{{
            b.earned_at
              ? '已获得 · ' + earned(b.earned_at)
              : '未获得 · 累计 ' + b.threshold + ' ' + badgeLabels[key].unit
          }}</small>
          <small v-if="badges.find((m) => m.category === key && !m.earned_at)?.badge === b.badge"
            >已有 {{ b.count }} {{ badgeLabels[key].unit }}，还差 {{ b.threshold - b.count }}
            {{ badgeLabels[key].unit }}</small
          >
        </Button>
      </section></template
    >
    <Dialog v-if="selected" open @update:open="selected = undefined"
      ><DialogContent :aria-describedby="undefined"
        ><DialogTitle
          >{{ badgeLabels[selected.category].title }} · {{ selected.threshold }}
          {{ badgeLabels[selected.category].unit }}</DialogTitle
        >
        <p>{{ badgeLabels[selected.category].description }}</p>
        <p>
          {{
            selected.earned_at
              ? '获得于 ' + earned(selected.earned_at)
              : '已累计 ' + selected.count + ' ' + badgeLabels[selected.category].unit
          }}
        </p></DialogContent
      ></Dialog
    >
  </section>
</template>
<style scoped>
button {
  height: auto;
  font: inherit;
  padding: 0;
  white-space: normal;
}
.wall {
  background: white;
  border: 1px solid #dce5f1;
  border-radius: 18px;
  padding: 8px 24px;
}
.wall section {
  display: grid;
  grid-template-columns: 110px repeat(4, 1fr);
  gap: 8px;
  padding: 14px 0;
  align-items: center;
}
.wall section + section {
  border-top: 1px solid #dce5f1;
}
h3 {
  font-size: 20px;
  font-weight: bold;
}
button {
  display: flex;
  flex-direction: column;
  align-items: center;
  align-self: stretch;
  padding: 10px 0;
  gap: 3px;
  border-radius: 10px;
  min-height: 44px;
}
button:hover {
  background: #edf4ff;
}
span {
  position: relative;
}
img {
  width: 62px;
  height: 64px;
}
svg {
  position: absolute;
  left: 21px;
  top: 17px;
  color: #9c520e;
  background: #ffd659;
  border-radius: 5px;
  padding: 1px;
}
.muted span {
  filter: grayscale(1);
  opacity: 0.55;
}
.muted,
small {
  color: #526580;
}
small {
  font-size: 14px;
}
@media (max-width: 959px) {
  .wall section {
    grid-template-columns: repeat(4, 1fr);
  }
  h3 {
    grid-column: 1/-1;
  }
}
</style>
