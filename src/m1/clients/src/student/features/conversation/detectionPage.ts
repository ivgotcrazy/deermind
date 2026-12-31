// 新文档仅在原页刷新、能取得该页独占锁时尝试接续。授权由服务端按检测身份核验。
import { onBeforeUnmount, provide } from 'vue';
import { post } from '../../../shared/api/http';
import type { components } from '../../../../../contracts/generated/http/schema';
type Session = Pick<components['schemas']['SessionView'], 'session_id' | 'csrf_token'>;

function secret() {
  return Array.from(crypto.getRandomValues(new Uint8Array(32)), (b) =>
    b.toString(16).padStart(2, '0'),
  ).join('');
}
export function useDetectionPage(key: string, scope: string, session: Session) {
  const storage = key + ':quiz';
  const headers: Record<string, string> = { 'X-Study-Page': secret() };
  provide('study-page', headers);
  let release: (() => void) | undefined;
  let disposed = false;
  onBeforeUnmount(() => {
    disposed = true;
    release?.();
  });
  const ready = (async () => {
    let saved = '';
    try {
      const navigation = performance.getEntriesByType('navigation')[0] as
        PerformanceNavigationTiming | undefined;
      if (navigation?.type === 'reload' && sessionStorage.getItem(storage + ':live'))
        saved = sessionStorage.getItem(storage) ?? '';
    } catch {
      return;
    }
    const [name, previous = '', pending] = saved.split(':');
    if (!navigator.locks) return;
    let lockId = name && previous ? name : crypto.randomUUID();
    const claim = () =>
      new Promise<boolean>((resolve) => {
        void navigator.locks
          .request('study:' + lockId, { ifAvailable: true }, async (lock) => {
            if (!lock || disposed) {
              resolve(false);
              return;
            }
            await new Promise<void>((done) => {
              release = done;
              resolve(true);
            });
          })
          .catch(() => resolve(false));
      });
    let resume = !!previous;
    if (!(await claim())) {
      resume = false;
      lockId = crypto.randomUUID();
      if (!(await claim())) return;
    }
    const next = pending || secret();
    try {
      if (resume) {
        sessionStorage.setItem(storage, [lockId, previous, next].join(':'));
        try {
          await post('/api/m1/learning-spaces/{scope_id}/detection-page', undefined, {
            params: { scope_id: scope },
            session,
            headers: { 'X-Study-Page': previous, 'X-Next-Study-Page': next },
          });
          headers['X-Study-Page'] = next;
        } catch {
          // 断网时保留换代前后凭据。查询会按实际绑定显示检测或占用状态。
          headers['X-Study-Page'] = previous;
          return;
        }
      }
      sessionStorage.setItem(storage, [lockId, headers['X-Study-Page']].join(':'));
    } catch {
      /* 禁用本地存储时不支持刷新接续。 */
    }
  })();
  function remember(active: boolean) {
    try {
      if (active) sessionStorage.setItem(storage + ':live', '1');
      else sessionStorage.removeItem(storage + ':live');
    } catch {
      /* 本页内仍可使用 */
    }
  }
  return { headers, ready, remember };
}
