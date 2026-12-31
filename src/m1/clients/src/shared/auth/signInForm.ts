/** 两个入口共用凭据生命周期。界面分别由各端实现，不保存或自动重发密码。 */
import { nextTick, onBeforeUnmount, ref, watch } from 'vue';

export type SignInProps = {
  phase: 'checking' | 'anonymous' | 'unavailable' | 'other';
  otherAccount?: string;
  signOut: () => Promise<void>;
  busy: boolean;
  error: string;
  retryAt: number;
  signIn: (login: string, password: string) => Promise<void>;
  retry: () => Promise<void>;
};

export function useSignInForm(props: SignInProps) {
  const login = ref('');
  const password = ref('');
  const visible = ref(false);
  const submitting = ref(false);
  const checked = ref(false);
  type Field = { focus: () => void } | { $el: HTMLInputElement };
  function focus(field?: Field) {
    if (field) ('focus' in field ? field : field.$el).focus();
  }
  const accountField = ref<Field>();
  const passwordField = ref<Field>();
  const seconds = ref(0);
  let timer: ReturnType<typeof setTimeout> | undefined;

  function tick() {
    clearTimeout(timer);
    seconds.value = Math.max(0, Math.ceil((props.retryAt - Date.now()) / 1000));
    if (seconds.value) timer = setTimeout(tick, 1000);
  }
  watch(() => props.retryAt, tick, { immediate: true });
  onBeforeUnmount(() => clearTimeout(timer));

  async function submit() {
    if (props.busy || submitting.value || seconds.value) return;
    checked.value = true;
    const id = login.value.trim();
    if (!id || !password.value) {
      focus((id ? passwordField : accountField).value);
      return;
    }
    const value = password.value;
    password.value = '';
    checked.value = false;
    visible.value = false;
    submitting.value = true;
    try {
      await props.signIn(id, value);
    } finally {
      submitting.value = false;
      await nextTick();
      focus(passwordField.value);
    }
  }
  return {
    login,
    password,
    visible,
    checked,
    submitting,
    accountField,
    passwordField,
    seconds,
    submit,
  };
}
