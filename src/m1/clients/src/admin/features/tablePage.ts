/** 后台只共享每页条数。筛选条件和当前页归各自的表格所有。 */
import { ref } from 'vue';

export const pageSizes = [10, 20, 50, 100];
const storageKey = 'deermind.admin.rowsPerPage';
export const pageSize = ref(10);
try {
  const saved = Number(localStorage.getItem(storageKey));
  if (pageSizes.includes(saved)) pageSize.value = saved;
} catch {
  // 禁用本地存储时仍能在本次访问中调整每页条数。
}

export function setPageSize(size: number) {
  if (!pageSizes.includes(size)) return;
  pageSize.value = size;
  try {
    localStorage.setItem(storageKey, String(size));
  } catch {
    // 隐私模式或配额不足时沿用内存中的选择。
  }
}
