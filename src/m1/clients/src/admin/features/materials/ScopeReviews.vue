<script setup lang="ts">
// 课程归属审核只决定是否接收这道外部题。供选资格由课程题库另行核验。
import { allowDiscard } from '../domain/catalogDisplay';
import { useMediaQuery, useEventListener } from '@vueuse/core';
import { onBeforeUnmount, ref, watch } from 'vue';
import {
  ElButton,
  ElDialog,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
  ElTableColumn,
} from 'element-plus';
import { ApiError, get, post } from '../../../shared/api/http';
import type { BookSession, BookTypes } from '../../../shared/book/editions';
import DeliveredQuestion from '../../../shared/DeliveredQuestion.vue';
import QuestionText from '../../../shared/QuestionText.vue';
import PagedTable from '../PagedTable.vue';
import { pageSize } from '../tablePage';

const props = defineProps<{ course: string; session: BookSession }>();
const emit = defineEmits<{ approved: [] }>();
const labels = {
  pending: '待审核',
  approved: '已通过',
  rejected: '已驳回',
  withdrawn: '已撤回',
  expired: '已失效',
};
const status = ref<keyof typeof labels | ''>('pending');
const opened = ref(
  new URLSearchParams(location.search).get('pending') === 'reviews' &&
    location.hash === '#textbooks',
);
const page = ref(1);
const total = ref(0);
const pending = ref(0);
const rows = ref<BookTypes['ScopeReview'][]>([]);
const current = ref<BookTypes['ScopeReviewDetail']>();
const reason = ref('');
const error = ref('');
const compact = useMediaQuery('(max-width:959px)');
const loading = ref(false);
const saving = ref(false);
const params = { course_id: props.course };
const lifetime = new AbortController();
const options = { session: props.session, signal: lifetime.signal };
const date = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' });
let reader: AbortController | undefined;
let attempt: { key: string; id: string } | undefined;

async function load() {
  reader?.abort();
  const request = new AbortController();
  reader = request;
  loading.value = true;
  error.value = '';
  try {
    const data = await get('/api/m1/courses/{course_id}/items/scope-reviews', {
      session: props.session,
      params,
      signal: request.signal,
      query: {
        status: status.value || undefined,
        limit: opened.value ? pageSize.value : 1,
        offset: opened.value ? (page.value - 1) * pageSize.value : 0,
      },
    });
    if (request.signal.aborted) return;
    pending.value = data.pending_count;
    if (opened.value) {
      rows.value = data.items;
      total.value = data.total;
    }
  } catch {
    if (!request.signal.aborted) error.value = '暂时无法读取归属审核列表，请重试。';
  } finally {
    if (!request.signal.aborted) loading.value = false;
  }
}
watch([status, pageSize], () => {
  page.value = 1;
});
watch([opened, page, pageSize, status], () => {
  if (opened.value) void load();
  else reader?.abort();
});
onBeforeUnmount(() => {
  lifetime.abort();
  reader?.abort();
});
void load();

async function show(review_id: string) {
  if (loading.value) return;
  loading.value = true;
  reason.value = '';
  error.value = '';
  const request = new AbortController();
  reader = request;
  try {
    const row = await get('/api/m1/courses/{course_id}/items/scope-reviews/{review_id}', {
      session: props.session,
      signal: request.signal,
      params: { ...params, review_id },
    });
    if (!request.signal.aborted) current.value = row;
  } catch {
    if (!request.signal.aborted) error.value = '暂时无法读取这道题，请刷新列表。';
  } finally {
    if (!request.signal.aborted) loading.value = false;
  }
}

useEventListener(window, 'beforeunload', (event) => {
  if (opened.value && current.value && (saving.value || reason.value.trim()))
    event.preventDefault();
});
async function leaveDetail(close = false) {
  if (saving.value) return;
  if (current.value && reason.value.trim() && !(await allowDiscard())) return;
  current.value = undefined;
  error.value = '';
  reason.value = '';
  if (close) opened.value = false;
}
async function decide(decision: 'approve' | 'reject') {
  if (!current.value || saving.value || current.value.status !== 'pending') return;
  if (decision === 'reject' && !reason.value.trim()) return;
  if (decision === 'approve' && !current.value.card) return;
  const { review_id, revision } = current.value;
  const command = { decision, revision, reason: reason.value.trim() };
  const key = JSON.stringify([review_id, command]);
  if (attempt?.key !== key) attempt = { key, id: crypto.randomUUID() };
  saving.value = true;
  error.value = '';
  try {
    const result = await post(
      '/api/m1/courses/{course_id}/items/scope-reviews/{review_id}/decision',
      { ...command, request_id: attempt.id },
      { ...options, params: { ...params, review_id } },
    );
    if (lifetime.signal.aborted) return;
    if (result.status === 'approved') emit('approved');
    window.dispatchEvent(new Event('pending-changed'));
    ElMessage.success(
      result.status === 'approved'
        ? '已通过归属审核。课程题库的题目核验状态单独管理。'
        : '归属审核' + labels[result.status],
    );
    current.value = undefined;
    attempt = undefined;
    await load();
  } catch (e) {
    if (lifetime.signal.aborted) return;
    if (e instanceof ApiError && e.status === 409) {
      if (e.code === 'interaction_busy') {
        error.value = '该学习空间正在检测，暂不能收录。请稍后重试。';
      } else {
        current.value = undefined;
        await load();
        if (!error.value) error.value = '该申请已更新，请重新核对。';
      }
    } else error.value = '保存结果暂未确认，请重试。';
  } finally {
    saving.value = false;
  }
}
</script>
<template>
  <ElButton class="scope-launch" type="primary" plain @click="opened = true"
    >归属审核 {{ pending || '' }}</ElButton
  >
  <ElDialog
    v-model="opened"
    :before-close="() => leaveDetail(true)"
    append-to-body
    width="min(950px,94vw)"
    title="课程归属审核"
    :close-on-click-modal="false"
    :show-close="!saving"
    :close-on-press-escape="!saving"
    @closed="
      current = undefined;
      page = 1;
    "
  >
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-if="!current">
      <div class="filters">
        <ElSelect v-model="status" aria-label="审核状态">
          <ElOption label="全部状态" value="" />
          <ElOption v-for="(label, key) in labels" :key="key" :label="label" :value="key" />
        </ElSelect>
        <span>审核通过后收录，题目质量仍需单独核验。</span>
        <ElButton :disabled="loading" @click="load">刷新</ElButton>
      </div>
      <p v-if="loading && !rows.length" role="status">正在读取归属审核列表…</p>
      <PagedTable
        v-else-if="!error || rows.length"
        v-model:page="page"
        :loading="loading"
        :data="rows"
        :total="total"
        max-height="50vh"
        empty-text="没有符合条件的申请"
      >
        <ElTableColumn label="题目" min-width="185"
          ><template #default="{ row }"
            ><QuestionText :text="row.title" /><small v-if="compact">{{
              date.format(new Date(row.created_at))
            }}</small></template
          ></ElTableColumn
        >
        <ElTableColumn v-if="!compact" label="提交时间" width="154"
          ><template #default="{ row }">{{
            date.format(new Date(row.created_at))
          }}</template></ElTableColumn
        >
        <ElTableColumn label="状态" width="90"
          ><template #default="{ row }">{{
            labels[(row as BookTypes['ScopeReview']).status]
          }}</template></ElTableColumn
        >
        <ElTableColumn label="说明" prop="reason" min-width="160" />
        <ElTableColumn label="操作" width="80"
          ><template #default="{ row }"
            ><ElButton link type="primary" :disabled="loading" @click="show(row.review_id)">{{
              row.status === 'pending' ? '审核' : '查看'
            }}</ElButton></template
          ></ElTableColumn
        >
      </PagedTable>
    </template>
    <template v-else>
      <div class="review">
        <h3>{{ current.title }} · {{ labels[current.status] }}</h3>
        <p>归属依据 {{ current.basis || current.reason }}</p>
        <DeliveredQuestion
          v-if="current.card"
          :card="current.card"
          readonly
          original
          :button="ElButton"
          :field="ElInput"
          :input="ElInput"
        />
        <p v-if="current.status !== 'pending'">{{ current.reason }}</p>
      </div>
      <ElInput
        v-if="current.status === 'pending'"
        v-model="reason"
        type="textarea"
        aria-label="审核意见"
        :disabled="saving"
        :rows="2"
        placeholder="驳回时请说明原因，学生可以看到这条意见。"
        maxlength="500"
        show-word-limit
      />
    </template>
    <template v-if="current" #footer>
      <ElButton :disabled="saving" @click="leaveDetail()">返回列表</ElButton>
      <template v-if="current.status === 'pending'">
        <ElButton type="danger" plain :disabled="saving || !reason.trim()" @click="decide('reject')"
          >驳回</ElButton
        >
        <ElButton type="primary" :disabled="saving || !current.card" @click="decide('approve')"
          >通过并收录</ElButton
        >
      </template>
    </template>
  </ElDialog>
</template>
<style scoped>
.scope-launch {
  margin-left: auto;
  align-self: center;
}
.filters {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}
.filters .el-select {
  width: 140px;
}
.filters button {
  margin-left: auto;
}
.review {
  max-height: 50vh;
  overflow: auto;
  padding-right: 8px;
  margin-bottom: 16px;
}
.review h3 {
  font-size: 17px;
}
.review p,
[role='alert'] {
  padding: 12px;
  color: #476179;
  background: #f4f7fc;
  margin: 0 0 16px;
}
[role='alert'] {
  background: #fffbf0;
  color: #974508;
}
</style>
