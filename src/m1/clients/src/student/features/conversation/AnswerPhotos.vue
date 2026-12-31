<script setup lang="ts">
import { responseLabel, type Response } from '../../../shared/questionResponses';
import { Camera, Image } from '@lucide/vue';
import { useFileDialog } from '@vueuse/core';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../../components/ui/dialog';
import { inject, onBeforeUnmount, ref, watch, nextTick } from 'vue';
import { ApiError, post, putFile } from '../../../shared/api/http';
import { Button } from '../../components/ui/button';
import type { components } from '../../../../../contracts/generated/http/schema';
type Schema = components['schemas'];
const props = defineProps<{
  scope: string;
  session: Pick<Schema['SessionView'], 'session_id' | 'csrf_token'>;
  use: Schema['Ref'];
  round?: Schema['Ref'] | null;
  unit: string;
  selected: string[];
  items: Response[];
  targets: Record<string, string[]>;
  others: string[];
  disabled: boolean;
  readonly: boolean;
}>();
const emit = defineEmits<{
  range: [id: string, keys: string[]];
  change: [ids: string[]];
  pending: [busy: boolean];
}>();
const choosing = ref('');
function toggleRange(id: string, key: string) {
  const current = props.targets[id] ?? props.items.map((r) => r.key);
  const next = current.includes(key) ? current.filter((k) => k !== key) : [...current, key];
  if (next.length) emit('range', id, next);
}
const file = useFileDialog({ multiple: false, accept: 'image/png,image/jpeg', reset: true });
file.onChange((files) => choose(files?.[0]));
const video = ref<HTMLVideoElement>();
const open = ref(false);
const draft = ref<File>();
const preview = ref('');
const enlarged = ref('');
const urls = ref<Record<string, string>>({});
const busy = ref(false);
const notice = ref('');
const controller = new AbortController();
let stream: MediaStream | undefined;
let cameraGeneration = 0;
const headers = inject<Record<string, string>>('study-page', {});
const base = '/api/m1/learning-spaces/{scope_id}/answer-images' as const;
const item = '/api/m1/learning-spaces/{scope_id}/answer-images/{image_id}' as const;
watch(
  () => [...props.selected, ...props.others],
  async (ids) => {
    for (const id of new Set(ids)) {
      if (urls.value[id]) continue;
      try {
        const r = await fetch(item.replace('{scope_id}', props.scope).replace('{image_id}', id), {
          headers: { ...headers, 'X-Expected-Session': props.session.session_id },
          cache: 'no-store',
          signal: controller.signal,
        });
        if (!r.ok) throw Error();
        const blob = await r.blob();
        if (!controller.signal.aborted && !urls.value[id])
          urls.value[id] = URL.createObjectURL(blob);
      } catch {
        notice.value = '照片暂时无法打开，请刷新后再看。';
      }
    }
  },
  { immediate: true },
);
function stop() {
  cameraGeneration++;
  stream?.getTracks().forEach((t) => t.stop());
  stream = undefined;
  if (video.value) video.value.srcObject = null;
}
function close() {
  stop();
  if (preview.value) URL.revokeObjectURL(preview.value);
  preview.value = '';
  draft.value = undefined;
  open.value = false;
  emit('pending', false);
}
onBeforeUnmount(() => {
  controller.abort();
  close();
  Object.values(urls.value).forEach((url) => URL.revokeObjectURL(url));
});
async function start() {
  close();
  notice.value = '';
  emit('pending', true);
  open.value = true;
  await nextTick();
  const generation = ++cameraGeneration;
  try {
    const acquired = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: 'environment' } },
      audio: false,
    });
    if (generation !== cameraGeneration || !video.value) {
      acquired.getTracks().forEach((t) => t.stop());
      return;
    }
    stream = acquired;
    video.value.srcObject = stream;
    await video.value.play();
  } catch {
    if (generation !== cameraGeneration) return;
    close();
    notice.value = '没有打开摄像头，可以选择本机照片。';
  }
}
function choose(image?: File) {
  if (!image) return;
  notice.value = '';
  if (!['image/jpeg', 'image/png'].includes(image.type) || image.size > 33554432 || !image.size) {
    notice.value = '请选择不超过 32 MB 的 JPG 或 PNG 图片。';
    return;
  }
  stop();
  draft.value = image;
  preview.value = URL.createObjectURL(image);
  emit('pending', true);
  open.value = true;
}
function take() {
  const v = video.value;
  if (!v?.videoWidth) return;
  const c = document.createElement('canvas');
  c.width = v.videoWidth;
  c.height = v.videoHeight;
  c.getContext('2d')?.drawImage(v, 0, 0);
  const generation = cameraGeneration;
  c.toBlob(
    (blob) => {
      if (generation === cameraGeneration && blob)
        choose(new File([blob], 'answer.jpg', { type: 'image/jpeg' }));
    },
    'image/jpeg',
    0.94,
  );
}
async function upload() {
  const image = draft.value;
  if (!image || busy.value || !(image.type === 'image/png' || image.type === 'image/jpeg')) return;
  busy.value = true;
  notice.value = '';
  try {
    const params = { scope_id: props.scope };
    const signal = controller.signal;
    const session = props.session;
    const digest = await crypto.subtle.digest('SHA-256', await image.arrayBuffer());
    const record = await post(
      base,
      {
        request_id: crypto.randomUUID(),
        task_use_ref: props.use,
        round_ref: props.round ?? null,
        unit_key: props.unit,
        media_type: image.type,
        byte_count: image.size,
        sha256: Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, '0')).join(''),
      },
      { params, session, signal, headers },
    );
    const result = await putFile(item, image, {
      params: { ...params, image_id: record.image_id },
      headers,
      session,
      signal,
    });
    if (result.status !== 'ready') {
      notice.value = '照片已失效，请重新选择。';
      return;
    }
    emit('change', [...props.selected, record.image_id]);
    await nextTick();
    close();
  } catch (e) {
    notice.value =
      e instanceof ApiError ? e.message : '照片没有上传成功。请检查网络，再点“使用照片”。';
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <div class="photos">
    <div class="row">
      <figure v-for="(id, i) in selected" :key="id">
        <Button
          v-if="urls[id]"
          variant="ghost"
          class="thumbnail"
          :aria-label="'放大作答照片 ' + (i + 1)"
          @click="enlarged = urls[id] ?? ''"
          ><img :src="urls[id]" :alt="'作答照片 ' + (i + 1)"
        /></Button>
        <span v-else-if="!notice" role="status">正在读取照片…</span>
        <Button
          v-if="!readonly"
          variant="ghost"
          size="sm"
          :disabled="disabled"
          @click="
            emit(
              'change',
              selected.filter((x) => x !== id),
            )
          "
          >移除照片 {{ i + 1 }}</Button
        >
        <template v-if="items.length > 1">
          <small v-if="readonly"
            >照片用于{{
              targets[id]
                ? items
                    .filter((r) => targets[id]?.includes(r.key))
                    .map((r) => responseLabel(items, r))
                    .join('、')
                : '本问全部作答项'
            }}</small
          >
          <Button
            v-else
            variant="ghost"
            size="sm"
            :aria-expanded="choosing === id"
            :disabled="disabled"
            @click="choosing = choosing === id ? '' : id"
            >照片用于{{
              targets[id]
                ? items
                    .filter((r) => targets[id]?.includes(r.key))
                    .map((r) => responseLabel(items, r))
                    .join('、')
                : '本问全部作答项'
            }}
            · 调整</Button
          >
          <div
            v-if="choosing === id && !readonly"
            class="row"
            role="group"
            aria-label="照片作答范围"
          >
            <Button
              v-for="r in items"
              :key="r.key"
              variant="outline"
              size="sm"
              :disabled="disabled || (targets[id]?.length === 1 && targets[id]?.includes(r.key))"
              :aria-pressed="!targets[id] || targets[id]?.includes(r.key)"
              @click="toggleRange(id, r.key)"
              >{{ responseLabel(items, r) }}</Button
            >
          </div>
        </template>
      </figure>
    </div>
    <div v-if="!readonly" class="row">
      <template v-if="selected.length + others.length < 6">
        <Button variant="outline" size="sm" :disabled="disabled" @click="start"
          ><Camera />拍照</Button
        >
        <Button variant="ghost" size="sm" :disabled="disabled" @click="file.open()"
          ><Image />传图</Button
        >
      </template>
      <Button
        v-for="(id, i) in others"
        :key="id"
        variant="ghost"
        size="sm"
        :disabled="disabled"
        @click="emit('change', [...selected, id])"
      >
        <img v-if="urls[id]" :src="urls[id]" alt="" class="small" />使用其他小问的照片
        {{ i + 1 }}</Button
      >
    </div>
    <Dialog
      :open="!!enlarged"
      @update:open="
        (show) => {
          if (!show) enlarged = '';
        }
      "
    >
      <DialogContent class="max-h-[92dvh] overflow-auto sm:max-w-4xl">
        <DialogTitle>作答照片</DialogTitle>
        <DialogDescription>查看这张照片的完整内容</DialogDescription>
        <img v-if="enlarged" :src="enlarged" alt="作答原图" class="w-full rounded-lg" />
      </DialogContent>
    </Dialog>
    <p v-if="notice && !draft" role="alert">{{ notice }}</p>
    <Dialog
      :open="open"
      @update:open="
        (value) => {
          if (!value && !busy) close();
        }
      "
    >
      <DialogContent :show-close-button="!busy">
        <DialogTitle>拍照作答</DialogTitle>
        <DialogDescription>请让答案完整、清晰地出现在画面中</DialogDescription>
        <div class="capture">
          <video v-show="!preview" ref="video" muted playsinline></video>
          <img v-if="preview" :src="preview" alt="待上传作答" />
          <p v-if="notice" role="alert">{{ notice }}</p>
          <div class="row">
            <Button variant="ghost" :disabled="busy" @click="close">取消</Button>
            <Button v-if="preview" variant="outline" :disabled="busy" @click="start">重拍</Button>
            <Button v-if="preview" :disabled="busy" @click="upload">{{
              busy ? '正在上传…' : '使用照片'
            }}</Button>
            <Button v-else @click="take">拍下</Button>
          </div>
        </div></DialogContent
      ></Dialog
    >
  </div>
</template>
<style scoped>
.row {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  flex-wrap: wrap;
}
.photos .row button[aria-pressed='true'] {
  background: #eaf1ff;
  color: #2852c4;
  outline: 1px solid #5a83ee;
}
figure {
  display: grid;
  gap: 4px;
  margin: 0.25rem 0;
  max-width: 100%;
}
figure .thumbnail {
  height: auto;
  padding: 0;
  cursor: zoom-in;
}
figure img {
  max-width: min(22rem, 100%);
  max-height: 12rem;
  border-radius: 0.5rem;
}
.small {
  height: 2rem;
  max-width: 3rem;
}
.capture video,
.capture img {
  width: 100%;
  max-height: 55vh;
  object-fit: contain;
  margin: 1rem 0;
  border-radius: 0.75rem;
}
.capture .row {
  justify-content: flex-end;
}
[role='alert'] {
  color: #a23a19;
}
</style>
