<script setup lang="ts">
// 分页读取领域待入库条目，操作组件报告保存成功后重新读取列表。
import { ElButton, ElTable, ElTableColumn } from 'element-plus';
import { onBeforeUnmount, onMounted, ref } from 'vue';
import type { components } from '../../../../../contracts/generated/http/schema';
import { get } from '../../../shared/api/http';
import type { DomainSession } from './api';
import DomainDefinitionExtraction from './DomainDefinitionExtraction.vue';
import DomainIntakeActions from './DomainIntakeActions.vue';

type IntakeView = components['schemas']['IntakeView'];
const { domainId, session } = defineProps<{ domainId: string; session: DomainSession }>();
const lifecycle = new AbortController();
const items = ref<IntakeView[]>();
const cursor = ref<string | null>(null);
const error = ref('');
const loading = ref(false);
const labels = { kc: '知识成分', task_instance: '题目', reference: '题内参考' };

async function load(next?: string) {
  if (loading.value) return;
  loading.value = true;
  error.value = '';
  try {
    const page = await get('/api/m1/domains/{domain_id}/intake-items', {
      session,
      signal: lifecycle.signal,
      params: { domain_id: domainId },
      query: { cursor: next },
    });
    items.value = next ? [...(items.value ?? []), ...page.items] : page.items;
    cursor.value = page.next_cursor;
  } catch (cause) {
    if (!lifecycle.signal.aborted)
      error.value = cause instanceof Error ? cause.message : '暂时无法读取待入库内容。';
  } finally {
    loading.value = false;
  }
}

onMounted(() => void load());
onBeforeUnmount(() => lifecycle.abort());
</script>

<template>
  <section class="editor-panel" aria-label="待入库内容">
    <header class="editor-row intake-heading">
      <h3>待入库内容</h3>
      <ElButton :disabled="loading" @click="load()">刷新</ElButton>
    </header>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="loading" role="status">正在读取待入库内容…</p>
    <p v-else-if="items && !items.length">暂无待入库内容。</p>
    <ElTable
      v-if="items?.length"
      class="admin-list-table intake-table"
      :data="items"
      row-key="item_ref.id"
    >
      <ElTableColumn label="内容" min-width="126"
        ><template #default="{ row: item }">{{ item.title }}</template></ElTableColumn
      >
      <ElTableColumn label="类型" min-width="126"
        ><template #default="{ row: item }">{{
          labels[(item as IntakeView).kind]
        }}</template></ElTableColumn
      >
      <ElTableColumn label="状态" min-width="126"
        ><template #default><span class="intake-status">待入库</span></template></ElTableColumn
      >
      <ElTableColumn label="操作" min-width="168"
        ><template #default="{ row: item }"
          ><div class="admin-row-actions">
            <DomainIntakeActions
              :item="item as IntakeView"
              :domain-id="domainId"
              :session="session"
              @saved="load()"
            >
              <DomainDefinitionExtraction
                v-if="item.kind !== 'kc'"
                :item="item as IntakeView"
                :domain-id="domainId"
                :session="session"
              />
            </DomainIntakeActions></div></template></ElTableColumn
    ></ElTable>
    <ElButton v-if="cursor" :disabled="loading" @click="load(cursor)"> 加载更多 </ElButton>
  </section>
</template>

<style scoped>
.intake-heading {
  margin-bottom: 16px;
}
.intake-table thead th:first-child {
  width: 46%;
}
.intake-table thead th:nth-child(2),
.intake-table thead th:nth-child(3) {
  width: 12%;
}
.intake-status {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 3px;
  background: #fff4df;
  color: #815019;
  font-size: 13px;
  white-space: nowrap;
}
@media (max-width: 1024px) {
  .intake-table :is(th, td) {
    padding: 10px;
  }
  .intake-table thead th:first-child {
    width: 38%;
  }
}
</style>
