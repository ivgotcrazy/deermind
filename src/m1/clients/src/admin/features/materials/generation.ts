/** 通过教材助手生成教材版本草稿，按最初的生成请求轮询收据。 */
import { get, postAccepted } from '../../../shared/api/http';
import type { BookSession, BookTypes } from '../../../shared/book/editions';

/** 版本列表跟踪教材内容与领域模型的结果，评估标准仍等待最终收据。 */
export async function generateBookDraft(
  options: { session: BookSession; signal: AbortSignal },
  importId: string,
  job: BookTypes['EditionJob'],
  message: string,
  request: string = crypto.randomUUID(),
) {
  const work = await postAccepted(
    '/api/m1/material-imports/{import_id}/messages',
    { request_id: request, message, edition_job: job },
    { ...options, params: { import_id: importId } },
  );
  // 教材内容在受理时已有版本行，列表负责展示后续状态。
  if (job.action !== 'assess') return work.request_ref;
  for (;;) {
    options.signal.throwIfAborted();
    const result = await get('/api/m1/requests/receipt', {
      ...options,
      query: {
        request_id: request,
        action: 'product.converse_material_assistant',
        resource_kind: 'material_import',
        resource_id: importId,
      },
    });
    if (
      result.business_state === 'failed' ||
      result.receipt_state === 'rejected' ||
      result.business_state === 'needs_input'
    )
      throw Error(result.error?.message ?? '生成未完成，请核对原件或任务后重试。');
    if (result.receipt_state === 'completed') return work.request_ref;
    await new Promise((resolve) => setTimeout(resolve, 2000));
  }
}
