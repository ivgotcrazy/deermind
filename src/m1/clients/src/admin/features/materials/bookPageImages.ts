/** 在详情或框选窗口内，同一原页只读一次，关闭或切换内容时释放图片。 */
import { ref, watch, type Ref } from 'vue';
import type { BookSession } from '../../../shared/book/editions';

export function useBookPageImages(
  ids: Ref<string[]>,
  book: () => string,
  session: () => BookSession,
) {
  const images = ref<Record<string, string>>({}),
    errors = ref<Record<string, boolean>>({});
  const attempt = ref(0);
  watch(
    [ids, book, () => session().session_id, attempt],
    async ([pages, bookId, sessionId], _, cleanup) => {
      const controller = new AbortController(),
        urls: string[] = [];
      cleanup(() => {
        controller.abort();
        urls.forEach((url) => URL.revokeObjectURL(url));
      });
      images.value = {};
      errors.value = {};
      await Promise.all(
        [...new Set(pages)].map(async (id) => {
          try {
            const response = await fetch(
              '/api/m1/textbooks/' +
                encodeURIComponent(bookId) +
                '/editions/pages/' +
                encodeURIComponent(id),
              {
                credentials: 'same-origin',
                headers: { 'X-Expected-Session': sessionId },
                signal: controller.signal,
              },
            );
            if (!response.ok) throw Error();
            const blob = await response.blob();
            if (controller.signal.aborted) return;
            const url = URL.createObjectURL(blob);
            urls.push(url);
            images.value[id] = url;
          } catch {
            if (!controller.signal.aborted) errors.value[id] = true;
          }
        }),
      );
    },
    { immediate: true },
  );
  return { images, errors, retry: () => attempt.value++ };
}
