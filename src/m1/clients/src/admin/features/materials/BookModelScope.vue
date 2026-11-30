<script setup lang="ts">
// 联动领域、教材与版本选择，父组件依据选择结果切换模型范围。
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { ElSelect, ElOption } from 'element-plus';
import { get } from '../../../shared/api/http';
import { bookPath, type BookTypes, type BookSession } from '../../../shared/book/editions';
import type { DomainRow } from '../domain/api';
const props = defineProps<{ session: BookSession; domain?: string }>();
const emit = defineEmits<{
  change: [BookTypes['TextbookListItem'] | undefined, BookTypes['EditionInfo'] | undefined];
}>();
const domains = ref<DomainRow[]>([]),
  books = ref<BookTypes['TextbookListItem'][]>([]),
  editions = ref<BookTypes['EditionInfo'][]>([]),
  selectedDomain = ref(props.domain ?? ''),
  book = ref(''),
  edition = ref(''),
  error = ref('');
const courseNames = ref<Record<string, string>>({});
const current = computed(() => books.value.find((b) => b.textbook_id === book.value));
const controller = new AbortController();
onMounted(async () => {
  if (!props.domain)
    try {
      domains.value = (
        await get('/api/m1/domains', { session: props.session, signal: controller.signal })
      ).items;
    } catch (e) {
      if (!controller.signal.aborted) error.value = (e as Error).message;
    }
});
onBeforeUnmount(() => controller.abort());
watch(
  () => props.domain,
  (v) => {
    selectedDomain.value = v ?? '';
  },
);
watch(
  selectedDomain,
  async (id, _, cleanup) => {
    book.value = '';
    books.value = [];
    editions.value = [];
    error.value = '';
    emit('change', undefined, undefined);
    if (!id) return;
    const ctl = new AbortController();
    cleanup(() => ctl.abort());
    try {
      const catalog = await get('/api/m1/course-catalog', {
        session: props.session,
        signal: ctl.signal,
        query: { domain: id },
      });
      if (!ctl.signal.aborted)
        courseNames.value = Object.fromEntries(
          catalog.filter((c) => c.textbook_id).map((c) => [c.textbook_id, c.name]),
        );
      const found: BookTypes['TextbookListItem'][] = [];
      let cursor: string | undefined;
      do {
        const page = await get('/api/m1/textbooks', {
          session: props.session,
          signal: ctl.signal,
          query: { domain_id: id, cursor },
        });
        found.push(...page.items);
        cursor = page.next_cursor ?? undefined;
      } while (cursor);
      if (!ctl.signal.aborted) {
        books.value = found;
        if (books.value.length === 1) book.value = books.value[0]!.textbook_id;
      }
    } catch (e) {
      if (!ctl.signal.aborted) error.value = (e as Error).message;
    }
  },
  { immediate: true },
);
// 先清除旧教材的版本选择，再读取新教材已发布的提取版。快速切换时取消前次读取。
watch(book, async (id, _, cleanup) => {
  edition.value = '';
  editions.value = [];
  emit('change', current.value, undefined);
  if (!id) return;
  const ctl = new AbortController();
  cleanup(() => ctl.abort());
  try {
    const all = await get(bookPath, {
      session: props.session,
      signal: ctl.signal,
      params: { book: id },
    });
    if (!ctl.signal.aborted) {
      editions.value = all.filter((e) => e.kind === 'extraction' && e.status === 'published');
      edition.value = editions.value[0]?.edition_id ?? '';
    }
  } catch (e) {
    if (!ctl.signal.aborted) error.value = (e as Error).message;
  }
});
watch(edition, (id) =>
  emit(
    'change',
    current.value,
    editions.value.find((e) => e.edition_id === id),
  ),
);
</script>
<template>
  <div class="scope admin-list-toolbar">
    <label v-if="!domain"
      >领域<ElSelect v-model="selectedDomain" filterable placeholder="选择领域"
        ><ElOption
          v-for="d in domains"
          :key="d.object_ref.object_id"
          :label="d.name"
          :value="d.object_ref.object_id" /></ElSelect
    ></label>
    <label
      >课程<ElSelect v-model="book" filterable :disabled="!selectedDomain" placeholder="选择课程"
        ><ElOption
          v-for="b in books"
          :key="b.textbook_id"
          :label="courseNames[b.textbook_id] ?? b.metadata.title"
          :value="b.textbook_id" /></ElSelect
    ></label>
    <label
      >已发布领域模型<ElSelect
        v-model="edition"
        :disabled="!book"
        placeholder="选择领域模型版本"
        no-data-text="这本教材还没有已发布领域模型"
        ><ElOption
          v-for="e in editions"
          :key="e.edition_id"
          :label="'领域模型 v' + e.number"
          :value="e.edition_id" /></ElSelect
    ></label>
  </div>
  <p v-if="error" role="alert">{{ error }}</p>
</template>
<style scoped>
.scope {
  align-items: flex-end;
}
.scope label {
  display: grid;
  gap: 6px;
  min-width: 170px;
  flex: 1;
  font-size: 13px;
  color: var(--el-text-color-regular);
}
</style>
