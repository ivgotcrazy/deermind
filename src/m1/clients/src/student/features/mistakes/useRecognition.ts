// 一个核对窗口持有一个批次。网络中断后按原请求号重试，受理后只读工作进度。
import { computed, inject, onBeforeUnmount, ref, shallowRef } from 'vue';
import type { paths } from '../../../../../contracts/generated/http/schema';
import { ApiError, get, post, postAccepted, putFile } from '../../../shared/api/http';
import type { BookSession, BookTypes } from '../../../shared/book/editions';

const base = '/api/m1/learning-spaces/{scope_id}/mistakes/batches';
const detail = '/api/m1/learning-spaces/{scope_id}/mistakes/batches/{batch_id}';
const confirmPath = '/api/m1/learning-spaces/{scope_id}/mistakes/batches/{batch_id}/confirm';
type Receipt =
  paths[typeof confirmPath]['post']['responses'][200]['content']['application/json']['results'][number];
type Candidate = BookTypes['RecognitionCandidate'];
type Revision = Pick<Candidate, 'candidate_id' | 'revision'>;

export function eligible(c: Candidate) {
  return c.state === 'ready' && c.card !== null && !c.gaps.length && c.scope_decision !== 'outside';
}

export function useRecognition(
  scope_id: string,
  session: BookSession,
  blocked: () => void,
  changed: () => void,
) {
  const lifetime = new AbortController();
  const { signal } = lifetime;
  const headers = inject<Record<string, string>>('study-page');
  // 每次请求独立计时，超时不终止整批核对。卸载时仍立即中止在途请求。
  const options = () => ({
    session,
    headers,
    signal: AbortSignal.any([signal, AbortSignal.timeout(60_000)]),
  });
  const batch = shallowRef<BookTypes['RecognitionBatch']>();
  const photos = ref<Record<string, string>>({});
  const selected = ref<Map<string, number>>(new Map());
  const receipts = ref<Record<string, Receipt>>({});
  const status = ref('');
  const error = ref('');
  const expired = ref(false);
  const retry = shallowRef<() => void>();
  const polling = ref(false);
  const busy = computed(() => !!status.value);
  const candidates = computed(() => batch.value?.candidates ?? []);
  const chosen = computed(() =>
    candidates.value.filter(
      (c) => selected.value.get(c.candidate_id) === c.revision && eligible(c) && !submitted(c),
    ),
  );
  const submitted = (c: Candidate) =>
    c.state === 'confirmed' ||
    (receipts.value[c.candidate_id] && receipts.value[c.candidate_id]!.status !== 'failed');
  const params = () => ({ scope_id, batch_id: batch.value!.batch_id });
  let timer: ReturnType<typeof setTimeout> | undefined;

  function release() {
    clearTimeout(timer);
    for (const url of Object.values(photos.value)) URL.revokeObjectURL(url);
    photos.value = {};
    selected.value.clear();
    batch.value = undefined;
    receipts.value = {};
    retry.value = undefined;
  }
  onBeforeUnmount(() => {
    lifetime.abort();
    release();
  });

  async function run(label: string, action: () => Promise<void>) {
    if (signal.aborted || busy.value) return;
    retry.value = undefined;
    error.value = '';
    status.value = label;
    try {
      await action();
    } catch (e) {
      if (signal.aborted) return;
      if (e instanceof ApiError && e.code === 'interaction_busy') {
        blocked();
        return;
      }
      if (e instanceof ApiError && [404, 410].includes(e.status)) {
        expired.value = true;
        error.value = '这次识别已失效，请重新选择照片。已经提交的题不受影响。';
      } else if (e instanceof ApiError && e.status === 409) {
        error.value = '题目已变化，请刷新后重新核对。';
        retry.value = () =>
          void run('正在刷新…', async () => {
            await refresh();
            for (const [id, revision] of selected.value) {
              if (
                !candidates.value.some(
                  (c) =>
                    c.candidate_id === id &&
                    c.revision === revision &&
                    eligible(c) &&
                    !submitted(c),
                )
              )
                selected.value.delete(id);
            }
          });
      } else if (e instanceof ApiError && [413, 422].includes(e.status)) {
        error.value =
          e.status === 413
            ? '图片过大，请缩小后重试。'
            : '暂时无法识别，请检查照片、选区或更正内容。';
      } else {
        error.value =
          e instanceof DOMException && e.name === 'TimeoutError'
            ? '请求超时，请重试。'
            : '暂时无法确认结果，请重试。';
        retry.value = () => void run(label, action);
      }
    } finally {
      if (!polling.value) status.value = '';
    }
  }

  async function refresh() {
    const result = await get(detail, { ...options(), params: params() });
    if (result.state === 'closed') throw new ApiError(410, 'closed', '批次已关闭');
    if (!signal.aborted) batch.value = result;
    return result;
  }

  // 不因进度查询失败再发一次识别。关闭时停止轮询，由服务端释放未确认草稿。
  function follow(work_id: string) {
    polling.value = true;
    status.value = '正在识别题目…';
    timer = setTimeout(() => {
      polling.value = false;
      status.value = '';
      void run('正在识别题目…', async () => {
        const result = await refresh();
        if (signal.aborted) return;
        const job = result.jobs.find((item) => item.work_id === work_id);
        if (!job) throw new Error('未找到本次识别进度');
        if (job.state === 'running') {
          follow(work_id);
          return;
        }
        if (job.state === 'failed' || job.issues.length)
          error.value = job.issues.join(' ') || '本次识别失败，可以框选或重拍。';
      });
    }, 1500);
  }

  function recognize(
    input: File | string,
    accepted: () => void,
    replaces?: Candidate,
    region?: number[],
    edits: BookTypes['LocalEdit'][] = [],
  ) {
    const batchRequest = crypto.randomUUID(),
      register = crypto.randomUUID(),
      request_id = crypto.randomUUID();
    const target = replaces ? reference(replaces) : undefined;
    let image_id = typeof input === 'string' ? input : '';
    void run('正在准备识别…', async () => {
      if (!batch.value) {
        const current = await post(
          base,
          { request_id: batchRequest },
          { ...options(), params: { scope_id } },
        );
        if (signal.aborted) return;
        batch.value = current;
      }
      if (!image_id && typeof input !== 'string') {
        const hash = await crypto.subtle.digest('SHA-256', await input.arrayBuffer());
        const digest = Array.from(new Uint8Array(hash), (x) =>
          x.toString(16).padStart(2, '0'),
        ).join('');
        const image = await post(
          '/api/m1/learning-spaces/{scope_id}/mistakes/batches/{batch_id}/images',
          {
            request_id: register,
            media: input.type === 'image/png' ? 'image/png' : 'image/jpeg',
            size: input.size,
            digest,
          },
          { ...options(), params: params() },
        );
        if (!image.uploaded)
          await putFile(
            '/api/m1/learning-spaces/{scope_id}/mistakes/batches/{batch_id}/images/{image_id}',
            input,
            { ...options(), params: { ...params(), image_id: image.image_id } },
          );
        if (signal.aborted) return;
        image_id = image.image_id;
        photos.value[image_id] = URL.createObjectURL(input);
      }
      const job = await postAccepted(
        '/api/m1/learning-spaces/{scope_id}/mistakes/batches/{batch_id}/recognitions',
        { request_id, image_id, region, replaces: target, edits },
        { ...options(), params: params() },
      );
      if (signal.aborted) return;
      if (target) {
        selected.value.delete(target.candidate_id);
        delete receipts.value[target.candidate_id];
      }
      accepted();
      follow(job.work_id);
    });
  }
  function reference({ candidate_id, revision }: Candidate): Revision {
    return { candidate_id, revision };
  }

  function confirm() {
    const body = { request_id: crypto.randomUUID(), selected: chosen.value.map(reference) };
    if (!body.selected.length) return;
    void run('正在收录…', async () => {
      const { results } = await post(confirmPath, body, { ...options(), params: params() });
      if (signal.aborted) return;
      for (const result of results) {
        receipts.value[result.candidate_id] = result;
        if (result.status !== 'failed') selected.value.delete(result.candidate_id);
      }
      changed();
    });
  }
  const closeRequest = crypto.randomUUID();
  async function close() {
    clearTimeout(timer);
    polling.value = false;
    if (batch.value && !expired.value) {
      status.value = '正在关闭…';
      try {
        await post(
          '/api/m1/learning-spaces/{scope_id}/mistakes/batches/{batch_id}/close',
          { request_id: closeRequest },
          { ...options(), params: params() },
        );
      } catch (e) {
        if (signal.aborted) return;
        if (e instanceof ApiError && e.code === 'interaction_busy') {
          blocked();
          return;
        }
        if (!(e instanceof ApiError && [404, 410].includes(e.status))) {
          error.value = '关闭未成功，请再次关闭。已收录的题不受影响。';
          status.value = '';
          return;
        }
      }
    }
    release();
    return true;
  }
  return {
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
  };
}
