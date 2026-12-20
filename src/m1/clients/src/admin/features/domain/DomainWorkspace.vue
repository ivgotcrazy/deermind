<script setup lang="ts">
// 维护领域列表与详情，按选中的领域进入课程目录。
import PagedTable from '../PagedTable.vue';
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue';
import { ApiError, post } from '../../../shared/api/http';
import RichContent from '../../../shared/content/RichContent.vue';
import { listDomains, readDomain } from './api';
import type { DomainRow, DomainSession, DomainView } from './api';
import DomainCreateDialog from './DomainCreateDialog.vue';
import { ElEmpty, ElButton, ElMessageBox, ElInput, ElTableColumn } from 'element-plus';
import RecordId from '../RecordId.vue';
import CourseCatalogPanel from './CourseCatalogPanel.vue';

const { session } = defineProps<{ session: DomainSession }>();
const lifecycle = new AbortController();
const createDialog = ref<InstanceType<typeof DomainCreateDialog>>();
const heading = ref<HTMLElement>();
const rows = ref<DomainRow[] | null>(null);
const filter = ref('');
const listError = ref('');
const selected = ref('');
const catalogPanel = ref<InstanceType<typeof CourseCatalogPanel>>();
const courseOpen = ref('');
async function remove(row: DomainRow) {
  try {
    await ElMessageBox.confirm(
      '确认删除领域「' + row.name + '」？已有课程时无法删除。',
      '删除领域',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    );
  } catch {
    return;
  }
  try {
    await post(
      '/api/m1/domain-definitions',
      {
        request_id: crypto.randomUUID(),
        object_kind: 'domain',
        action: 'soft_delete',
        object_ref: row.object_ref,
        change_note: '管理员删除空领域',
      },
      { session },
    );
    await loadList();
  } catch (e) {
    listError.value = (e as Error).message;
  }
}
const detail = ref<DomainView | null>(null);
const detailError = ref('');
let detailRead: AbortController | undefined;
let listRevision = 0;

const visible = computed(() => {
  const term = filter.value.trim().toLocaleLowerCase();
  return (rows.value ?? []).filter(
    (row) => row.name.toLocaleLowerCase().includes(term) || row.object_ref.object_id.includes(term),
  );
});

async function loadList() {
  const revision = ++listRevision;
  listError.value = '';
  try {
    const result = await listDomains(session, lifecycle.signal);
    if (!lifecycle.signal.aborted && revision === listRevision) rows.value = result.items;
  } catch (error) {
    if (!lifecycle.signal.aborted && revision === listRevision) {
      listError.value = error instanceof ApiError ? error.message : '暂时无法读取领域列表。';
    }
  }
}

// 切换详情时终止之前的读取，避免慢响应覆盖新选择或夺走标题焦点。
async function selectDomain(id: string) {
  detailRead?.abort();
  const read = new AbortController();
  detailRead = read;
  selected.value = id;
  detail.value = null;
  detailError.value = '';
  try {
    const result = await readDomain(id, session, read.signal);
    if (read.signal.aborted) return;
    detail.value = result;
    await nextTick();
    heading.value?.focus();
  } catch (error) {
    if (!read.signal.aborted) {
      detailError.value = error instanceof ApiError ? error.message : '暂时无法读取该领域。';
    }
  }
}

function backToList() {
  courseOpen.value = '';
  detailRead?.abort();
  selected.value = '';
  if (location.hash.startsWith('#domain?')) history.replaceState(null, '', '#domain');
}

defineExpose({ backToList });

function domainCreated(id: string) {
  void loadList();
  void selectDomain(id);
}

onMounted(() => {
  void loadList();
  const domain = new URLSearchParams(location.hash.split('?')[1]).get('domain');
  if (domain) void selectDomain(domain);
});

onBeforeUnmount(() => {
  lifecycle.abort();
  detailRead?.abort();
});
</script>

<template>
  <section class="admin-editor domain-workspace" aria-label="领域管理">
    <template v-if="!selected">
      <div class="admin-list-toolbar">
        <label for="domain-search">查找领域</label>
        <ElInput
          id="domain-search"
          v-model="filter"
          clearable
          placeholder="搜索领域名称或 ID"
          aria-label="搜索领域"
        />
        <ElButton type="primary" @click="createDialog?.open()">
          {{ createDialog?.pending ? '核对待保存领域' : '新建领域' }}
        </ElButton>
      </div>

      <div v-if="listError" class="feedback">
        <p role="alert">{{ listError }}</p>
        <ElButton @click="loadList">重新读取</ElButton>
      </div>
      <p v-else-if="!rows" class="feedback" role="status">正在读取领域…</p>
      <ElEmpty
        v-else-if="!visible.length"
        :description="rows.length ? '没有找到匹配的领域。' : '还没有领域。'"
        :image-size="72"
      />
      <PagedTable
        v-else
        class="admin-list-table"
        aria-label="领域列表"
        :filter-key="filter"
        :data="visible"
        row-key="object_ref.object_id"
      >
        <ElTableColumn label="领域 ID" width="148"
          ><template #default="{ row }"><RecordId :id="row.object_ref.object_id" /></template
        ></ElTableColumn>
        <ElTableColumn label="领域名称" min-width="126"
          ><template #default="{ row }"
            ><ElButton link type="primary" @click="selectDomain(row.object_ref.object_id)">
              {{ row.name }}
            </ElButton></template
          ></ElTableColumn
        >
        <ElTableColumn label="创建时间" width="186"
          ><template #default="{ row }">{{
            new Date(row.created_at).toLocaleString('zh-CN', { hour12: false })
          }}</template></ElTableColumn
        >
        <ElTableColumn label="备注" min-width="160" show-overflow-tooltip
          ><template #default="{ row }">{{ row.remark || '—' }}</template></ElTableColumn
        >
        <ElTableColumn label="操作" width="104"
          ><template #default="{ row }"
            ><ElButton link type="danger" @click="remove(row as DomainRow)"
              >删除</ElButton
            ></template
          ></ElTableColumn
        ></PagedTable
      >
    </template>
    <template v-else>
      <Teleport to="#admin-path"
        ><nav ref="heading" tabindex="-1" class="admin-crumb" aria-label="面包屑">
          <ElButton link type="primary" aria-label="返回领域列表" @click="backToList"
            >领域管理</ElButton
          ><template v-if="detail">
            /
            <template v-if="courseOpen"
              ><ElButton link type="primary" @click="catalogPanel?.selectCourse()">{{
                detail.content.name
              }}</ElButton>
              / <span id="course-path"></span></template
            ><span v-else aria-current="page">{{ detail.content.name }}</span></template
          >
        </nav></Teleport
      >
      <div v-if="detail" class="domain-detail">
        <template v-if="!courseOpen">
          <section class="catalog-card">
            <h2>{{ detail.content.name }}</h2>
            <div class="catalog-info">
              <span>领域 ID <RecordId :id="detail.object_ref.object_id" /></span>
              <span
                >创建时间
                <b>{{
                  new Date(detail.created_at).toLocaleString('zh-CN', { hour12: false })
                }}</b></span
              >
              <span
                >备注 <b>{{ detail.content.remark || '—' }}</b></span
              >
            </div>
          </section>
          <section v-if="detail.content.coverage" class="domain-reading" data-rich-field="coverage">
            <h3>范围</h3>
            <RichContent :content="detail.content.coverage" />
          </section>
          <section
            v-if="detail.content.description"
            class="domain-reading"
            data-rich-field="description"
          >
            <h3>说明</h3>
            <RichContent :content="detail.content.description" />
          </section>
        </template>
        <CourseCatalogPanel
          ref="catalogPanel"
          :key="selected"
          :domain="selected"
          :session="session"
          @open="courseOpen = $event"
        />
        <p v-if="detailError" role="alert">{{ detailError }}</p>
      </div>
      <div v-else-if="detailError" class="feedback">
        <p role="alert">{{ detailError }}</p>
        <ElButton @click="selectDomain(selected)">重新读取</ElButton>
      </div>
      <p v-else class="feedback" role="status">正在读取领域…</p>
    </template>

    <DomainCreateDialog ref="createDialog" :session="session" @saved="domainCreated" />
  </section>
</template>

<style scoped>
.domain-reading {
  background: white;
  padding: 14px 20px;
  border: 1px solid var(--el-border-color);
}
.domain-reading + .domain-reading {
  border-top: 0;
}
.domain-detail > nav {
  margin: 16px 0;
}
</style>
