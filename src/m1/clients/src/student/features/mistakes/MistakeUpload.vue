<script setup lang="ts">
// 原图仅保留在本次窗口中。核对、修正、补图均以整题为单位，未选中的题不会提交。
import { computed, nextTick, ref } from 'vue';
import { Check, Crop, ImagePlus, Pencil, RefreshCw, X } from '@lucide/vue';
import { CheckboxRoot, CheckboxIndicator } from 'reka-ui';
import type { BookSession, BookTypes } from '../../../shared/book/editions';
import DeliveredQuestion from '../../../shared/DeliveredQuestion.vue';
import { questionTypes } from '../../../shared/questionResponses';
import { Button } from '../../components/ui/button';
import Textarea from '../../components/ui/Textarea.vue';
import Input from '../../components/ui/Input.vue';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../../components/ui/dialog';
import CandidateEdit from './CandidateEdit.vue';
import NotebookReviews from './NotebookReviews.vue';
import MistakePhoto from './MistakePhoto.vue';
import PhotoRegion from './PhotoRegion.vue';
import { eligible, useRecognition } from './useRecognition';

type Candidate = BookTypes['RecognitionCandidate'];
const props = defineProps<{ course: string; scope: string; session: BookSession }>();
const emit = defineEmits<{ close: []; busy: []; refresh: []; retake: [] }>();
const {
  photos,
  candidates,
  chosen,
  selected,
  receipts,
  submitted,
  error,
  retry,
  expired,
  busy,
  status,
  polling,
  recognize,
  confirm,
  close,
} = useRecognition(
  props.scope,
  props.session,
  () => emit('busy'),
  () => emit('refresh'),
);
const picker = ref(true);
const supplement = ref<Candidate>();
const editing = ref('');
const selecting = ref<{ image: string; target?: Candidate }>();
const viewer = ref<HTMLElement>();
const locked = computed(() => busy.value || !!retry.value || expired.value);
const needReview = computed(
  () => chosen.value.filter((c) => c.scope_decision === 'uncertain').length,
);
const results = { added: '已收录', existing: '原来已有', pending: '已提交审核', failed: '未收录' };
const summary = computed(() => {
  const list = Object.values(receipts.value);
  return (Object.keys(results) as (keyof typeof results)[])
    .map((k) => {
      const count = list.filter((r) => r.status === k).length;
      return count ? results[k] + ' ' + count + ' 题' : '';
    })
    .filter(Boolean)
    .join('，');
});

function ready() {
  picker.value = false;
  supplement.value = undefined;
  selecting.value = undefined;
  editing.value = '';
}
const reviewIds = computed(() =>
  Object.values(receipts.value).flatMap((row) => (row.review_id ? [row.review_id] : [])),
);
const leaving = ref<'retake' | 'close'>();
const unfinished = computed(() =>
  candidates.value.some((c) => !submitted(c) && c.scope_decision !== 'outside'),
);
async function finish(retake = false, discard = false) {
  if (
    !discard &&
    (editing.value || selecting.value || unfinished.value || polling.value || retry.value)
  ) {
    leaving.value = retake ? 'retake' : 'close';
    return;
  }
  leaving.value = undefined;
  if ((busy.value && !polling.value) || !(await close())) return;
  if (retake) emit('retake');
  else emit('close');
}
function choose(c: Candidate, checked: boolean) {
  if (!checked) selected.value.delete(c.candidate_id);
  else if (eligible(c) && !submitted(c)) selected.value.set(c.candidate_id, c.revision);
}
async function crop(image: string, target?: Candidate) {
  selecting.value = { image, target };
  await nextTick();
  viewer.value?.querySelector<HTMLElement>('[tabindex="0"]')?.focus();
}
</script>
<template>
  <Dialog :open="true" @update:open="!$event && finish()">
    <DialogContent
      class="w-auto gap-0 overflow-hidden rounded-2xl p-0 sm:max-w-none"
      :show-close-button="false"
      @pointer-down-outside.prevent
    >
      <section class="upload" :class="{ wide: !picker }">
        <header>
          <div>
            <DialogTitle>{{
              picker ? (supplement ? '补充照片' : '拍照或上传') : '核对题目'
            }}</DialogTitle>
            <DialogDescription>{{
              picker
                ? '请先看清照片里的题目和配图。'
                : '请勾选自己做错的题，核对所有小问、选项、空位和配图。'
            }}</DialogDescription>
          </div>
          <Button
            variant="ghost"
            size="icon"
            aria-label="关闭"
            :disabled="busy && !polling"
            @click="finish()"
            ><X
          /></Button>
        </header>
        <MistakePhoto
          v-if="picker"
          :course="course"
          :supplement="!!supplement"
          :busy="locked"
          @choose="recognize($event, ready, supplement)"
          @back="ready"
        />
        <div v-else class="body">
          <section ref="viewer" class="viewer" aria-label="原图">
            <div class="bar">
              <strong>原图</strong>
              <Button variant="link" :disabled="busy" @click="finish(true)"
                ><RefreshCw />重拍</Button
              >
            </div>
            <div v-for="(src, image, index) in photos" :key="image">
              <div class="photo-head">
                <span>{{ index ? '补图 ' + index : '照片' }}</span>
                <Button
                  v-if="!selecting"
                  variant="link"
                  :disabled="locked || !!editing"
                  @click="crop(image)"
                  ><Crop />框选补识别</Button
                >
              </div>
              <PhotoRegion
                :key="selecting?.image === image ? 'select' : 'preview'"
                :src="src"
                :busy="locked"
                :selecting="selecting?.image === image"
                :initial="selecting?.target?.box"
                @cancel="selecting = undefined"
                @crop="recognize(image, ready, selecting?.target, $event)"
              />
            </div>
          </section>
          <section class="candidates" aria-label="识别结果">
            <div class="bar">
              <strong>识别出 {{ candidates.length }} 题</strong><span>核对后勾选整道题</span>
            </div>
            <p v-if="!candidates.length && !busy && !error">
              没有识别出完整题目。请在原图上框选一道题，或重拍一张。
            </p>
            <article
              v-for="(c, i) in candidates"
              :key="c.candidate_id + '-' + c.revision"
              :class="{ selected: chosen.includes(c) }"
            >
              <div class="heading">
                <CheckboxRoot
                  class="box"
                  :aria-label="'勾选第 ' + (i + 1) + ' 题'"
                  :model-value="!!submitted(c) || chosen.includes(c)"
                  :disabled="locked || !eligible(c) || !!submitted(c) || !!editing || !!selecting"
                  @update:model-value="choose(c, $event === true)"
                >
                  <CheckboxIndicator><Check :size="16" /></CheckboxIndicator>
                </CheckboxRoot>
                <strong>第 {{ i + 1 }} 题</strong>
                <span>{{ c.card ? questionTypes[c.card.question_type] : '待补全' }}</span>
                <Button
                  v-if="c.card && !submitted(c) && !editing && !selecting"
                  variant="link"
                  :disabled="locked"
                  :aria-label="'更正第 ' + (i + 1) + ' 题'"
                  @click="editing = c.candidate_id"
                  ><Pencil />更正</Button
                >
              </div>
              <CandidateEdit
                v-if="c.card && editing === c.candidate_id"
                :card="c.card"
                :busy="locked"
                @cancel="editing = ''"
                @save="recognize(c.image_id, ready, c, undefined, $event)"
              />
              <DeliveredQuestion
                v-else-if="c.card"
                :card="c.card"
                original
                readonly
                :button="Button"
                :field="Textarea"
                :input="Input"
              />
              <p v-else>{{ c.title }}</p>
              <p v-if="receipts[c.candidate_id]" class="result">
                {{ results[receipts[c.candidate_id]!.status] }}
                {{ receipts[c.candidate_id]!.reason }}
                {{ receipts[c.candidate_id]!.display_changed ? '已按本次收录更新。' : '' }}
              </p>
              <p v-else-if="submitted(c)" class="result">已提交</p>
              <template v-if="!submitted(c)">
                <p v-for="change in c.changes" :key="change" class="warning">
                  {{ change }}，请再次核对。
                </p>
                <p v-if="c.gaps.length || !c.card || c.state === 'failed'" class="warning">
                  {{ c.gaps.join(' ') || '题目不完整，请补图或重新框选。' }}
                </p>
                <p v-if="c.scope_decision === 'outside'" class="warning">
                  不在本课范围内，暂不收录。{{ c.reason }}
                </p>
                <p v-else-if="c.scope_decision === 'uncertain'" class="warning">
                  需要审核课程归属，通过后才能收录。{{ c.reason }}
                </p>
                <div v-if="!editing && !selecting" class="fix">
                  <Button variant="link" :disabled="locked" @click="crop(c.image_id, c)"
                    ><Crop />重新框选</Button
                  >
                  <Button
                    variant="link"
                    :disabled="locked"
                    @click="
                      supplement = c;
                      picker = true;
                    "
                    ><ImagePlus />补图</Button
                  >
                </div>
              </template>
            </article>
          </section>
        </div>
        <footer v-if="!picker || status || error">
          <div class="message">
            <p v-if="status" role="status">{{ status }}</p>
            <p v-else-if="error" role="alert">
              {{ error }} <Button v-if="retry" variant="link" @click="retry()">重试</Button>
            </p>
            <template v-else-if="!picker">
              <p v-if="summary" role="status">{{ summary }}</p>
              <p v-if="!summary || chosen.length">
                已选 {{ chosen.length }} 题<span v-if="needReview"
                  >，其中 {{ needReview }} 题需审核</span
                >
              </p>
            </template>
          </div>
          <template v-if="!picker">
            <NotebookReviews
              v-if="reviewIds.length"
              :session="session"
              :scope="scope"
              :review-ids="reviewIds"
              @busy="emit('busy')"
              @refresh="emit('refresh')"
            />
            <Button variant="outline" :disabled="busy && !polling" @click="finish()">{{
              summary ? '回错题本' : '取消'
            }}</Button>
            <Button
              v-if="!expired && (!summary || unfinished)"
              :disabled="locked || !!editing || !!selecting || !chosen.length"
              @click="confirm"
              >{{ needReview && needReview === chosen.length ? '提交审核' : '确认收录' }}</Button
            >
          </template>
        </footer>
        <Dialog :open="!!leaving" @update:open="!$event && (leaving = undefined)">
          <DialogContent class="rounded-2xl sm:max-w-md">
            <DialogTitle>{{ leaving === 'retake' ? '重新拍照？' : '离开本次核对？' }}</DialogTitle>
            <DialogDescription>{{
              retry
                ? '收录结果还没确认。离开后请先核对错题本和收录进度。'
                : '未提交的题和修改将丢失。已提交的题不会受影响。'
            }}</DialogDescription>
            <div class="flex justify-end gap-3">
              <Button variant="outline" @click="leaving = undefined">继续核对</Button>
              <Button @click="finish(leaving === 'retake', true)">确认离开</Button>
            </div>
          </DialogContent>
        </Dialog>
      </section>
    </DialogContent>
  </Dialog>
</template>
<style scoped src="./mistakeUpload.css"></style>
