<script setup lang="ts">
// 依据会话、角色和学生使用条件选择入口，同步管理当前会话的实时连接。
import type { SignInProps } from './signInForm';
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import { Realtime } from '../realtime/client';
import type { RealtimeState } from '../realtime/client';
import { useSession } from './session';

defineProps<{ role: 'student' | 'admin' }>();
const emit = defineEmits<{ signOut: [] }>();
const realtimeState = ref<RealtimeState>('idle');
const storageUnavailable = ref(false);
const realtime = new Realtime({
  onState: (value) => (realtimeState.value = value),
  onSessionInvalid: () => void refresh(),
  onStorageUnavailable: () => (storageUnavailable.value = true),
});
const { session, phase, busy, error, retryAt, refresh, signIn, signOut } = useSession(() => {
  realtime.clearPending();
  emit('signOut');
});
const entryPhase = computed<SignInProps['phase']>(() =>
  phase.value === 'authenticated' ? 'other' : phase.value,
);
// 工作区按会话重新挂载，连接同步切换以免子组件沿用上一身份的订阅。
watch(session, (value) => realtime.setSession(value), { flush: 'sync' });
onBeforeUnmount(() => realtime.dispose());
</script>

<template>
  <slot
    v-if="phase !== 'authenticated' || session?.account.role !== role"
    name="entry"
    :phase="entryPhase"
    :other-account="session?.account.display_name"
    :sign-out="signOut"
    :retry-at="retryAt"
    :busy="busy"
    :error="error"
    :sign-in="signIn"
    :retry="() => refresh()"
  />
  <slot
    v-else-if="
      session?.account.role === role && (role !== 'student' || !session.account.usage_gaps.length)
    "
    :key="session.session_id"
    name="workspace"
    :session="session"
    :realtime="realtime"
    :busy="busy"
    :error="error"
    :sign-out="signOut"
    :realtime-state="realtimeState"
    :storage-unavailable="storageUnavailable"
    :reconnect="() => realtime.reconnect()"
  />
  <slot
    v-else-if="session"
    :key="session.session_id"
    name="usage"
    :session="session"
    :sign-out="signOut"
    :error="error"
    :refresh="() => refresh()"
  />
</template>
