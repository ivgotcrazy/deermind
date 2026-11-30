<script setup lang="ts">
// 依据会话、角色和学生使用条件选择入口，同步管理当前会话的实时连接。
import { useClientControls } from '../ui/clientControls';
const { Action } = useClientControls();
import { onBeforeUnmount, ref, watch } from 'vue';
import { Realtime } from '../realtime/client';
import type { RealtimeState } from '../realtime/client';
import { useSession } from './session';
import UsageConfirmation from './UsageConfirmation.vue';

defineProps<{ role: 'student' | 'admin' }>();
const emit = defineEmits<{ signOut: [] }>();
const realtimeState = ref<RealtimeState>('idle');
const storageUnavailable = ref(false);
const realtime = new Realtime({
  onState: (value) => (realtimeState.value = value),
  onSessionInvalid: () => void refresh(),
  onStorageUnavailable: () => (storageUnavailable.value = true),
});
const { session, phase, busy, error, refresh, signIn, signOut } = useSession(() => {
  realtime.clearPending();
  emit('signOut');
});
// 工作区按会话重新挂载，连接同步切换以免子组件沿用上一身份的订阅。
watch(session, (value) => realtime.setSession(value), { flush: 'sync' });
onBeforeUnmount(() => realtime.dispose());
</script>

<template>
  <slot
    v-if="phase !== 'authenticated'"
    name="entry"
    :phase="phase"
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
  <section v-else class="auth-card" aria-label="登录身份" :aria-busy="busy">
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-if="session">
      <div class="identity">
        <p>
          已登录：<strong>{{ session.account.display_name }}</strong>
        </p>
        <Action :disabled="busy" @click="signOut">退出登录</Action>
      </div>
      <template v-if="session.account.role !== role">
        <p>当前账号{{ session.account.role === 'admin' ? '属于管理端' : '属于学生端' }}。</p>
        <a :href="session.account.role === 'admin' ? '/admin/' : '/student/'">前往对应入口</a>
      </template>
      <UsageConfirmation
        v-else-if="role === 'student' && session.account.usage_gaps.length"
        :key="session.session_id"
        :session-id="session.session_id"
        :csrf-token="session.csrf_token"
        @changed="refresh()"
      />
    </template>
  </section>
</template>

<style scoped>
.auth-card {
  background: white;
  border: 1px solid var(--color-line);
  border-radius: 0.75rem;
  padding: clamp(1rem, 3vw, 2rem);
}
.identity {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}
[role='alert'] {
  color: var(--study-error-text, #943f31);
}
</style>
