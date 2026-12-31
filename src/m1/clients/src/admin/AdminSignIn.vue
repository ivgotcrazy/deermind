<script setup lang="ts">
// 管理员入口负责展示与焦点，提交、密码清除和限流倒计时沿用会话组件。
import { ArrowUpRight, Eye, EyeOff } from '@lucide/vue';
import { ElInput, ElButton } from 'element-plus';
import { useSignInForm, type SignInProps } from '../shared/auth/signInForm';

const props = defineProps<SignInProps>();
const {
  login,
  password,
  visible,
  checked,
  submitting,
  accountField,
  passwordField,
  seconds,
  submit,
} = useSignInForm(props);
</script>
<template>
  <div class="admin-entry">
    <header>
      <strong><img src="./brand.svg" alt="" width="32" height="32" />DeerMind</strong
      ><span>管理后台</span>
      <a v-if="!busy && phase !== 'other'" href="/student/">学生端<ArrowUpRight :size="17" /></a>
    </header>
    <div class="entry-scroll">
      <div class="entry-center">
        <section aria-labelledby="admin-login-title">
          <template v-if="phase === 'anonymous' || submitting">
            <div class="intro">
              <div>
                <h1 id="admin-login-title">登录管理后台</h1>
                <p>使用已分配的管理员账号。</p>
              </div>
            </div>
            <form novalidate :aria-busy="busy" @submit.prevent="submit">
              <div v-if="!busy && (seconds || (error && !retryAt))" class="notice" role="alert">
                {{ seconds ? '尝试次数较多，请在 ' + seconds + ' 秒后重试。' : error }}
              </div>
              <div class="field">
                <label for="admin-account">账号</label>
                <div class="control">
                  <ElInput
                    id="admin-account"
                    ref="accountField"
                    v-model="login"
                    name="username"
                    autocomplete="username"
                    autocapitalize="none"
                    :spellcheck="false"
                    :disabled="busy"
                    required
                    maxlength="256"
                    placeholder="请输入管理员账号"
                    :aria-invalid="checked && !login.trim()"
                    aria-describedby="account-hint"
                  />
                </div>
                <span v-if="checked && !login.trim()" id="account-hint" role="alert"
                  >请输入管理员账号。</span
                >
              </div>
              <div class="field">
                <label for="admin-password">密码</label>
                <div class="control">
                  <ElInput
                    id="admin-password"
                    ref="passwordField"
                    v-model="password"
                    :type="visible ? 'text' : 'password'"
                    name="password"
                    autocomplete="current-password"
                    :disabled="busy"
                    maxlength="128"
                    required
                    placeholder="请输入密码"
                    :aria-invalid="checked && !password"
                    aria-describedby="password-hint"
                  />
                  <ElButton
                    native-type="button"
                    class="visibility"
                    :aria-label="visible ? '隐藏密码' : '显示密码'"
                    :aria-pressed="visible"
                    :disabled="busy"
                    @click="visible = !visible"
                  >
                    <EyeOff v-if="visible" :size="16" /><Eye v-else :size="16" />
                  </ElButton>
                </div>
                <span v-if="checked && !password" id="password-hint" role="alert"
                  >请输入密码。</span
                >
              </div>

              <ElButton
                id="admin-login"
                class="primary"
                native-type="submit"
                :disabled="busy || seconds > 0"
              >
                {{ busy ? '正在登录…' : '登录' }}
              </ElButton>
            </form>
          </template>
          <template v-else-if="phase === 'other'">
            <h1 id="admin-login-title">当前账号属于学生端</h1>
            <p>
              {{ otherAccount }}已登录学生端。要管理课程，请先退出当前账号，再使用管理员账号登录。
            </p>
            <p v-if="error" role="alert">{{ error }}</p>
            <div class="other-actions">
              <ElButton :disabled="busy" @click="signOut">退出登录</ElButton
              ><a class="primary" href="/student/">前往学生端</a>
            </div>
          </template>
          <template v-else>
            <h1 id="admin-login-title">
              {{ phase === 'checking' ? '正在确认登录状态…' : '暂时无法确认登录状态' }}
            </h1>
            <p v-if="error" role="alert">{{ error }}</p>
            <ElButton
              v-if="phase === 'unavailable'"
              class="primary"
              native-type="button"
              :disabled="busy"
              @click="retry"
            >
              重新检查登录状态
            </ElButton>
          </template>
        </section>
      </div>
    </div>
  </div>
</template>
<style scoped>
.admin-entry {
  display: grid;
  grid-template-rows: 60px minmax(0, 1fr);
  height: 100dvh;
  color: #344663;
  font:
    14px/22px 'Segoe UI',
    'Microsoft YaHei UI',
    'Microsoft YaHei',
    sans-serif;
}
header,
header strong,
a,
.control,
button,
.intro {
  display: flex;
  align-items: center;
}
header {
  padding: 0 24px;
  gap: 20px;
  background: white;
  border-bottom: 1px solid #dce3ee;
}
header strong {
  gap: 10px;
  color: #17243b;
  font:
    700 21px/30px 'Segoe UI',
    'Microsoft YaHei UI',
    sans-serif;
  letter-spacing: -0.65px;
}
a {
  margin-left: auto;
  gap: 6px;
  text-decoration: none;
}
a:hover,
.visibility:hover {
  background: #edf3ff;
  color: #2954da;
}
.entry-scroll {
  overflow: auto;
  overscroll-behavior: contain;
  min-height: 0;
}
.entry-center {
  min-height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
}
section {
  margin: auto;
  background: white;
  border: 1px solid #dce3ee;
}
h1,
p {
  margin: 0;
}
h1 {
  font-size: 20px;
  line-height: 30px;
  color: #17243b;
  font-weight: 600;
}
p {
  color: #576883;
  margin-top: 4px;
}
form,
.field {
  display: grid;
}
form {
  margin-top: 20px;
  gap: 20px;
}
.field {
  gap: 6px;
}
label {
  font-weight: 600;
  color: #17243b;
}
.control {
  border: 1px solid #8492a9;
  height: var(--control-height);
  border-radius: 6px;
  min-width: 0;
}
.control:focus-within {
  outline: 2px solid #2954da;
  outline-offset: 2px;
}
.control :deep(input) {
  font: inherit;
  background: transparent;
  color: inherit;
  flex: 1;
  min-width: 0;
  border: 0;
  height: 100%;
  outline: none;
}
.control :deep(input::placeholder) {
  color: #576883;
  opacity: 1;
}
button {
  font: inherit;
  color: inherit;
  border: 0;
  background: none;
  cursor: pointer;
  justify-content: center;
}
button:disabled {
  cursor: wait;
}
button:focus-visible,
a:focus-visible {
  outline: 2px solid #2954da;
  outline-offset: 2px;
}
.visibility {
  padding: 0;
}
.primary {
  color: white;
  background: #2954da;
  font-weight: 600;
}
.primary:hover:enabled {
  background: #1f44bc;
}
.primary:disabled {
  color: #576883;
  background: #e4ebf5;
}
section > .primary {
  margin-top: 20px;
  width: 100%;
}
[role='alert'] {
  color: #a12c27;
}
.notice {
  padding: 10px 14px;
  background: #fff0ee;
  border-radius: 10px;
}

.admin-entry {
  background: #f4f6fa;
  --control-height: 36px;
}
header span {
  padding-left: 20px;
  border-left: 1px solid #dce3ee;
}
a {
  color: #2954da;
  height: var(--control-height);
  padding: 0 4px;
  border-radius: 6px;
}
.entry-center {
  padding: 24px 16px 64px;
}
section {
  width: min(432px, 100%);
  border-radius: 8px;
  padding: 28px 32px 32px;
}
.control :deep(input) {
  padding: 0 12px;
}
.control:focus-within,
.control:hover {
  border-color: #2954da;
}
.control:has([aria-invalid='true']) {
  border-color: #a12c27;
}
.visibility {
  width: var(--control-height);
  height: 100%;
  border-radius: 5px;
}
.primary {
  height: var(--control-height);
  border-radius: 6px;
}
.notice {
  padding: 8px 12px;
  border-radius: 6px;
}
@media (max-width: 1199px) {
  .admin-entry {
    --control-height: 40px;
  }
  header {
    padding-inline: 16px;
  }
}
.control :deep(.el-input__wrapper) {
  padding: 0;
  box-shadow: none;
  background: transparent;
}
.control :deep(.el-input) {
  flex: 1;
  min-width: 0;
  height: 100%;
  font: inherit;
}
.control :deep(.el-input__inner) {
  color: #344663;
  font: inherit;
}
button :deep(span) {
  display: inline-flex;
  align-items: center;
}
.other-actions {
  display: flex;
  align-items: center;
  margin-top: 20px;
  justify-content: flex-end;
  gap: 12px;
}
.other-actions a {
  padding-inline: 16px;
  margin: 0;
  color: white;
}
.other-actions button {
  border: 1px solid #8492a9;
  height: var(--control-height);
}
.intro > div {
  width: 100%;
}
</style>
