<script setup lang="ts">
// 维护学习目标草稿及其教材和评价依据，导航前先保存当前修改。
import { Search } from '@lucide/vue';
import { useMediaQuery } from '@vueuse/core';
import PagedTable from '../PagedTable.vue';
import {
  ElButton,
  ElDialog,
  ElInput,
  ElSelect,
  ElOption,
  ElEmpty,
  ElMessageBox,
  ElCheckbox,
  ElTag,
  ElTableColumn,
} from 'element-plus';
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import type { components } from '../../../../../contracts/generated/http/schema';
import { ApiError, get, post } from '../../../shared/api/http';
import { type DomainSession } from '../domain/api';
import type { TextbookRow } from '../materials/api';
import CourseApplication from './CourseApplication.vue';
import { bookPath, fixedChapters } from '../../../shared/book/editions';

type Schema = components['schemas'];
type Target = Schema['TargetView'];
type Claim = Schema['ClaimView'];
type Goal = Schema['GoalItemDraft'] & {
  methods: Schema['MethodRequirement'][];
  aspects: Schema['TargetAspect'][];
};
type Chapter = Awaited<ReturnType<typeof fixedChapters>>[number];
type Item = { draft: Goal; key: string; claim: Claim };
const props = defineProps<{ session: DomainSession }>();
const lifecycle = new AbortController();
const courses = ref<Schema['CourseRow'][]>([]);
const bookId = ref(''),
  search = ref(''),
  step = ref(0),
  selectedItem = ref('');
const steps = ['选择课程', '达标要求', '检查与发布'];
const domains = ref<{ id: string; name: string }[]>([]);
const domainId = ref('');
const filterDomain = ref('');
const filterCourse = ref('');
const published = computed(() => editing.value?.published === true);
const narrow = useMediaQuery('(max-width: 959px)');
const domainName = (id?: string | null) => domains.value.find((d) => d.id === id)?.name ?? '待选择';
const courseOptions = (domain: string) =>
  courses.value.filter((c) => !domain || c.domain_id === domain);
watch(filterDomain, () => {
  filterCourse.value = '';
});
const activeCourse = computed(() => courses.value.find((c) => c.textbook_id === bookId.value));
const books = ref<TextbookRow[]>([]);
const targets = ref<Target[]>([]);
const claims = ref<Schema['ClaimRow'][]>([]);
const chapters = ref<Chapter[]>([]);
const draftItems = ref<Item[]>([]);
const editionOptions = ref<Schema['EditionInfo'][]>([]);
const extractionId = ref('');
const modelId = ref('');
const standards = ref<Schema['AssessmentModel'][]>([]);
// 已发布目标可回看历史判据，新目标只列出已有明确评估要求的任务。
const selectableClaims = computed(() => {
  const model = standards.value.find((m) => m.model_id === modelId.value);
  return claims.value.filter((row) => {
    if (draftItems.value.some((i) => i.draft.claim_ref.claim_id === row.claim_ref.claim_id))
      return true;
    const standard = model?.claims.find((c) => c.task_id === row.task_ref.object_id);
    return (
      !!standard?.performance?.aspects.length &&
      !standard.performance.aspects.some((a) => a.aspect === 'retention') &&
      chapters.value.some((ch) =>
        ch.tasks.some((t) => !!t.assessment_requirements && compare(t.task_ref, row.task_ref)),
      )
    );
  });
});
let editionRead = 0,
  modelRead = 0;
const taskSearch = ref(''),
  chapterFilter = ref(''),
  preview = ref(false),
  selecting = ref(false);
const filteredClaims = computed(() =>
  selectableClaims.value.filter((c) => {
    const query = taskSearch.value.trim().toLowerCase();
    return chapters.value.some(
      (ch) =>
        (!chapterFilter.value || chapterFilter.value === ch.id) &&
        ch.tasks.some(
          (t) =>
            compare(t.task_ref, c.task_ref) &&
            [t.name, ...t.knowledge_names].some((name) => name.toLowerCase().includes(query)),
        ),
    );
  }),
);
const selectedGroups = computed(() => {
  const groups = new Map<string, { name: string; items: Item[] }>();
  for (const item of draftItems.value) {
    const task = options(item)[0]?.tasks.find((t) =>
      compare(t.task_ref, item.claim.definition.task_ref),
    );
    const core = task?.knowledge[0];
    const key =
      task?.assessment_basis !== 'task_requirements'
        ? 'legacy'
        : core
          ? core.object_id + ':' + core.version
          : 'composite';
    if (!groups.has(key))
      groups.set(key, {
        name: key === 'legacy' ? '按原目标要求评价' : (task?.knowledge_names[0] ?? '综合任务'),
        items: [],
      });
    groups.get(key)!.items.push(item);
  }
  return [...groups.values()];
});
async function selectFiltered(checked: boolean) {
  if (selecting.value || published.value) return;
  const basis = modelRead;
  selecting.value = true;
  try {
    for (const row of filteredClaims.value) {
      if (modelRead !== basis) break;
      if (
        draftItems.value.some((i) => i.draft.claim_ref.claim_id === row.claim_ref.claim_id) !==
        checked
      )
        await toggleTask(row.claim_ref.claim_id, checked);
    }
  } finally {
    selecting.value = false;
  }
}
async function chooseModel(id: string) {
  const attempt = ++modelRead;
  taskSearch.value = '';
  chapterFilter.value = '';
  preview.value = false;
  selectedItem.value = '';
  modelId.value = id;
  claims.value = [];
  draftItems.value = [];
  if (id) {
    try {
      const members = await get('/api/m1/evaluation/models/{model}/claims', {
        session: props.session,
        params: { model: id },
      });
      if (attempt === modelRead) claims.value = members;
    } catch (e) {
      if (attempt === modelRead) error.value = (e as Error).message;
    }
  }
}
async function chooseEdition(id: string, pinned?: string) {
  const book = activeBook.value,
    attempt = ++editionRead;
  extractionId.value = id;
  standards.value = [];
  chapters.value = [];
  await chooseModel('');
  if (!book || !id) return;
  try {
    const [fixed, models] = await Promise.all([
      fixedChapters(props.session, book.textbook_id, id),
      get('/api/m1/evaluation/textbooks/{book}/extractions/{extraction}/models', {
        session: props.session,
        params: { book: book.textbook_id, extraction: id },
      }),
    ]);
    if (attempt === editionRead) {
      taskNames.value = Object.fromEntries(
        fixed.flatMap((ch) =>
          ch.tasks.map((t) => [t.task_ref.object_id + ':' + t.task_ref.version, t.name]),
        ),
      );
      chapters.value = fixed;
      standards.value = models.filter(
        (m) =>
          m.status === 'published' && (pinned ? m.model_id === pinned : m.derivation_version === 1),
      );
      if (standards.value.length === 1 && standards.value[0])
        await chooseModel(standards.value[0].model_id);
    }
  } catch (e) {
    if (attempt === editionRead) error.value = (e as Error).message;
  }
}
const editing = ref<Target>();
const creating = ref(false);

const title = ref('');
const taskNames = ref<Record<string, string>>({});
const error = ref('');
const status = ref('');
const busy = ref(false);
const activeBook = computed(() => books.value.find((book) => book.textbook_id === bookId.value));
const courseName = (id?: string | null) =>
  courses.value.find((c) => c.textbook_id === id)?.name ?? '待选择';
function targetSource(target: Target) {
  if (!target.domain_id) return '尚未选择领域和课程';
  const domain = domainName(target.domain_id);
  const course = courseName(target.textbook_id);
  return course.startsWith(domain + ' · ') ? course : domain + ' · ' + course;
}
const visibleTargets = computed(() =>
  targets.value.filter(
    (t) =>
      (!filterDomain.value || filterDomain.value === t.domain_id) &&
      (!filterCourse.value || filterCourse.value === t.textbook_id) &&
      (t.title + ' ' + courseName(t.textbook_id))
        .toLowerCase()
        .includes(search.value.trim().toLowerCase()),
  ),
);
const activeItem = computed(
  () => draftItems.value.find((i) => i.key === selectedItem.value) ?? draftItems.value[0],
);
const complete = (item: Item) =>
  !!item.draft.chapter_refs.length && !!item.claim.definition.aspect_rules?.length;
const ready = computed(() => [
  !!title.value.trim() && !!activeBook.value,
  !!modelId.value && draftItems.value.length > 0 && draftItems.value.every(complete),
]);
function requirement(item: Item) {
  const { definition } = item.claim;
  const label = (code: string) => definition.aspects.find((a) => a.code === code)?.label ?? code;
  const rules = definition.aspect_rules ?? [];
  if (rules.length) {
    return visibleRules(item)
      .map((r) => label(r.aspect_code))
      .join('、');
  }
  const methods = chapters.value
    .flatMap((ch) => ch.tasks)
    .filter((t) => compare(t.task_ref, definition.task_ref));
  return (
    item.draft.methods
      .map((m) => {
        const t = methods.find((t) => t.method_refs.some((r) => compare(r, m.method_ref)));
        const index = t?.method_refs.findIndex((r) => compare(r, m.method_ref)) ?? -1;
        return (
          (t?.method_names[index] ?? '原版方法') +
          '（' +
          m.aspects.map((a) => label(a.aspect_ref.aspect_code)).join('、') +
          '）'
        );
      })
      .join(item.draft.method_mode === 'any_one' ? ' 或 ' : '、') || '此版本未记录判据。'
  );
}
function visibleRules(item: Item) {
  const rules = item.claim.definition.aspect_rules ?? [];
  const selected = item.draft.aspects.map((a) => a.aspect_ref.aspect_code);
  const order = ['independent', 'understanding', 'transfer', 'retention'];
  return rules
    .filter((r) => !published.value || !selected.length || selected.includes(r.aspect_code))
    .sort((a, b) => order.indexOf(a.aspect_code) - order.indexOf(b.aspect_code));
}
function criteriaFor(item: Item, aspect: string) {
  const { criteria, aspect_rules } = item.claim.definition;
  const rule = aspect_rules?.find((r) => r.aspect_code === aspect);
  return criteria
    .filter((c) => rule?.criterion_ids?.includes(c.criterion_id))
    .map((c) => c.pass_description);
}
const path = '/api/m1/learning-targets';
const compare = (a: { object_id: string; version: number }, b: typeof a) =>
  a.object_id === b.object_id && a.version === b.version;

async function loadBook(book: TextbookRow) {
  busy.value = true;
  try {
    const session = props.session;
    const editions = await get(bookPath, { session, params: { book: book.textbook_id } });
    if (activeBook.value?.textbook_id === book.textbook_id) editionOptions.value = editions;
  } catch (caught) {
    error.value = (caught as Error).message;
  } finally {
    busy.value = false;
  }
}

function reset() {
  editionRead++;
  modelRead++;
  modelId.value = '';
  standards.value = [];
  claims.value = [];

  editing.value = undefined;
  creating.value = false;
  title.value = '';
  draftItems.value = [];
  taskNames.value = {};
}

function createTarget() {
  reset();
  savedSignature = '';
  pendingWrite = undefined;
  domainId.value = '';
  bookId.value = '';
  step.value = 0;
  error.value = '';
  status.value = '';
  editionOptions.value = [];
  extractionId.value = '';
  chapters.value = [];
  creating.value = true;
}

async function loadTargets() {
  let cursor: string | undefined;
  const result: Target[] = [];
  do {
    const page = await get('/api/m1/learning-targets', {
      session: props.session,
      signal: lifecycle.signal,
      query: { cursor },
    });
    result.push(...page.items);
    cursor = page.next_cursor ?? undefined;
  } while (cursor);
  targets.value = result;
}
const loadFailed = ref(false);
async function loadPage() {
  busy.value = true;
  loadFailed.value = false;
  error.value = '';
  books.value = [];
  const opts = { session: props.session, signal: lifecycle.signal };
  try {
    const [catalog] = await Promise.all([get('/api/m1/course-catalog', opts), loadTargets()]);
    courses.value = catalog;
    const domainRows = await get('/api/m1/domains', opts);
    domains.value = domainRows.items
      .filter((d) => !d.is_deleted)
      .map((d) => ({ id: d.object_ref.object_id, name: d.name }));
    let cursor: string | undefined;
    do {
      const page = await get('/api/m1/textbooks', { ...opts, query: { cursor } });
      books.value.push(...page.items);
      cursor = page.next_cursor ?? undefined;
    } while (cursor);
    if (lifecycle.signal.aborted) return;
    const query = new URLSearchParams(location.hash.split('?')[1]);
    const book = query.get('book'),
      edition = query.get('edition');
    if (book && edition) await startFromModel(book, edition);
  } catch (e) {
    if (!lifecycle.signal.aborted) {
      loadFailed.value = true;
      error.value = (e as Error).message;
    }
  } finally {
    busy.value = false;
  }
}
onMounted(loadPage);
async function startFromModel(book: string, edition: string) {
  const course = courses.value.find((c) => c.textbook_id === book);
  if (!course || !books.value.some((b) => b.textbook_id === book))
    throw Error('这门课程已不可用，请重新选择。');
  hydrating = true;
  try {
    createTarget();
    domainId.value = course.domain_id;
    await changeBook(book);
    if (lifecycle.signal.aborted) return;
    if (
      !editionOptions.value.some(
        (e) => e.edition_id === edition && e.kind === 'extraction' && e.status === 'published',
      )
    ) {
      reset();
      throw Error(error.value || '指定的领域模型已不可用，请重新选择已发布版本。');
    }
    await chooseEdition(edition);
    savedSignature = signature.value;
  } finally {
    hydrating = false;
    if (!lifecycle.signal.aborted) window.history.replaceState(null, '', '#targets');
  }
}
async function changeBook(id: string) {
  if (id === bookId.value) return;
  if (draftItems.value.length) {
    try {
      await ElMessageBox.confirm('更换课程会清空已选任务。', '更换课程', {
        confirmButtonText: '更换',
        cancelButtonText: '保留当前课程',
      });
    } catch {
      return;
    }
  }
  bookId.value = id;
  editionOptions.value = [];
  await chooseEdition('');
  if (activeBook.value) await loadBook(activeBook.value);
}
async function changeBasis(id: string, level: 'edition' | 'model') {
  if (draftItems.value.length) {
    try {
      await ElMessageBox.confirm('更换版本后需要重新选择目标任务。', '更换评价依据', {
        confirmButtonText: '更换',
        cancelButtonText: '取消',
      });
    } catch {
      return;
    }
  }
  if (level === 'edition') await chooseEdition(id);
  else await chooseModel(id);
}
onBeforeUnmount(() => lifecycle.abort());

async function readClaim(ref: Schema['ClaimRef']) {
  const result = await get('/api/m1/evaluation/claims/{claim_id}', {
    session: props.session,
    params: { claim_id: ref.claim_id },
    query: { revision: ref.revision },
  });
  const claim = result.claim;
  return claim;
}

function taskName(t: { object_id: string; version: number }, fallback: string) {
  return taskNames.value[t.object_id + ':' + t.version] ?? fallback;
}

async function toggleTask(id: string, checked: boolean) {
  if (published.value) return;
  if (!checked) {
    draftItems.value = draftItems.value.filter((i) => i.draft.claim_ref.claim_id !== id);
    return;
  }
  const basis = modelRead;
  const row = claims.value.find((entry) => entry.claim_ref.claim_id === id);
  if (!row) return;
  try {
    const claim = await readClaim(row.claim_ref);
    if (
      basis !== modelRead ||
      draftItems.value.some((i) => i.draft.claim_ref.claim_id === row.claim_ref.claim_id)
    )
      return;
    if (
      !compare(claim.definition.task_ref, row.task_ref) ||
      claim.claim_ref.revision !== row.claim_ref.revision ||
      !claim.definition.aspect_rules?.length ||
      claim.definition.aspect_rules.some((r) => r.aspect_code === 'retention')
    ) {
      error.value = '旧版按方法评价，请选择按任务评价的领域模型。';
      return;
    }
    const item: Item = {
      key: crypto.randomUUID(),
      claim,
      draft: {
        title: taskName(claim.definition.task_ref, claim.definition.title),
        claim_ref: row.claim_ref,
        chapter_refs: [],
        task_conditions: { description: '' },
        task_ref: claim.definition.task_ref,
        aspects: [],
        method_mode: null,
        methods: [],
      },
    };
    item.draft.chapter_refs = options(item).map((c) => c.id);
    draftItems.value.push(item);
    selectedItem.value = item.key;
  } catch (caught) {
    if (basis === modelRead) error.value = (caught as Error).message;
  }
}

async function open(target: Target) {
  hydrating = true;
  pendingWrite = undefined;
  busy.value = true;
  try {
    domainId.value = target.domain_id ?? '';
    bookId.value = target.textbook_id ?? '';
    if (activeBook.value) await loadBook(activeBook.value);
    await chooseEdition(target.extraction_id ?? '', target.assessment_id ?? undefined);
    draftItems.value = await Promise.all(
      target.items.map(async (draft) => ({
        key: draft.item_id,
        claim: await readClaim(draft.claim_ref),
        draft: structuredClone(JSON.parse(JSON.stringify(draft)) as Goal),
      })),
    );

    editing.value = target;
    creating.value = false;

    title.value = target.title;
    const missing = ready.value.findIndex((ok) => !ok);
    step.value = target.published || missing < 0 ? 2 : missing;
    savedSignature = signature.value;
    status.value = '';
    error.value = '';
  } catch (caught) {
    error.value = (caught as Error).message;
  } finally {
    hydrating = false;
    busy.value = false;
  }
}

function options(item: Item) {
  return chapters.value.filter((chapter) =>
    chapter.tasks.some((association) =>
      compare(association.task_ref, item.claim.definition.task_ref),
    ),
  );
}
const data = computed(() => ({
  title: title.value.trim(),
  domain_id: domainId.value || null,
  textbook_id: bookId.value || null,
  extraction_id: extractionId.value || null,
  assessment_id: modelId.value || null,
  items: draftItems.value.map((i) => ({ ...i.draft, aspects: [] })),
}));
const signature = computed(() => JSON.stringify(data.value));
let hydrating = false;
let savedSignature = '';
let pendingWrite: { signature: string; id: string } | undefined;
let timer: ReturnType<typeof setTimeout> | undefined;
let writing: Promise<void> | undefined;

async function writeChanges() {
  while (!hydrating && (creating.value || editing.value) && !published.value) {
    const current = signature.value;
    if (
      !pendingWrite &&
      (current === savedSignature || (!editing.value && !title.value.trim() && !domainId.value))
    )
      return;
    // 结果不明时，先用原请求编号和原快照重试，成功后再写入编辑期间的新内容。
    pendingWrite ??= { signature: current, id: crypto.randomUUID() };
    const submitted = pendingWrite;
    const values = JSON.parse(submitted.signature) as typeof data.value;
    for (const i of values.items) {
      i.item_id = editing.value?.items.find(
        (old) => old.claim_ref.claim_id === i.claim_ref.claim_id,
      )?.item_id;
    }
    const command = editing.value
      ? {
          action: 'update' as const,
          target_id: editing.value.target_ref.target_id,
          expected_revision: editing.value.target_ref.revision,
        }
      : { action: 'create' as const };
    const { result } = await post(
      path,
      { ...values, ...command, request_id: submitted.id },
      { session: props.session },
    );
    editing.value = result.target;
    targets.value = [
      result.target,
      ...targets.value.filter((t) => t.target_ref.target_id !== result.target.target_ref.target_id),
    ];
    savedSignature = submitted.signature;
    pendingWrite = undefined;
    status.value = '草稿已自动保存';
    error.value = '';
  }
}

// 定时保存和导航共用一个进行中的写入。返回 false 时留在当前草稿并显示错误。
async function flush() {
  clearTimeout(timer);
  if (!writing)
    writing = writeChanges().finally(() => {
      writing = undefined;
    });
  try {
    await writing;
    return true;
  } catch (e) {
    error.value = (e as Error).message;
    status.value = '草稿尚未保存';
    if (e instanceof ApiError && e.status < 500 && e.status !== 408) pendingWrite = undefined;
    return false;
  }
}
watch(
  signature,
  () => {
    if (
      hydrating ||
      published.value ||
      (!creating.value && !editing.value) ||
      signature.value === savedSignature
    )
      return;
    status.value = '正在自动保存…';
    clearTimeout(timer);
    timer = setTimeout(() => void flush(), 300);
  },
  { flush: 'sync' },
);
function protectUnsaved(event: BeforeUnloadEvent) {
  if (
    !hydrating &&
    (creating.value || editing.value) &&
    !published.value &&
    (writing || pendingWrite || signature.value !== savedSignature) &&
    (editing.value || title.value.trim() || domainId.value)
  ) {
    void flush();
    event.preventDefault();
    event.returnValue = '';
  }
}
onMounted(() => window.addEventListener('beforeunload', protectUnsaved));
onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', protectUnsaved);
  clearTimeout(timer);
});
async function preventLeave() {
  if (hydrating) return true;
  if (await flush()) return false;
  if (pendingWrite) {
    error.value = '还不能确定草稿是否保存成功，请用原请求重新核对。';
    return true;
  }
  try {
    await ElMessageBox.confirm('自动保存没有成功。已保存的草稿会保留。', '修改还未保存', {
      confirmButtonText: '放弃修改并离开',
      cancelButtonText: '留在这里',
      type: 'warning',
    });
    clearTimeout(timer);
    return false;
  } catch {
    return true;
  }
}
defineExpose({ preventLeave });
async function leave() {
  if (!(await preventLeave())) {
    reset();
    status.value = '';
    error.value = '';
  }
}
async function navigate(to: number) {
  if (await flush()) step.value = to;
}
async function changeDomain(id: string) {
  if (id === domainId.value) return;
  await changeBook('');
  if (!bookId.value) domainId.value = id;
}
async function removeTarget(t: Target) {
  try {
    await ElMessageBox.confirm(
      '删除后将无法再选用这个学习目标。',
      '删除' + (t.title || '未命名学习目标'),
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' },
    );
  } catch {
    return;
  }
  try {
    await post(
      path,
      {
        action: 'delete',
        target_id: t.target_ref.target_id,
        expected_revision: t.target_ref.revision,
        request_id: crypto.randomUUID(),
      },
      { session: props.session },
    );
    await loadTargets();
    error.value = '';
    status.value = '学习目标已删除';
  } catch (e) {
    error.value = (e as Error).message;
  }
}
function markPublished() {
  if (editing.value) editing.value.published = true;
  status.value = '学习目标已发布';
  void loadTargets();
}
</script>

<template>
  <section class="goals" aria-label="学习目标">
    <p v-if="error" role="alert">
      {{ error }}
      <ElButton v-if="loadFailed" link type="primary" :disabled="busy" @click="loadPage"
        >重新读取</ElButton
      >
      <ElButton v-else-if="status === '草稿尚未保存'" link type="primary" @click="flush"
        >重新核对</ElButton
      >
    </p>

    <section v-if="!creating && !editing" class="catalog-paper goals-list">
      <span v-if="status" class="draft-state" role="status">{{ status }}</span>
      <div class="admin-list-toolbar">
        <ElSelect
          id="filter-domain"
          v-model="filterDomain"
          aria-label="所属领域"
          clearable
          placeholder="全部领域"
        >
          <ElOption v-for="d in domains" :key="d.id" :label="d.name" :value="d.id" />
        </ElSelect>

        <ElSelect
          id="filter-course"
          v-model="filterCourse"
          aria-label="所属课程"
          clearable
          placeholder="全部课程"
        >
          <ElOption
            v-for="c in courseOptions(filterDomain).filter((c) => c.textbook_id)"
            :key="c.course_id"
            :label="c.name"
            :value="c.textbook_id!"
          />
        </ElSelect>

        <ElInput
          id="goal-search"
          v-model="search"
          class="target-search"
          :prefix-icon="Search"
          clearable
          placeholder="搜索目标或课程"
          aria-label="搜索学习目标"
        />
        <ElButton
          link
          type="primary"
          :disabled="busy"
          @click="
            search = '';
            filterDomain = '';
            filterCourse = '';
          "
          >重置</ElButton
        >
        <ElButton type="primary" :disabled="busy || loadFailed" @click="createTarget"
          >新建学习目标</ElButton
        >
      </div>
      <section v-if="!loadFailed">
        <p v-if="busy" role="status">正在读取学习目标…</p>
        <PagedTable
          v-else-if="visibleTargets.length"
          class="admin-list-table"
          :filter-key="JSON.stringify([search, filterDomain, filterCourse])"
          :data="visibleTargets"
          row-key="target_ref.target_id"
        >
          <ElTableColumn label="学习目标" min-width="126"
            ><template #default="{ row: t }"
              ><ElButton link type="primary" @click="open(t as Target)">{{
                t.title || '未命名学习目标'
              }}</ElButton
              ><small v-if="narrow">{{ targetSource(t as Target) }}</small></template
            ></ElTableColumn
          >
          <ElTableColumn v-if="!narrow" label="所属领域" min-width="110"
            ><template #default="{ row }">{{ domainName(row.domain_id) }}</template></ElTableColumn
          >
          <ElTableColumn v-if="!narrow" label="所属课程" min-width="126"
            ><template #default="{ row: t }">{{
              courseName(t.textbook_id)
            }}</template></ElTableColumn
          >
          <ElTableColumn label="任务数" width="80"
            ><template #default="{ row: t }">{{ t.items.length }}</template></ElTableColumn
          >
          <ElTableColumn label="目标修订" width="98"
            ><template #default="{ row: t }">v{{ t.target_ref.revision }}</template></ElTableColumn
          >
          <ElTableColumn label="状态" width="130"
            ><template #default="{ row }"
              ><ElTag :type="row.published ? 'success' : 'info'">{{
                row.published ? '已发布' : '草稿'
              }}</ElTag></template
            ></ElTableColumn
          >
          <ElTableColumn label="操作" width="80"
            ><template #default="{ row }"
              ><ElButton link type="danger" @click="removeTarget(row as Target)"
                >删除</ElButton
              ></template
            ></ElTableColumn
          >
        </PagedTable>
        <ElEmpty
          v-else
          :description="
            search || filterDomain || filterCourse
              ? '没有匹配的学习目标'
              : '还没有学习目标，可从右上角开始创建。'
          "
          :image-size="84"
        />
      </section>
    </section>
    <template v-else>
      <Teleport to="#admin-path"
        ><nav class="admin-crumb" aria-label="面包屑">
          <ElButton link type="primary" @click="leave">学习目标</ElButton> /
          <span aria-current="page">{{ title || '新建学习目标' }}</span><span
            v-if="status"
            class="draft-state"
            role="status"
            >{{ status }}</span
          >
        </nav></Teleport
      >
      <section class="paper wizard">
        <nav class="stepper" aria-label="配置步骤">
          <ElButton
            v-for="(s, i) in steps"
            :key="s"
            :aria-current="step === i ? 'step' : undefined"
            :disabled="busy || (!published && i > step && ready.slice(0, i).some((v) => !v))"
            @click="navigate(i)"
          >
            <b>{{ i + 1 }}</b>{{ s }}
          </ElButton>
        </nav>
        <div class="stepbody">
          <template v-if="step === 0">
            <label class="field"
              >目标名称<ElInput
                v-model="title"
                :readonly="published"
                maxlength="160"
                placeholder="例如：独立解决分数应用题"
            /></label>
            <label class="field"
              >所属领域<ElSelect
                :model-value="domainId"
                :disabled="published"
                aria-label="所属领域"
                placeholder="选择领域"
                @change="changeDomain"
                ><ElOption
                  v-for="d in domains"
                  :key="d.id"
                  :label="d.name"
                  :value="d.id" /></ElSelect
            ></label>
            <label class="field"
              >所属课程<ElSelect
                :model-value="bookId"
                aria-label="所属课程"
                filterable
                :disabled="published || !domainId"
                placeholder="按课程名称查找"
                @change="changeBook"
                ><ElOption
                  v-for="c in courseOptions(domainId)"
                  :key="c.course_id"
                  :value="c.textbook_id ?? c.course_id"
                  :disabled="!c.textbook_id"
                  :label="c.name + (c.textbook_id ? '' : ' · 待绑定教材')" /></ElSelect
            ></label>
            <p v-if="activeCourse" class="hint">绑定教材 · {{ activeCourse.textbook_title }}</p>
            <p v-if="!courses.some((c) => c.textbook_id)">
              请先在<a href="#domain">领域管理</a>创建课程并绑定教材。
            </p>
          </template>
          <template v-else-if="step === 1"
            ><h2>设置达标要求</h2>
            <div class="basis">
              <label class="field"
                >领域模型<ElSelect
                  :disabled="published"
                  :model-value="extractionId"
                  aria-label="领域模型"
                  placeholder="选择已发布版本"
                  @change="changeBasis($event, 'edition')"
                  ><ElOption
                    v-for="v in editionOptions.filter(
                      (v) => v.kind === 'extraction' && v.status === 'published',
                    )"
                    :key="v.edition_id"
                    :value="v.edition_id"
                    :label="'领域模型 v' + v.number" /></ElSelect
              ></label>
            </div>
            <p
              v-if="
                activeBook &&
                !editionOptions.some((v) => v.kind === 'extraction' && v.status === 'published')
              "
            >
              此课程尚无已发布领域模型。<a :href="'/admin/?textbook=' + bookId + '#textbooks'"
                >查看教材</a
              >
            </p>
            <p v-else-if="extractionId && !standards.length">
              此版缺少任务判据，请核对领域模型发布状态。
            </p>
            <p v-if="modelId && !selectableClaims.length">
              此版本暂无可选任务，请检查任务的评估要求。
            </p>
            <div v-if="modelId && selectableClaims.length" class="tasks">
              <aside>
                <h3>
                  目标任务 <small>{{ draftItems.length }}</small>
                </h3>
                <div class="task-filters">
                  <ElInput
                    v-model="taskSearch"
                    aria-label="搜索任务或知识"
                    placeholder="搜索任务或知识"
                    clearable
                  />
                  <ElSelect
                    v-model="chapterFilter"
                    aria-label="按章筛选"
                    placeholder="全部章节"
                    clearable
                  >
                    <ElOption
                      v-for="ch in chapters.filter((c) => c.tasks.length)"
                      :key="ch.id"
                      :value="ch.id"
                      :label="ch.title"
                    />
                  </ElSelect>
                  <div v-if="!published">
                    <ElButton
                      link
                      type="primary"
                      :disabled="selecting || !filteredClaims.length"
                      @click="selectFiltered(true)"
                      >全选筛选结果（{{ filteredClaims.length }}）</ElButton
                    >
                    <ElButton
                      link
                      :disabled="selecting || !filteredClaims.length"
                      @click="selectFiltered(false)"
                      >清空筛选结果</ElButton
                    >
                  </div>
                  <p v-if="!filteredClaims.length">没有符合条件的任务。</p>
                </div>
                <div
                  v-for="c in filteredClaims"
                  :key="c.claim_ref.claim_id"
                  class="task-option"
                  :class="{
                    current: activeItem?.draft.claim_ref.claim_id === c.claim_ref.claim_id,
                  }"
                >
                  <ElCheckbox
                    :aria-label="'纳入目标：' + taskName(c.task_ref, c.title)"
                    :disabled="published || selecting"
                    :model-value="
                      draftItems.some((i) => i.draft.claim_ref.claim_id === c.claim_ref.claim_id)
                    "
                    @change="toggleTask(c.claim_ref.claim_id, Boolean($event))"
                  />
                  <ElButton
                    link
                    :disabled="
                      !draftItems.some((i) => i.draft.claim_ref.claim_id === c.claim_ref.claim_id)
                    "
                    @click="
                      selectedItem = draftItems.find(
                        (i) => i.draft.claim_ref.claim_id === c.claim_ref.claim_id,
                      )!.key
                    "
                    >{{ taskName(c.task_ref, c.title) }}</ElButton
                  >
                </div>
              </aside>
              <div class="rules">
                <ElButton :disabled="!draftItems.length" @click="preview = true"
                  >预览学生端</ElButton
                >
                <p class="hint">按完整任务评价，前置任务不会自动加入。综合任务单独评价。</p>
                <section
                  v-for="group in selectedGroups"
                  :key="group.items[0]!.key"
                  class="selected-group"
                >
                  <strong>{{ group.name }} · {{ group.items.length }} 项</strong>
                  <ElButton
                    v-for="i in group.items"
                    :key="i.key"
                    link
                    :aria-pressed="activeItem?.key === i.key"
                    @click="selectedItem = i.key"
                  >
                    {{ i.draft.title }}
                  </ElButton>
                </section>
                <ElDialog v-model="preview" title="学生端预览 · 当前目标" width="min(540px,94vw)">
                  <h3>{{ title }}</h3>
                  <section
                    v-for="group in selectedGroups"
                    :key="group.items[0]!.key"
                    class="selected-group"
                  >
                    <strong>{{ group.name }}</strong>
                    <p v-for="i in group.items" :key="i.key">
                      {{ i.draft.title }} · {{ requirement(i) }}
                    </p>
                  </section>
                  <template #footer
                    ><ElButton @click="preview = false">返回目标</ElButton></template
                  >
                </ElDialog>
                <p v-if="!activeItem">勾选一个任务后，可查看它采用的评估要求。</p>
                <section v-for="item in activeItem ? [activeItem] : []" :key="item.key">
                  <h3>
                    {{ taskName(item.claim.definition.task_ref, item.claim.definition.title) }}
                  </h3>
                  <dl v-if="item.claim.definition.aspect_rules?.length" class="aspect-summary">
                    <template v-if="criteriaFor(item, 'independent').length">
                      <dt>完成要求</dt>
                      <dd>
                        <ol>
                          <li v-for="(row, index) in criteriaFor(item, 'independent')" :key="index">
                            {{ row }}
                          </li>
                        </ol>
                      </dd>
                    </template>
                    <template v-for="rule in visibleRules(item)" :key="rule.aspect_code">
                      <dt>
                        {{
                          item.claim.definition.aspects.find((a) => a.code === rule.aspect_code)
                            ?.label ?? rule.aspect_code
                        }}
                      </dt>
                      <dd>
                        {{ rule.evidence_requirements.join('；') }}
                        <ol
                          v-if="
                            rule.aspect_code === 'understanding' &&
                            item.claim.definition.derivation_version === 1
                          "
                        >
                          <li
                            v-for="(row, index) in criteriaFor(item, 'understanding')"
                            :key="index"
                          >
                            {{ row }}
                          </li>
                        </ol>
                      </dd>
                    </template>
                    <template
                      v-if="
                        !item.claim.definition.aspect_rules.some(
                          (r) => r.aspect_code === 'retention',
                        )
                      "
                    >
                      <dt>保持</dt>
                      <dd>对上述方面安排延时复测。</dd>
                    </template>
                  </dl>
                  <p v-else>{{ requirement(item) }}</p>
                </section>
              </div>
            </div>
          </template>
          <template v-else
            ><h2>检查与发布</h2>
            <p class="summary-title">{{ title }}</p>
            <dl>
              <dt>课程</dt>
              <dd>{{ activeCourse?.name }}</dd>
              <dt>领域模型</dt>
              <dd>v{{ editionOptions.find((v) => v.edition_id === extractionId)?.number }}</dd>
            </dl>
            <h3>学生怎样算达标</h3>
            <div v-for="i in draftItems" :key="i.key" class="requirement">
              <strong>{{ i.draft.title }}</strong>
              <p>{{ requirement(i) }}</p>
            </div>
            <ul v-if="editing?.gaps.length">
              <li v-for="gap in editing.gaps" :key="gap.path + gap.code">{{ gap.message }}</li>
            </ul>
            <CourseApplication
              v-if="editing && activeBook && draftItems.length"
              :key="editing.target_ref.revision"
              :target="editing"
              :session="session"
              :chapters="chapters"
              :import-id="activeBook.import_id"
              :textbook-title="activeBook.metadata.title"
              @published="markPublished"
            />
          </template>
        </div>
        <footer>
          <span>第 {{ step + 1 }} 步，共 3 步</span
          ><ElButton v-if="step" :disabled="busy" @click="navigate(step - 1)">上一步</ElButton
          ><ElButton
            v-if="step < 2"
            type="primary"
            :disabled="busy || selecting || (!published && !ready[step])"
            @click="navigate(step + 1)"
            >下一步</ElButton
          >
        </footer>
      </section></template
    >
  </section>
</template>
<style scoped>
.task-filters {
  display: grid;
  gap: 10px;
  margin-bottom: 12px;
}
.task-option {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 40px;
}
.task-option :deep(.el-button) {
  white-space: normal;
  text-align: left;
  line-height: 1.5;
}
.selected-group {
  margin-block: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-light);
  overflow-wrap: anywhere;
}
.selected-group button {
  margin: 0;
  white-space: normal;
  height: auto;
  display: block;
  width: 100%;
  background: transparent;
  border: 0;
  font: inherit;
  text-align: left;
  cursor: pointer;
  min-height: 40px;
  padding: 6px 10px;
}
.selected-group button[aria-pressed='true'] {
  background: var(--admin-selected);
  color: var(--el-color-primary);
}
.draft-state {
  margin-inline-start: auto;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.task-option {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 8px;
  border-radius: 4px;
}
.task-option.current {
  background: var(--admin-selected);
}
.goals-list .admin-list-toolbar {
  display: grid;
  grid-template-columns: minmax(120px, 1fr) minmax(196px, 1.25fr) minmax(190px, 1.6fr) auto auto;
}
.goals-list .admin-list-toolbar :is(.el-select, .el-input) {
  min-width: 0;
  width: 100%;
}
.goals-list .admin-list-toolbar .el-button {
  margin: 0;
}
.goals {
  min-width: 0;
  font-size: 14px;
  color: var(--el-text-color-regular);
}
.page-head,
.wizard footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.page-head {
  margin: 8px 0 20px;
}
.page-head p,
.hint,
.requirement p {
  color: var(--el-text-color-secondary);
  margin: 6px 0 0;
}
.paper {
  background: white;
  border: 1px solid var(--el-border-color);
  border-radius: var(--el-border-radius-base);
  overflow: hidden;
}
.goals h2 {
  font-size: 19px;
  margin: 0;
}
.goals h3 {
  font-size: 15px;
  margin: 0 0 14px;
}
.goals small {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}
.stepper {
  display: flex;
  border-bottom: 1px solid var(--el-border-color);
  background: var(--el-fill-color-lighter);
  padding: 0 16px;
}
.stepper .el-button {
  height: auto;
  margin: 0;
  border-radius: 0;
  padding: 16px 10px;
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: 0;
  background: transparent;
  border-bottom: 2px solid transparent;
  color: var(--el-text-color-regular);
}
.stepper [aria-current='step'] {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary);
  background: white;
  font-weight: 650;
}
.stepper :deep(.el-button > span),
.pick :deep(span) {
  gap: 8px;
}
.stepper b {
  border: 1px solid var(--el-border-color);
  border-radius: 50%;
  width: 23px;
  line-height: 22px;
}
.stepper :disabled {
  opacity: 0.65;
}
.stepbody {
  padding: 26px clamp(16px, 3vw, 42px);
  min-height: 285px;
}
.stepbody h2 {
  margin-bottom: 17px;
}
.field,
.rules label:not(.el-checkbox) {
  display: grid;
  gap: 6px;
  margin: 12px 0;
  font-size: 14px;
}
.field {
  max-width: 540px;
}
.scope-settings {
  margin: 16px 0;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.aspect-summary {
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 10px 16px;
}
.aspect-summary dt {
  font-weight: 600;
}
.aspect-summary dd {
  margin: 0;
}

.pick small {
  white-space: nowrap;
}
.rules fieldset {
  min-width: 0;
  border: 1px solid var(--el-border-color);
  margin: 12px 0;
  padding: 12px;
}
.basis,
.tasks {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
}
.tasks {
  grid-template-columns: minmax(160px, 0.8fr) minmax(0, 2fr);
  border-top: 1px solid var(--el-border-color-light);
  margin-top: 16px;
  padding-top: 20px;
}
.tasks aside {
  padding-right: 16px;
  border-right: 1px solid var(--el-border-color);
}
.pick,
.back {
  cursor: pointer;
  border: 0;
  background: transparent;
  color: var(--el-color-primary);
}
.pick {
  height: auto;
  margin: 0;
  width: 100%;
  padding: 12px 8px;
  text-align: left;
  display: flex;
  justify-content: space-between;
  gap: 8px;
}
.pick :deep(span:first-child) {
  width: 100%;
  justify-content: space-between;
}
.pick[aria-pressed='true'] {
  background: var(--admin-selected);
}
.back {
  padding: 0;
}
.wizard footer {
  padding: 15px 24px;
  border-top: 1px solid var(--el-border-color);
}
.wizard footer > span {
  margin-right: auto;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.summary-title {
  font-size: 20px;
  font-weight: 600;
}
.stepbody dl {
  display: grid;
  grid-template-columns: 6em 1fr;
  gap: 12px;
  margin-bottom: 24px;
}
.stepbody dd {
  margin: 0;
}
.stepbody dt {
  color: var(--el-text-color-secondary);
}
.chip {
  display: inline-block;
  background: var(--el-fill-color-light);
  padding: 4px 8px;
  border-radius: 4px;
  margin: 0 6px 4px 0;
  font-size: 13px;
}
.requirement {
  padding: 12px 0;
  border-top: 1px solid var(--el-border-color-light);
}
.goals [role='alert'] {
  color: var(--el-color-danger);
}
@media (max-width: 959px) {
  .goals-list .admin-list-toolbar {
    grid-template-columns: 1fr 1.1fr auto auto;
  }
  .goals-list .admin-list-toolbar .target-search {
    grid-column: 1 / -1;
    grid-row: 1;
  }
}
@media (max-width: 780px) {
  .basis,
  .tasks {
    grid-template-columns: 1fr;
  }
  .stepper {
    overflow: auto;
    padding: 0;
  }
  .stepper .el-button {
    font-size: 12px;
    padding: 12px 5px;
  }
  .stepper b {
    display: none;
  }
  .tasks aside {
    border-right: 0;
  }
}
</style>
