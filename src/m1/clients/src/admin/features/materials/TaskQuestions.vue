<script setup lang="ts">
// 草稿固定课程题目版本及设问。发布版直接读取和修改题库当前关联，历史发布依据单独保留。
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { ElButton, ElCheckbox, ElCollapse, ElCollapseItem, ElOption, ElSelect } from 'element-plus';
import { get, post } from '../../../shared/api/http';
import type { BookSession, BookTypes } from '../../../shared/book/editions';
import type { Task } from './modelEditing';

type Link = BookTypes['BankTaskAssignment'];
type Item = BookTypes['BankItemView'];
const props = defineProps<{
  courseId: string;
  session: BookSession;
  task: Task;
  taskRef?: BookTypes['TaskRef'];
  links: Link[];
  published: boolean;
  editing: boolean;
}>();
const emit = defineEmits<{ update: [Link[]] }>();
const items = ref<Item[]>([]);
const loading = ref(true);
const error = ref('');
const manage = ref(false);
const itemId = ref('');
const unitKey = ref('');
const canAssess = ref(false);
const controller = new AbortController();
const listPath = '/api/m1/courses/{course_id}/items';
const opts = { session: props.session, signal: controller.signal };
const item = computed(() => items.value.find((i) => i.item_id === itemId.value));
const unit = computed(() => item.value?.content.units?.find((u) => u.key === unitKey.value));
const snapshot = computed(() => props.links.filter((l) => l.task_key === props.task.key));
const active = computed<Link[]>(() =>
  props.published
    ? items.value.flatMap((i) =>
        i.links
          .filter(
            (l) =>
              l.task_ref.object_id === props.taskRef?.object_id &&
              l.task_ref.version === props.taskRef.version,
          )
          .map((l) => ({
            task_key: props.task.key,
            item_id: i.item_id,
            item_version: i.version,
            unit_key: l.unit_key,
            can_assess: l.can_assess,
          })),
      )
    : snapshot.value,
);
const eligible = (link: Link) => {
  const found = items.value.find(
    (i) => i.item_id === link.item_id && i.version === link.item_version,
  );
  return (
    found &&
    !found.content.missing_materials?.length &&
    found.content.units?.some((u) => u.key === link.unit_key && u.answer_basis)
  );
};
const coverage = computed(() => active.value.filter((l) => l.can_assess && eligible(l)).length);
const label = (l: Link) => {
  const i = items.value.find((v) => v.item_id === l.item_id && v.version === l.item_version);
  return (
    (i?.content.title ?? l.item_id) +
    ' · v' +
    l.item_version +
    ' · ' +
    (i?.content.units?.find((u) => u.key === l.unit_key)?.prompt ||
      (l.unit_key === 'whole' ? '整题' : l.unit_key))
  );
};

async function load() {
  loading.value = true;
  error.value = '';
  try {
    const selected: Item[] = [];
    let cursor: string | undefined;
    do {
      const page = await get(listPath, {
        ...opts,
        params: { course_id: props.courseId },
        query: { status: 'approved', cursor },
      });
      for (const row of page.items) {
        if (row.selected_version === null) continue;
        selected.push(
          row.version === row.selected_version
            ? row
            : await get('/api/m1/courses/{course_id}/items/{item_id}', {
                ...opts,
                params: { course_id: props.courseId, item_id: row.item_id },
                query: { version: row.selected_version },
              }),
        );
      }
      cursor = page.next_cursor ?? undefined;
    } while (cursor);
    if (!controller.signal.aborted) items.value = selected;
  } catch (cause) {
    if (!controller.signal.aborted) error.value = (cause as Error).message;
  } finally {
    loading.value = false;
  }
}
onMounted(load);
onBeforeUnmount(() => controller.abort());

function choose(id: string) {
  itemId.value = id;
  unitKey.value = item.value?.content.units?.[0]?.key ?? '';
  canAssess.value = false;
}
async function change(link: Link, remove: boolean) {
  const same = (l: Link) =>
    l.task_key === link.task_key &&
    l.item_id === link.item_id &&
    l.item_version === link.item_version &&
    l.unit_key === link.unit_key;
  if (!props.published) {
    const rest = props.links.filter((l) => !same(l));
    emit('update', remove ? rest : [...rest, link]);
    return;
  }
  const row = items.value.find((i) => i.item_id === link.item_id);
  if (!row || !props.taskRef) return;
  loading.value = true;
  error.value = '';
  try {
    await post(
      '/api/m1/courses/{course_id}/items/commands',
      {
        request_id: crypto.randomUUID(),
        action: remove ? 'unlink' : 'link',
        item_id: row.item_id,
        expected_revision: row.revision,
        change_note: remove ? '从能力任务撤销配题' : '从能力任务核对配题',
        link: {
          task_ref: props.taskRef,
          item_version: link.item_version,
          unit_key: link.unit_key,
          can_assess: link.can_assess,
        },
      },
      { ...opts, params: { course_id: props.courseId } },
    );
    await load();
  } catch (cause) {
    if (!controller.signal.aborted) error.value = (cause as Error).message;
  } finally {
    loading.value = false;
  }
}
function add() {
  if (item.value && unit.value && unitKey.value)
    void change(
      {
        task_key: props.task.key,
        item_id: item.value.item_id,
        item_version: item.value.version,
        unit_key: unitKey.value,
        can_assess: canAssess.value,
      },
      false,
    );
}
</script>
<template>
  <section aria-label="课程配题">
    <h3>课程配题</h3>
    <p v-if="error" role="alert">{{ error }} <ElButton link @click="load">刷新题库</ElButton></p>
    <p v-else-if="loading">正在读取课程题库…</p>
    <p v-else>
      {{ coverage ? '可评价作答单元 · ' + coverage : '缺少能够评价全部必备要求的作答单元' }}
    </p>
    <ul>
      <li v-for="l in active" :key="l.item_id + ':' + l.item_version + ':' + l.unit_key">
        {{ label(l) }} · {{ l.can_assess ? '可评价' : '练习相关' }}
        <ElButton
          v-if="editing || manage"
          link
          type="danger"
          :disabled="loading"
          @click="change(l, true)"
          >移除</ElButton
        >
      </li>
    </ul>
    <ElCollapse v-if="published && snapshot.length">
      <ElCollapseItem title="发布时的配题依据" name="published">
        <p v-for="l in snapshot" :key="l.item_id + ':' + l.item_version + ':' + l.unit_key">
          {{ label(l) }} · {{ l.can_assess ? '可评价' : '练习相关' }}
        </p>
      </ElCollapseItem>
    </ElCollapse>
    <ElButton v-if="published && taskRef" link @click="manage = !manage">{{
      manage ? '收起配题' : '维护配题'
    }}</ElButton>
    <template v-if="editing || manage">
      <label
        >选择课程题目<ElSelect
          :model-value="itemId"
          filterable
          placeholder="已核准题目"
          @change="choose"
        >
          <ElOption
            v-for="i in items"
            :key="i.item_id"
            :value="i.item_id"
            :label="i.content.title + ' · v' + i.version"
          /> </ElSelect
      ></label>
      <template v-if="item">
        <p>{{ item.content.statement }}</p>
        <label
          >作答单元<ElSelect v-model="unitKey" @change="canAssess = false">
            <ElOption
              v-for="u in item.content.units"
              :key="u.key"
              :value="u.key"
              :label="u.prompt || (u.key === 'whole' ? '整题' : u.key)"
            /> </ElSelect
        ></label>
        <p>本题判据 · {{ unit?.answer_basis || '待补充' }}</p>
        <p v-if="item.content.missing_materials?.length">
          待补素材 · {{ item.content.missing_materials.join('、') }}
        </p>
        <ElCheckbox
          v-model="canAssess"
          :disabled="!unit?.answer_basis || Boolean(item.content.missing_materials?.length)"
        >
          已核对题面、作品与判据，能评价本任务全部要求
        </ElCheckbox>
        <ElButton :disabled="!unit || loading" @click="add">保存这项配题</ElButton>
      </template>
    </template>
  </section>
</template>
