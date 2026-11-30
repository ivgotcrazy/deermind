/** 定义两端共用的控件注入接口，由各自的应用入口选择实际组件。 */
import { inject, type Component, type InjectionKey } from 'vue';

export const clientControls: InjectionKey<{
  Action: Component;
  Choice: Component;
  Disclosure: Component;
}> = Symbol('clientControls');

/** 在已提供控件的组件树中调用。入口缺少提供方时立即报错。 */
export function useClientControls() {
  const controls = inject(clientControls);
  if (!controls) throw new Error('Client controls must be provided at the application entry.');
  return controls;
}
