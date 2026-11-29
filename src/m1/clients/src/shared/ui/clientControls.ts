import { inject, type Component, type InjectionKey } from 'vue';

export const clientControls: InjectionKey<{
  Action: Component;
  Choice: Component;
  Disclosure: Component;
}> = Symbol('clientControls');

export function useClientControls() {
  const controls = inject(clientControls);
  if (!controls) throw new Error('Client controls must be provided at the application entry.');
  return controls;
}
