<script setup lang="ts">
import Textarea from './ui/Textarea.vue';
import { Button } from './ui/button';
import { computed, ref, watch } from 'vue';
import {
  ChartNoAxesColumn,
  CircleCheckBig,
  CircleDashed,
  Sprout,
  Footprints,
  ChevronRight,
  ChevronDown,
  ArrowRight,
  ArrowUp,
  BookOpen,
  ClipboardCheck,
} from '@lucide/vue';
import type { BookSession, BookTypes } from '../../shared/book/editions';
import { get, post } from '../../shared/api/http';
import { counts, goalProgress, progressChange, labels } from '../features/book/goalProgress';
import { badgeLabels } from '../features/book/growth';
import { Dialog, DialogContent, DialogTitle } from './ui/dialog';
import LearningCalendar from './LearningCalendar.vue';
import mentor from '../assets/mentor.svg';
import medal from '../assets/medal.svg';
import story from '../assets/story.svg';
import flag from '../assets/flag.svg';
import dateArt from '../assets/date.svg';

const props = defineProps<{
  goal: string;
  items: BookTypes['GoalItem'][];
  session: BookSession;
  space: string;
  status?: BookTypes['SpaceGoalView'];
  evaluation?: BookTypes['GoalEvaluation'];
  busy: boolean;
  error: string;
  notice: string;
  refresh: number;
  locked: boolean;
}>();
const emit = defineEmits<{
  send: [text: string];
  study: [stat: number];
  book: [];
  records: [day?: string];
  resume: [row: BookTypes['ActivityView']];
  quiz: [];
  retry: [];
  reload: [];
  challenge: [id: string];
  retest: [item: BookTypes['RetestSuggestion']];
  defer: [item: BookTypes['RetestSuggestion']];
}>();
const question = defineModel<string>({ required: true });
const growth = ref<BookTypes['LearningGrowth']>();
const failed = ref(false),
  reload = ref(0),
  calendar = ref(false),
  expanded = ref(false),
  recordError = ref(false);
const records = ref<BookTypes['ActivitySearchPage']>();
const celebrated = ref('');
const award = computed(
  () =>
    growth.value?.badges
      .filter((b) => b.earned_at)
      .sort((a, b) => Date.parse(b.earned_at!) - Date.parse(a.earned_at!))[0],
);
watch(
  () => [props.space, props.refresh, reload.value],
  (_, __, cleanup) => {
    const request = new AbortController();
    cleanup(() => request.abort());
    const signal = request.signal,
      session = props.session;
    failed.value = recordError.value = false;
    get('/api/m1/learning-spaces/{space_id}/growth', {
      session,
      params: { space_id: props.space },
      signal,
    })
      .then((r) => {
        if (!signal.aborted) growth.value = r;
      })
      .catch(() => {
        if (!signal.aborted) failed.value = true;
      });
    get('/api/m1/learning-spaces/{scope_id}/activity-history', {
      session,
      params: { scope_id: props.space },
      signal,
      query: { continuable: true, learning_only: true, limit: 50 },
    })
      .then((r) => {
        if (!signal.aborted) records.value = r;
      })
      .catch(() => {
        if (!signal.aborted) recordError.value = true;
      });
  },
  { immediate: true },
);
watch([growth, () => props.busy], async ([data, busy], _, cleanup) => {
  if (!data || busy || document.hidden) return;
  const waiting = data.badges.filter((b) => b.pending);
  if (!waiting.length) return;
  let active = true;
  cleanup(() => {
    active = false;
  });
  try {
    const receipt = await post(
      '/api/m1/learning-spaces/{space_id}/badge-notices',
      { request_id: crypto.randomUUID(), badges: waiting.map((b) => b.badge) },
      { session: props.session, params: { space_id: props.space } },
    );
    if (!active) return;
    celebrated.value = waiting
      .filter((b) => receipt.badges.includes(b.badge))
      .map(
        (b) =>
          badgeLabels[b.category].title + ' · ' + b.threshold + ' ' + badgeLabels[b.category].unit,
      )
      .join('、');
  } catch {
    /* 提示失败不影响成就墙。 */
  }
});
const checking = ref(false),
  challengeError = ref('');
const challenge = computed(() => growth.value?.challenge);
const daily = computed(() =>
  challenge.value && ['ready', 'doing', 'done'].includes(challenge.value.status)
    ? challenge.value
    : undefined,
);
let request: BookTypes['DailyCommand'] | undefined;
async function runChallenge() {
  const item = challenge.value;
  if (!item || props.busy || checking.value) return;
  if (item.activity_id) {
    emit('challenge', item.activity_id);
    return;
  }
  const action = item.status === 'prepare' ? 'prepare' : 'start';
  if (
    !request ||
    request.action !== action ||
    request.day !== item.day ||
    request.challenge_ref !== item.challenge_ref
  ) {
    request = {
      day: item.day,
      request_id: crypto.randomUUID(),
      action,
      challenge_ref: item.challenge_ref,
    };
  }
  checking.value = true;
  challengeError.value = '';
  try {
    const receipt = await post('/api/m1/learning-spaces/{scope_id}/daily-challenge', request, {
      params: { scope_id: props.space },
      session: props.session,
    });
    request = undefined;
    if (receipt.activity_id) {
      emit('challenge', receipt.activity_id);
      return;
    }
    const state = await get('/api/m1/learning-spaces/{space_id}/growth', {
      params: { space_id: props.space },
      session: props.session,
    });
    if (growth.value) growth.value.challenge = state.challenge;
    if (state.challenge?.status === 'prepare') challengeError.value = '挑战正在更新。';
  } catch {
    challengeError.value = '暂时没能确认挑战状态。';
  } finally {
    checking.value = false;
  }
}
watch([challenge, () => props.busy], ([item, busy]) => {
  if (item?.status === 'prepare' && !busy && !checking.value && !challengeError.value)
    void runChallenge();
});
const lessons = computed(() => {
  const page = records.value;
  if (!page) return [];
  const roots = new Set<string>();
  return page.match_ids.flatMap((id) => {
    const current = page.items.find((v) => v.activity_ref.activity_id === id);
    if (!current || !page.continuable_ids.includes(id) || roots.has(current.root_id)) return [];
    const root = page.items.find((v) => v.activity_ref.activity_id === current.root_id);
    if (root?.root_id === challenge.value?.activity_id) return [];
    if (!root || !['explanation', 'question_answer'].includes(root.type)) return [];
    roots.add(root.root_id);
    const step = current.lesson?.plan?.find((v) => v.key === current.lesson?.current_step)?.text;
    const title = root.topic || root.name;
    return [
      {
        current,
        title,
        detail: step || current.topic || current.name,
        time: new Date(current.started_at).toLocaleString('zh-CN', {
          timeZone: 'Asia/Shanghai',
          month: 'numeric',
          day: 'numeric',
          hour: '2-digit',
          minute: '2-digit',
        }),
      },
    ];
  });
});
const first = computed(() => lessons.value[0]);
const retest = computed(() =>
  props.status?.deferred_on === props.status?.learning_day
    ? undefined
    : props.status?.due_retests?.[0],
);
const guideCount = computed(() => [first.value, retest.value, daily.value].filter(Boolean).length);
const rows = computed(() => goalProgress(props.items, props.evaluation));
const values = computed(() => counts(rows.value));
const previous = computed(() => progressChange(props.items, props.status?.previous_week));
function trend(index: number) {
  const diff = values.value[index]! - previous.value![index]!;
  return !diff ? '持平' : (diff > 0 ? '+' : '−') + Math.abs(diff);
}
function submit() {
  if (!props.busy && !props.locked && question.value.trim()) emit('send', question.value);
}
</script>
<template>
  <main class="home-scroll" aria-label="学习首页">
    <div class="home-body">
      <section class="growth" aria-label="成长感知">
        <img class="teacher" :src="mentor" alt="" />
        <div class="hello">
          <h2>
            {{
              growth?.greeting ||
              (growth?.days ? '欢迎回来，今天也一起学吧！' : '你好，我是小鹿老师！')
            }}
          </h2>
          <div v-if="growth && !growth.days" class="invite">哪里不明白，随时都可以问我。</div>
          <Button v-if="failed" variant="ghost" class="link" @click="reload++"
            >学习足迹暂时没连上，重新查看</Button
          >
          <div v-else-if="growth" class="dayline">
            <Button variant="ghost" class="days" @click="calendar = true">
              <Footprints :size="21" />累计学习 <b>{{ growth.days }}</b> 天
              <ChevronRight :size="17" />
            </Button>
            <span v-if="growth.today" class="lit"><CircleCheckBig :size="18" />今日已打卡</span>
            <span v-else-if="growth.days" class="quiet"><CircleDashed :size="18" />今日未打卡</span>
          </div>
        </div>
        <Button
          v-if="award && !failed"
          variant="ghost"
          class="achievement"
          @click="emit('study', 6)"
        >
          <img :src="medal" alt="" /><span
            ><b
              >{{ badgeLabels[award.category].title }} · {{ award.threshold }}
              {{ badgeLabels[award.category].unit }}</b
            ><span class="link">全部成就 <ChevronRight :size="17" /></span
          ></span>
        </Button>
      </section>
      <div v-if="celebrated" class="line celebration" role="status">
        获得新成就 {{ celebrated
        }}<Button variant="ghost" class="link far" @click="celebrated = ''">知道了</Button>
      </div>
      <section class="overview panel">
        <div class="line">
          <h3>学习概况</h3>
          <span class="summary">{{ goal }} · 共 {{ rows.length }} 项能力</span
          ><small v-if="previous && status" class="far">与 7 天前相比</small>
        </div>
        <div v-if="!status" class="empty">
          <img :src="story" width="80" alt="" />
          <div>
            {{ notice
            }}<Button variant="ghost" class="link" @click="emit('reload')">重新加载</Button>
          </div>
        </div>
        <template v-else>
          <div v-if="status.evaluation_processing" class="line waiting">
            {{ notice
            }}<Button variant="ghost" class="link" @click="emit('reload')">查看更新</Button>
          </div>
          <div v-if="!values[0]" class="empty">
            <img :src="story" width="88" alt="" />
            <div>
              <h3>这里还没有评价记录</h3>
              <Button variant="ghost" class="link" @click="emit('study', 5)">
                看看能学什么 <ArrowRight :size="17" />
              </Button>
            </div>
          </div>
          <template v-else>
            <div class="stats">
              <Button
                v-for="(icon, index) in [ChartNoAxesColumn, CircleCheckBig, Sprout, CircleDashed]"
                :key="index"
                variant="ghost"
                class="column"
                :class="'s' + index"
                @click="emit('study', index)"
              >
                <span class="label"><component :is="icon" :size="20" />{{ labels[index] }}</span
                ><span class="count"
                  ><b>{{ values[index] }}</b> 项
                  <small v-if="previous">{{ trend(index) }}</small></span
                >
              </Button>
            </div>
            <div v-if="rows.length > values[0]!" class="more">
              另有 {{ rows.length - values[0]! }} 项还没在这里评过<Button
                variant="ghost"
                class="link"
                @click="emit('study', 4)"
              >
                看看有哪些 <ChevronRight :size="17" />
              </Button>
            </div> </template
        ></template>
      </section>
      <Button v-if="recordError" variant="ghost" class="link" @click="reload++">
        学习记录暂时没连上，重新查看
      </Button>
      <div v-if="challengeError" role="status" class="line waiting">
        {{ challengeError
        }}<Button
          variant="ghost"
          class="link"
          @click="
            challengeError = '';
            reload++;
          "
          >重新查看</Button
        >
      </div>
      <div v-else-if="challenge?.status === 'invalid'" role="status">今天的挑战题已不可用。</div>
      <div v-if="guideCount" class="guides" :class="['', 'solo', 'partial', 'trio'][guideCount]">
        <section v-if="first" class="panel guide g0">
          <img class="ill" :src="story" alt="" />
          <div class="kind">接着学</div>
          <h3>{{ first.title }}</h3>
          <div class="inv">上次学到「{{ first.detail }}」</div>
          <small>{{ first.time }}</small>
          <div class="actions">
            <Button
              variant="ghost"
              class="action primary"
              :disabled="busy"
              @click="emit('resume', first.current)"
            >
              继续学习 <ArrowRight :size="17" /></Button
            ><Button
              v-if="lessons.length > 1"
              variant="ghost"
              class="link"
              :aria-expanded="expanded"
              @click="expanded = !expanded"
            >
              {{ expanded ? '收起' : '还有 ' + (lessons.length - 1) + ' 个' }}
              <ChevronDown :size="17" />
            </Button>
          </div>
        </section>
        <section v-if="daily" class="panel guide g1">
          <img class="ill" :src="flag" alt="" />
          <div class="kind">每日挑战</div>
          <h3>{{ daily.topic }}</h3>
          <div class="inv">
            {{ daily.status === 'done' ? '今天这一题，你已经试过啦。' : '还记得怎么算吗？' }}
          </div>
          <small>1 道题 · 只练习，不计入能力评价</small>
          <div class="actions">
            <b v-if="daily.status === 'done'" class="finished"
              >今日挑战已完成 <CircleCheckBig :size="20"
            /></b>
            <Button
              v-else
              variant="ghost"
              class="action"
              :disabled="busy || checking"
              @click="runChallenge"
              >{{ checking ? '正在确认…' : daily.status === 'doing' ? '继续挑战' : '开始挑战'
              }}<ArrowRight :size="17"
            /></Button>
          </div>
        </section>
        <section v-if="retest" class="panel guide g2">
          <img class="ill" :src="dateArt" alt="" />
          <div class="kind">复测提醒</div>
          <h3>{{ retest.title }}</h3>
          <div class="inv">
            {{
              retest.aspect_code === 'understanding'
                ? '上次你讲清了道理，还记得为什么吗？'
                : retest.aspect_code === 'transfer'
                  ? '上次的迁移题你做对了，再换个场景试试？'
                  : '上次你能独立算出来，隔了几天，再试一道吗？'
            }}
          </div>
          <small>1 道题 · 结果计入能力评价</small>
          <div class="actions">
            <Button variant="ghost" class="action" :disabled="busy" @click="emit('retest', retest)">
              去复测 <ArrowRight :size="17" /></Button
            ><Button variant="ghost" class="later" :disabled="busy" @click="emit('defer', retest)"
              >明天再说</Button
            >
          </div>
        </section>
      </div>
      <section
        v-if="expanded && lessons.length > 1"
        class="also panel"
        aria-label="其他可继续的学习"
      >
        <div v-for="row in lessons.slice(1, 3)" :key="row.current.root_id">
          <b>{{ row.title }}</b><Button
            variant="ghost"
            class="link"
            :disabled="busy"
            @click="emit('resume', row.current)"
          >
            继续学习 <ChevronRight :size="17" /></Button
          ><span>{{ row.detail }} · {{ row.time }}</span>
        </div>
        <Button
          v-if="lessons.length > 3 || records?.next_cursor"
          variant="ghost"
          class="link"
          @click="emit('records')"
        >
          查看全部教学记录 <ChevronRight :size="17" />
        </Button>
      </section>
      <form class="ask panel" @submit.prevent="submit">
        <div class="line">
          <Textarea
            v-model="question"
            rows="1"
            maxlength="4000"
            :readonly="locked"
            aria-label="问问老师"
            placeholder="今天想学什么？或者有什么问题想问小鹿老师？"
            @keydown.enter.exact="
              (e: KeyboardEvent) => {
                if (!e.isComposing) {
                  e.preventDefault();
                  submit();
                }
              }
            "
          />
          <Button
            variant="ghost"
            type="submit"
            aria-label="发送问题"
            class="send"
            :disabled="locked || busy || !question.trim()"
          >
            <ArrowUp :size="22" />
          </Button>
        </div>
        <div class="tools">
          <Button variant="ghost" type="button" class="action" @click="emit('book')">
            <BookOpen :size="18" />看教材</Button
          ><Button
            variant="ghost"
            type="button"
            class="action"
            :disabled="busy"
            @click="emit('quiz')"
          >
            <ClipboardCheck :size="18" />测一测
          </Button>
        </div>
        <div v-if="error" class="line waiting" role="alert">
          {{ error
          }}<Button variant="ghost" type="button" class="link" @click="emit('retry')"
            >重新检查</Button
          >
        </div>
      </form>
    </div>
    <Dialog v-if="growth && calendar" v-model:open="calendar"
      ><DialogContent :aria-describedby="undefined"
        ><DialogTitle>学习日历</DialogTitle
        ><LearningCalendar
          :growth="growth"
          :space="space"
          :session="session"
          @day="
            calendar = false;
            emit('records', $event);
          " /></DialogContent
    ></Dialog>
  </main>
</template>
<style scoped src="./studentHome.css"></style>
