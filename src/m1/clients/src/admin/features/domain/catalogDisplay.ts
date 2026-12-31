/** 领域和课程目录统一到分钟，未保存退出默认保留编辑现场。 */
import { ElMessageBox } from 'element-plus';
const stamp = new Intl.DateTimeFormat('sv-SE', {
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
});
export function catalogTime(value: string) {
  return stamp.format(new Date(value));
}
export async function showNote(text: string) {
  await ElMessageBox.alert(text, '完整备注', {
    confirmButtonText: '关闭',
    customClass: 'catalog-note',
  }).catch(() => {});
}
export async function allowDiscard(pending = false) {
  try {
    await ElMessageBox.confirm(
      pending
        ? '本次保存还没有收到结果。离开后请先核对保存结果。'
        : '离开后，本次未保存的内容将丢失。',
      pending ? '离开前先核对保存结果？' : '放弃未保存的修改？',
      {
        confirmButtonText: pending ? '留下核对' : '继续编辑',
        cancelButtonText: pending ? '仍要离开' : '放弃并离开',
        distinguishCancelAndClose: true,
        closeOnClickModal: false,
      },
    );
    return false;
  } catch (reason) {
    return reason === 'cancel';
  }
}
