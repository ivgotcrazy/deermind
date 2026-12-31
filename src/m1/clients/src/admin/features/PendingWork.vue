<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { ElButton, ElDrawer, ElCollapse, ElCollapseItem, ElAlert } from 'element-plus';
import { ListChecks, ChevronRight } from '@lucide/vue';
import { get } from '../../shared/api/http';
import type { components } from '../../../../contracts/generated/http/schema';
import type { DomainSession } from './domain/api';

type Category = components['schemas']['PendingCategory'];
type Group = Category['groups'][number];
const props = defineProps<{ session: DomainSession }>();
const names = {
  tree: '教材核对',
  extraction: '领域模型核对',
  anchors: '基准题处理',
  bank: '题库完善与核验',
  reviews: '错题归属审核',
  operations: '操作核对与异常处理',
};
const open = ref(false),
  groups = ref<Category[]>([]),
  loading = ref(false),
  error = ref('');
const total = computed(() =>
  groups.value.length === Object.keys(names).length && groups.value.every((g) => g.count !== null)
    ? groups.value.reduce((n, g) => n + (g.count ?? 0), 0)
    : null,
);
const lifetime = new AbortController();
async function reload() {
  if (loading.value) return;
  loading.value = true;
  error.value = '';
  try {
    groups.value = await get('/api/m1/admin/pending', {
      session: props.session,
      signal: lifetime.signal,
    });
  } catch (e) {
    groups.value = [];
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
function go(group: Group, kind: Category['kind']) {
  if (!group.textbook_id) return;
  const params = new URLSearchParams({ textbook: group.textbook_id, pending: group.source });
  if (group.edition_id) {
    if (kind === 'operations' && group.source !== 'anchors') params.set('failed', group.edition_id);
    else params.set(group.source === 'tree' ? 'tree' : 'extraction', group.edition_id);
  }
  location.assign('?' + params.toString() + '#textbooks');
}
let timer: number | undefined;
function update() {
  window.clearTimeout(timer);
  timer = window.setTimeout(() => {
    if (!document.hidden) void reload();
  }, 350);
}
onMounted(() => {
  void reload();
  window.addEventListener('pageshow', update);
  window.addEventListener('pending-changed', update);
  document.addEventListener('visibilitychange', update);
});
onBeforeUnmount(() => {
  lifetime.abort();
  window.clearTimeout(timer);
  window.removeEventListener('pageshow', update);
  window.removeEventListener('pending-changed', update);
  document.removeEventListener('visibilitychange', update);
});
</script>
<template>
  <ElButton
    class="pending-button"
    text
    :icon="ListChecks"
    @click="
      open = true;
      reload();
    "
    >待处理 <b>{{ total ?? (loading ? '…' : '—') }}</b></ElButton
  >
  <ElDrawer v-model="open" title="待处理事项" size="min(480px,96vw)" append-to-body>
    <div v-if="loading" role="status">正在更新待处理事项…</div>
    <ElAlert
      v-else-if="total === null"
      :closable="false"
      type="warning"
      :title="error || '部分事项暂不可用，暂不显示总数。'"
    />
    <p v-else>共 {{ total }} 项待处理</p>
    <ElCollapse v-if="groups.length" accordion>
      <ElCollapseItem v-for="row in groups" :key="row.kind" :name="row.kind" :disabled="!row.count">
        <template #title
          ><strong>{{ names[row.kind] }}</strong
          ><span class="count">{{ row.count ?? '暂不可用' }}</span></template
        >
        <ElButton
          v-for="item in row.groups"
          :key="item.edition_id ?? item.course_id"
          class="pending-row"
          text
          :disabled="!item.textbook_id || loading"
          @click="go(item, row.kind)"
          ><span
            >{{ item.course_name
            }}<small v-if="item.number"
              >{{
                item.source === 'tree'
                  ? '教材内容'
                  : item.source === 'anchors'
                    ? '基准题'
                    : '领域模型'
              }}
              v{{ item.number }}</small
            ><small v-if="!item.textbook_id">当前课程未绑定教材</small></span
          ><b>{{ item.count }}</b
          ><ChevronRight :size="16"
        /></ElButton>
      </ElCollapseItem>
    </ElCollapse>
    <template #footer
      ><ElButton :loading="loading" @click="reload">刷新</ElButton
      ><ElButton type="primary" @click="open = false">关闭</ElButton></template
    >
  </ElDrawer>
</template>
<style scoped>
.pending-button {
  margin-inline-start: auto;
  flex-shrink: 0;
}
.pending-button b,
.count,
.pending-row b {
  margin-left: 8px;
  font-weight: 600;
  color: var(--el-color-primary);
}
.pending-row {
  display: flex;
  margin: 0;
  width: 100%;
  padding: 12px;
  height: auto;
  text-align: left;
  white-space: normal;
}
.pending-row :deep(> span) {
  display: flex;
  width: 100%;
  gap: 8px;
  align-items: center;
  line-height: 1.6;
}
.pending-row span {
  overflow-wrap: anywhere;
}
.pending-row b {
  margin-left: auto;
}
small {
  display: block;
  color: var(--el-text-color-secondary);
}
</style>
