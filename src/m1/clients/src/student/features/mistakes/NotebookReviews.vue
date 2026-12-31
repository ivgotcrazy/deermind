<script setup lang="ts">
// 个人进度与题库核验无关。打开和刷新时回读终态，撤回只针对看到的那次申请。
import { inject, onBeforeUnmount, onMounted, ref } from 'vue';
import { Clock3, RefreshCw } from '@lucide/vue';
import { ApiError, get, post } from '../../../shared/api/http';
import type { BookSession, BookTypes } from '../../../shared/book/editions';
import { Button } from '../../components/ui/button';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../../components/ui/dialog';
import QuestionText from '../../../shared/QuestionText.vue';

const props = defineProps<{ session: BookSession; scope: string; reviewIds?: string[] }>();
const emit = defineEmits<{ busy: []; view: [entry: string]; refresh: [] }>();
const labels = {
  pending: '待审核',
  approved: '已收录',
  rejected: '未通过',
  withdrawn: '已撤回',
  expired: '已失效',
};
const opened = ref(false);
const pending = ref(0);
const rows = ref<BookTypes['ScopeReview'][]>([]);
const status = ref<BookTypes['ScopeReview']['status']>();
const unknown = ref(false);
const cursor = ref<string>();
const message = ref('');
const loading = ref(false);
const saving = ref(false);
const active = ref('');
const options = { session: props.session, headers: inject<Record<string, string>>('study-page') };
const params = { scope_id: props.scope };
const lifetime = new AbortController();
let reading: AbortController | undefined;
let request_id = '';
const time = new Intl.DateTimeFormat('zh-CN', {
  month: 'long',
  day: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
});
function blocked(error: unknown) {
  if (error instanceof ApiError && error.code === 'interaction_busy') {
    emit('busy');
    return true;
  }
  return false;
}
async function load(more = false) {
  reading?.abort();
  const request = new AbortController();
  reading = request;
  loading.value = true;
  message.value = '';
  active.value = '';
  try {
    const page = await get('/api/m1/learning-spaces/{scope_id}/mistakes/reviews', {
      ...options,
      params,
      signal: request.signal,
      query: {
        review_id: props.reviewIds,
        status: status.value,
        limit: opened.value ? 10 : 1,
        cursor: more ? cursor.value : undefined,
      },
    });
    if (request.signal.aborted) return;
    unknown.value = false;
    pending.value = page.pending_count;
    if (opened.value) {
      rows.value = more ? [...rows.value, ...page.items] : page.items;
      cursor.value = page.next_cursor ?? undefined;
    }
  } catch (e) {
    if (!request.signal.aborted && !blocked(e)) message.value = '收录进度读取失败，请刷新。';
  } finally {
    if (!request.signal.aborted) loading.value = false;
  }
}
onMounted(() => {
  if (!props.reviewIds) void load();
});
onBeforeUnmount(() => {
  reading?.abort();
  lifetime.abort();
});

async function withdraw(row: BookTypes['ScopeReview']) {
  if (saving.value) return;
  if (active.value !== row.review_id) {
    active.value = row.review_id;
    message.value = '';
    request_id = crypto.randomUUID();
    return;
  }
  saving.value = true;
  try {
    const result = await post(
      '/api/m1/learning-spaces/{scope_id}/mistakes/reviews/{review_id}/withdraw',
      { request_id, revision: row.revision },
      { ...options, params: { ...params, review_id: row.review_id }, signal: lifetime.signal },
    );
    if (lifetime.signal.aborted) return;
    rows.value = rows.value.map((r) => (r.review_id === result.review_id ? result : r));
    if (result.status !== 'withdrawn' || status.value) {
      await load();
      emit('refresh');
      return;
    }
    pending.value = Math.max(0, pending.value - 1);
    active.value = '';
    message.value = '已撤回。';
    emit('refresh');
  } catch (e) {
    if (lifetime.signal.aborted || blocked(e)) return;
    if (e instanceof ApiError && [404, 409].includes(e.status)) {
      await load();
      if (!message.value) message.value = '进度已变化，已重新读取。';
      emit('refresh');
    } else {
      unknown.value = true;
      message.value = '还不确定有没有撤回，请先查询进度。';
    }
  } finally {
    saving.value = false;
  }
}
function open() {
  status.value = undefined;
  opened.value = true;
  rows.value = [];
  void load();
}
</script>
<template>
  <Button :variant="reviewIds ? 'outline' : 'link'" class="progress-button" @click="open"
    ><Clock3 />收录进度 <span v-if="pending && !reviewIds"> · {{ pending }} 待审核</span></Button
  >
  <Dialog :open="opened" @update:open="!saving && (opened = $event)">
    <DialogContent class="progress gap-2.5 rounded-2xl text-[#172f52] sm:max-w-xl">
      <DialogTitle>{{ reviewIds ? '本次收录进度' : '收录进度' }}</DialogTitle>
      <div v-if="!reviewIds" class="filters">
        <Button
          variant="ghost"
          :aria-pressed="!status"
          :disabled="loading || saving"
          @click="
            status = undefined;
            load();
          "
          >全部</Button
        >
        <Button
          v-for="(label, key) in labels"
          :key="key"
          variant="ghost"
          :aria-pressed="key === status"
          :disabled="loading || saving"
          @click="
            status = key;
            load();
          "
          >{{ label }}</Button
        >
      </div>
      <DialogDescription>待审核的题暂时不在错题本中。审核通过后会自动收录。</DialogDescription>
      <div class="refresh">
        <span role="status">{{ message || '待审核 ' + pending + ' 题' }}</span>
        <Button
          variant="link"
          :disabled="loading || saving"
          @click="
            load();
            emit('refresh');
          "
          ><RefreshCw />{{ unknown ? '查询进度' : '刷新' }}</Button
        >
      </div>
      <div class="rows" :aria-busy="loading">
        <p v-if="!loading && !message && !rows.length">暂无收录申请。</p>
        <article v-for="row in rows" :key="row.review_id">
          <div class="info">
            <strong><QuestionText :text="row.title" /></strong>
            <time :datetime="row.created_at">{{ time.format(new Date(row.created_at)) }}</time>
            <p>
              {{
                row.reason?.trim() ||
                {
                  pending: '老师还在确认这道题是否属于当前学习范围。',
                  rejected: '这次申请未通过。',
                  approved: '已通过审核。',
                  withdrawn: '这次申请已取消，没有新增错题。',
                  expired: '原申请已失效。需要时可以重新拍照。',
                }[row.status]
              }}
            </p>
            <p v-if="row.display_changed">已按本次收录更新。</p>
          </div>
          <div class="state">
            <strong :class="row.status">{{ labels[row.status] }}</strong>
            <template v-if="row.status === 'pending' && !unknown">
              <Button variant="link" :disabled="loading || saving" @click="withdraw(row)">{{
                active === row.review_id ? '确认撤回' : '撤回申请'
              }}</Button>
              <Button
                v-if="active === row.review_id"
                variant="outline"
                :disabled="saving"
                @click="active = ''"
                >取消</Button
              >
            </template>
            <Button
              v-else-if="!reviewIds && row.status === 'approved' && row.entry_id"
              variant="link"
              @click="
                opened = false;
                emit('view', row.entry_id);
              "
              >查看原题</Button
            >
          </div>
        </article>
        <p v-if="loading">正在读取…</p>
        <Button v-else-if="cursor" variant="link" :disabled="saving" @click="load(true)"
          >更多记录</Button
        >
      </div>
    </DialogContent>
  </Dialog>
</template>
<style scoped>
.progress-button {
  min-height: 44px;
  font-size: 16px;
  padding: 0 10px;
}
.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.filters button {
  min-height: 44px;
  padding-inline: 10px;
}
.filters button[aria-pressed='true'] {
  background: #edf3ff;
  color: #315ed8;
}
.rows {
  max-height: 55dvh;
  overflow: auto;
}
.refresh,
article {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.refresh {
  font-size: 14px;
  color: #546b90;
}
article {
  padding: 16px 0;
  border-top: 1px solid #dbe4f6;
  align-items: start;
}
time,
.state,
.info p {
  font-size: 14px;
  color: #546b90;
}
.info {
  overflow-wrap: anywhere;
}
.info time {
  display: block;
  margin: 4px 0;
}
.state {
  display: grid;
  justify-items: center;
  min-width: 80px;
}
.pending {
  color: #965500;
}
.approved {
  color: #147359;
}
</style>
