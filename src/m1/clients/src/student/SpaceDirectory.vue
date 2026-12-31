<script setup lang="ts">
// 学习空间入口按采用版本去重。请求状态由页面持有，切换弹窗不丢失未确认的请求。
import { nextTick, computed, ref, watch } from 'vue';
import { ArrowRight, ChevronRight, ChevronLeft, Plus, RotateCcw } from '@lucide/vue';
import { Button } from './components/ui/button';
import ReadingSelect from './components/ui/ReadingSelect.vue';
import type { components } from '../../../contracts/generated/http/schema';
type Schema = components['schemas'];
const props = defineProps<{
  current?: Schema['SpaceRow'];
  spaces: Schema['SpaceRow'][];
  courses: Schema['CourseOption'][];
  busy: boolean;
  error: string;
  pending?: Schema['CreateSpace'] | Schema['EnterSpace'];
  retryable: boolean;
}>();
const emit = defineEmits<{
  create: [option: Schema['CourseOption']];
  enter: [id: string];
  check: [];
  retry: [];
  reload: [];
  close: [];
  title: [value: string];
}>();
const goals = ref(!props.spaces.length && !props.current);
const course = ref('');
const goalLimit = ref(10);
const spaceLimit = ref(10);
const top = ref<HTMLElement>();
const options = computed(() =>
  Array.from(new Map(props.courses.map((o) => [o.course_id, o.course_name])), ([value, label]) => ({
    value,
    label,
  })),
);
watch(
  options,
  (values) => {
    if (!values.some((v) => v.value === course.value)) course.value = values[0]?.value ?? '';
  },
  { immediate: true },
);
watch(course, () => (goalLimit.value = 10));
const targets = computed(() => props.courses.filter((c) => c.course_id === course.value));
// 同名目标首次发布时两个版本号可能完全相同，只在列表中重名时补充区分信息。
type Entry = Schema['SpaceRow'] | Schema['CourseOption'];
function versionLabel(row: Entry) {
  const revision = 'target_ref' in row ? row.target_ref.revision : row.target_revision;
  return `采用版本 v${row.application_version} · 目标修订 v${revision}`;
}
function labelKey(row: Entry) {
  return JSON.stringify([
    row.target_title,
    versionLabel(row),
    'space_id' in row ? row.textbook_title : '',
  ]);
}
const repeated = computed(() => {
  const seen = new Set<string>(),
    duplicates = new Set<string>();
  for (const row of goals.value ? targets.value : props.spaces) {
    const key = labelKey(row);
    if (seen.has(key)) duplicates.add(key);
    seen.add(key);
  }
  return duplicates;
});
function description(row: Entry) {
  const label = versionLabel(row);
  if (!repeated.value.has(labelKey(row))) return label;
  if ('space_id' in row)
    return (
      label + ' · 创建于 ' + new Date(row.created_at).toLocaleString('zh-CN', { hour12: false })
    );
  return label + ' · 目标编号 ' + row.target_ref.target_id.slice(0, 8);
}
const title = computed(() => (goals.value ? '选择学习目标' : '我的学习空间'));
watch(title, (value) => emit('title', value), { immediate: true });
const total = computed(() => (goals.value ? targets.value.length : props.spaces.length));
const limit = computed(() => (goals.value ? goalLimit.value : spaceLimit.value));
const positions = { goals: 0, spaces: 0 };
async function toggle() {
  const scroller = top.value?.parentElement;
  if (!scroller) return;
  positions[goals.value ? 'goals' : 'spaces'] = scroller.scrollTop;
  goals.value = !goals.value;
  await nextTick();
  scroller.scrollTop = positions[goals.value ? 'goals' : 'spaces'];
  top.value?.focus({ preventScroll: true });
}
function toTop() {
  top.value?.parentElement?.scrollTo({ top: 0 });
  top.value?.focus({ preventScroll: true });
}
async function append() {
  const first = limit.value;
  if (goals.value) goalLimit.value += 10;
  else spaceLimit.value += 10;
  await nextTick();
  top.value?.querySelectorAll<HTMLButtonElement>('.goal button')[first]?.focus();
}
</script>
<template>
  <div
    ref="top"
    class="directory"
    :class="{ standalone: !current, status: pending || (!spaces.length && !courses.length) }"
    tabindex="-1"
    :aria-busy="busy"
  >
    <template v-if="pending">
      <img src="./assets/story.svg" alt="" width="86" height="75" />
      <h1>{{ pending.action === 'create' ? '创建空间' : '进入空间' }}的结果待确认</h1>
      <p role="status">{{ busy ? '正在核对本次操作…' : error }}</p>
      <div class="actions">
        <Button v-if="retryable" variant="ghost" :disabled="busy" @click="emit('retry')"
          >用原请求重试</Button
        >
        <Button class="primary" :disabled="busy" @click="emit('check')">查询本次结果</Button>
      </div>
    </template>
    <template v-else-if="!spaces.length && !courses.length">
      <img src="./assets/story.svg" alt="" width="86" height="75" />
      <h1 v-if="busy" role="status">正在读取学习目标…</h1>
      <template v-else>
        <h1>{{ error ? '学习目标没有加载成功' : '暂时没有可选的学习目标' }}</h1>
        <p>{{ error || '老师发布学习目标后，就可以在这里创建学习空间。' }}</p>
        <Button class="primary" @click="emit('reload')"
          ><RotateCcw />{{ error ? '重新读取学习目标' : '刷新学习目标' }}</Button
        >
      </template>
    </template>
    <template v-else>
      <p v-if="error" class="hint" role="alert">
        {{ error
        }}<Button variant="ghost" :disabled="busy" @click="emit('reload')">重新读取</Button>
      </p>
      <p v-if="busy" role="status">正在读取…</p>
      <template v-if="goals">
        <Button v-if="spaces.length" class="link" variant="ghost" @click="toggle"
          ><ChevronLeft />我的学习空间</Button
        >
        <div v-if="!current" class="title">
          <img src="./assets/flag.svg" alt="" width="86" height="75" />
          <div>
            <h1>{{ title }}</h1>
            <p>选好目标，创建自己的学习空间。</p>
          </div>
        </div>
        <div v-if="options.length" class="course">
          <label for="course">课程</label
          ><ReadingSelect
            id="course"
            v-model="course"
            aria-label="课程"
            :options="options"
            :disabled="busy"
          />
        </div>
        <div class="subtitle">可选的学习目标</div>
        <div
          v-for="item in targets.slice(0, goalLimit)"
          :key="item.application_ref.id"
          class="goal"
        >
          <img src="./assets/book.svg" width="50" height="60" alt="" />
          <div>
            <h3>{{ item.target_title }}</h3>
            <p>
              {{ description(item) }}
            </p>
          </div>
          <Button
            variant="outline"
            :disabled="busy"
            :aria-label="`创建空间，${item.target_title} · ${description(item)}`"
            @click="emit('create', item)"
            >创建空间<Plus
          /></Button>
        </div>
        <div v-if="!busy && !error && !targets.length" class="empty">
          暂时没有可创建空间的新目标。<Button
            variant="ghost"
            :disabled="busy"
            @click="emit('reload')"
            >刷新学习目标</Button
          >
        </div>
      </template>
      <template v-else>
        <h1 v-if="!current">{{ title }}</h1>
        <p>每个空间单独保存学习记录，切换后会回到所选空间的首页。</p>
        <div v-for="item in spaces.slice(0, spaceLimit)" :key="item.space_id" class="goal">
          <img src="./assets/book.svg" width="50" height="60" alt="" />
          <div>
            <h3>
              {{ item.target_title }}<span v-if="item.space_id === current?.space_id">当前</span>
            </h3>
            <p>{{ item.textbook_title }}&emsp;{{ description(item) }}</p>
          </div>
          <Button v-if="item.space_id === current?.space_id" class="primary" @click="emit('close')"
            >继续学习<ArrowRight
          /></Button>
          <Button
            v-else
            variant="outline"
            :disabled="busy"
            :aria-label="`进入空间，${item.target_title} · ${description(item)}`"
            @click="emit('enter', item.space_id)"
            >进入空间<ChevronRight
          /></Button>
        </div>
      </template>
      <div v-if="total > 10" class="actions">
        <span role="status"
          >{{ limit >= total ? '已全部显示 · 共 ' + total : '已显示 ' + limit + ' / ' + total }}
          {{ goals ? '项' : '个' }}</span
        >
        <Button v-if="limit < total" variant="outline" @click="append">加载更多</Button>
        <Button variant="ghost" @click="toTop">回到顶部</Button>
      </div>
      <div v-if="!goals" class="actions">
        <span v-if="!courses.length && !busy && !error">所有可用目标都已创建空间。</span
        ><Button variant="ghost" @click="toggle"><Plus />查看可选目标</Button>
      </div>
    </template>
  </div>
</template>
<style scoped>
.directory {
  color: #1c2b45;
  font:
    16px/24px 'Microsoft YaHei',
    'PingFang SC',
    sans-serif;
  outline: none;
  min-width: 0;
}
.standalone {
  margin: auto;
  width: min(100%, 840px);
  padding: 28px;
  box-shadow: 0 8px 34px #20467609;
  background: white;
  border: 1px solid #dce5f1;
  border-radius: 18px;
}
.status {
  display: grid;
  gap: 14px;
  text-align: center;
  justify-items: center;
  width: min(516px, 100%);
  margin: auto;
}
.title,
.course,
.goal,
.actions {
  display: flex;
  align-items: center;
  gap: 16px;
}
.title {
  margin-bottom: 24px;
}
h1,
h3,
p {
  margin: 0;
}
h1 {
  font-size: 24px;
  line-height: 34px;
  font-weight: 700;
}
h3 {
  font-size: 18px;
  line-height: 28px;
  font-weight: 600;
  overflow-wrap: anywhere;
}
h3 span {
  display: inline-block;
  margin-left: 10px;
  padding: 1px 9px;
  border-radius: 8px;
  font-size: 14px;
  line-height: 23px;
  color: #137462;
  background: #def6ee;
}
p,
.subtitle,
.actions span {
  color: #526580;
}
p {
  margin-top: 4px;
  line-height: 26px;
  overflow-wrap: anywhere;
}
.course {
  background: #f5f8fe;
  border-radius: 14px;
  padding: 16px 20px;
}
.course label {
  flex: none;
}
.course :deep(button) {
  height: 48px;
  border-color: #8295b1;
  text-align: left;
  color: #1c2b45;
  font-weight: 400;
  flex: 1;
  min-width: 0;
}
.subtitle {
  margin-top: 16px;
  font-weight: 600;
}
.goal {
  padding: 16px 6px;
  min-height: 96px;
  gap: 18px;
  border-bottom: 1px solid #dce5f1;
}
.goal:last-child {
  border-bottom: 0;
}
.goal div {
  flex: 1;
  min-width: 0;
}
.goal p {
  line-height: 24px;
}
button {
  font: inherit;
  font-weight: 500;
  font-size: 16px;
  color: #315ed8;
  min-height: 44px;
  border-radius: 10px;
  box-shadow: none;
}
.goal button {
  min-width: 120px;
  height: 48px;
  gap: 6px;
  border-color: #b5c9f7;
}
button.primary {
  color: white;
  background: #315ed8;
  min-height: 48px;
}
button.primary:hover {
  background: #254fc6;
}
button:focus-visible {
  outline: 3px solid #315ed8;
  outline-offset: 1px;
}
.actions {
  justify-content: flex-end;
  padding-top: 12px;
}
.actions span {
  margin-right: auto;
}
.empty {
  padding: 30px;
  display: grid;
  justify-items: center;
}
.hint {
  background: #fff4dc;
  border-radius: 12px;
  color: #755118;
  padding: 8px 16px;
}
@media (max-width: 959px) {
  .goal {
    gap: 12px;
  }
  .standalone {
    padding-inline: 20px;
  }
  h1 {
    font-size: 22px;
    line-height: 32px;
  }
}
</style>
