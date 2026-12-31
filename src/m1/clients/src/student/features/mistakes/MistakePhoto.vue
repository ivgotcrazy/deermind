<script setup lang="ts">
// 选图和拍照只生成本地预览，学生确认后父组件才建立识别批次。
import { onBeforeUnmount, ref } from 'vue';
import { useFileDialog } from '@vueuse/core';
import { Camera, Image as Picture } from '@lucide/vue';
import { Button } from '../../components/ui/button';

defineProps<{ course: string; supplement: boolean; busy: boolean }>();
const emit = defineEmits<{ choose: [file: File]; back: [] }>();
const photo = ref<File>();
const preview = ref('');
const error = ref('');
const video = ref<HTMLVideoElement>();
const shooting = ref(false);
const picker = useFileDialog({ accept: 'image/jpeg,image/png', multiple: false, reset: true });
let stream: MediaStream | undefined;
let generation = 0;

function release() {
  generation++;
  shooting.value = false;
  stream?.getTracks().forEach((track) => track.stop());
  stream = undefined;
  if (video.value) video.value.srcObject = null;
  if (preview.value) URL.revokeObjectURL(preview.value);
  preview.value = '';
  photo.value = undefined;
}
onBeforeUnmount(release);

async function choose(file?: File) {
  if (!file) return;
  release();
  const token = generation;
  error.value = '';
  if (
    !['image/jpeg', 'image/png'].includes(file.type) ||
    !file.size ||
    file.size > 8 * 1024 * 1024
  ) {
    error.value = '请选择不超过 8 MB 的 JPG 或 PNG 图片。';
    return;
  }
  const image = new Image();
  preview.value = URL.createObjectURL(file);
  image.src = preview.value;
  try {
    await image.decode();
    if (token !== generation) return;
    if (image.naturalWidth * image.naturalHeight > 24000000) {
      release();
      error.value = '照片超过 2400 万像素，请缩小后再试。';
      return;
    }
    photo.value = file;
  } catch {
    if (token !== generation) return;
    release();
    error.value = '图片无法打开，请重新选择。';
  }
}
picker.onChange((files) => choose(files?.[0]));

async function start() {
  release();
  const token = generation;
  error.value = '';
  shooting.value = true;
  try {
    const camera = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: 'environment' } },
      audio: false,
    });
    if (token !== generation || !video.value) {
      camera.getTracks().forEach((track) => track.stop());
      return;
    }
    stream = camera;
    video.value.srcObject = stream;
    await video.value.play();
  } catch {
    if (token !== generation) return;
    release();
    error.value = '摄像头没有打开，请允许相机权限或选择图片。';
  }
}
function capture() {
  const current = video.value;
  if (!current?.videoWidth) return;
  const canvas = document.createElement('canvas');
  canvas.width = current.videoWidth;
  canvas.height = current.videoHeight;
  const context = canvas.getContext('2d');
  if (!context) return;
  context.drawImage(current, 0, 0);
  const token = generation;
  canvas.toBlob(
    (blob) => {
      if (token !== generation) return;
      if (blob) void choose(new File([blob], 'photo.jpg', { type: 'image/jpeg' }));
      else error.value = '没有拍到照片，请再试一次。';
    },
    'image/jpeg',
    0.94,
  );
}
</script>
<template>
  <section class="picker">
    <div class="drop">
      <Picture v-if="!preview && !shooting" class="art" aria-hidden="true" />
      <strong>{{ supplement ? '拍清缺少的条件和配图' : '一张照片可以拍多道题' }}</strong>
      <span>{{ course }}</span>
      <span>拍全题干、小问和配图，先裁去姓名、学校和批注。</span>
      <video v-show="shooting" ref="video" muted playsinline aria-label="相机预览"></video>
      <img v-if="photo" :src="preview" alt="本机照片预览" />
      <div class="actions">
        <template v-if="shooting">
          <Button variant="outline" @click="release">取消拍照</Button>
          <Button @click="capture"><Camera />拍下照片</Button>
        </template>
        <template v-else>
          <Button :variant="photo ? 'outline' : 'default'" :disabled="busy" @click="start"
            ><Camera />{{ photo ? '重拍' : '拍照' }}</Button
          >
          <Button variant="outline" :disabled="busy" @click="picker.open()"
            ><Picture />{{ photo ? '重新选图' : '选择图片' }}</Button
          >
          <Button v-if="photo" :disabled="busy" @click="emit('choose', photo)">{{
            supplement ? '使用补图' : '开始识别'
          }}</Button>
        </template>
      </div>
    </div>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-else-if="!busy">核对后再上传。只收录勾选的原题和必要配图，不收录你的作答。</p>
    <Button v-if="supplement" :disabled="busy" variant="link" @click="emit('back')"
      >取消补图</Button
    >
  </section>
</template>
<style scoped>
.picker {
  padding: 4px 26px 22px;
  color: #586b87;
  overflow: auto;
}
.drop {
  display: grid;
  justify-items: center;
  text-align: center;
  gap: 6px;
  padding: 26px 14px;
  background: #f5f8fe;
  border: 1px dashed #b3c8ec;
  border-radius: 12px;
}
.art {
  width: 68px;
  height: 56px;
  padding: 9px;
  background: white;
  color: #4877e5;
  border: 1px solid #ccdcf8;
  border-radius: 9px;
  box-shadow: -5px 4px #dce8ff;
  transform: rotate(-7deg);
  margin-bottom: 9px;
}
strong {
  font-size: 17px;
  color: #1c2b45;
}
img,
video {
  max-width: 100%;
  max-height: 34dvh;
  object-fit: contain;
  margin: 8px 0;
}
.actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 14px;
}
.actions button {
  min-width: 112px;
  height: 42px;
}
p {
  font-size: 14px;
  margin-top: 14px;
}
p[role='alert'] {
  color: #a34818;
}
</style>
