/** 在当前标签页保存创建领域的原请求，恢复时核对账号与草稿结构。 */

const STORAGE_KEY = 'deermind-domain-create-pending-v1';

export type CreateDraft = Readonly<{
  request_id: string;
  name: string;
  remark?: string;
  coverage?: string;
  description?: string;
}>;

/** 清理账号不符或字段不合格的草稿。存储访问与 JSON 解析错误由调用方处理。 */
export function readCreateDraft(accountId: string): CreateDraft | null {
  const raw = sessionStorage.getItem(STORAGE_KEY);
  if (!raw) return null;
  const value: unknown = JSON.parse(raw);
  if (
    value &&
    typeof value === 'object' &&
    'accountId' in value &&
    value.accountId === accountId &&
    'request_id' in value &&
    typeof value.request_id === 'string' &&
    'name' in value &&
    typeof value.name === 'string'
  ) {
    const remark = 'remark' in value ? value.remark : undefined;
    const coverage = 'coverage' in value ? value.coverage : undefined;
    const description = 'description' in value ? value.description : undefined;
    if (
      (remark === undefined || typeof remark === 'string') &&
      (coverage === undefined || typeof coverage === 'string') &&
      (description === undefined || typeof description === 'string')
    ) {
      return { request_id: value.request_id, name: value.name, remark, coverage, description };
    }
  }
  clearCreateDraft();
  return null;
}

export function saveCreateDraft(accountId: string, draft: CreateDraft): void {
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ accountId, ...draft }));
}

export function clearCreateDraft(): void {
  try {
    sessionStorage.removeItem(STORAGE_KEY);
  } catch {
    // 浏览器禁用存储时，本页仍可维护内存中的草稿。
  }
}
