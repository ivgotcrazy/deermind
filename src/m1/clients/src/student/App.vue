<script setup lang="ts">
// 组合学生端身份入口、课程选择与学习空间，依会话状态展示对应页面。
import AuthGate from '../shared/auth/AuthGate.vue';
import UsageConfirmation from './UsageConfirmation.vue';
import CourseSelection from './CourseSelection.vue';
import StudentSignIn from './StudentSignIn.vue';
</script>

<template>
  <main class="student-app">
    <AuthGate role="student">
      <template #entry="entry">
        <StudentSignIn v-bind="entry" />
      </template>
      <template #usage="{ session, signOut, error, refresh }">
        <UsageConfirmation
          :session-id="session.session_id"
          :csrf-token="session.csrf_token"
          :name="session.account.display_name"
          :auth-error="error"
          @changed="refresh"
          @exit="signOut"
        />
      </template>
      <template
        #workspace="{
          session,
          realtime,
          busy,
          error,
          signOut,
          realtimeState,
          storageUnavailable,
          reconnect,
        }"
      >
        <CourseSelection
          :key="session.session_id"
          :session="session"
          :realtime="realtime"
          :sign-out="signOut"
          :signing-out="busy"
          :auth-error="error"
          :realtime-state="realtimeState"
          :storage-unavailable="storageUnavailable"
          :reconnect="reconnect"
        />
      </template>
    </AuthGate>
  </main>
</template>

<style scoped>
.student-app {
  max-width: none;
  padding: 0;
}
</style>
