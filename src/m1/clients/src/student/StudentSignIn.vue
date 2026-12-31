<script setup lang="ts">
// 学生入口负责展示与焦点，提交、密码清除和限流倒计时沿用会话组件。
import { ArrowUpRight, Eye, EyeOff, ArrowRight, UserRound, LockKeyhole } from '@lucide/vue';
import Input from './components/ui/Input.vue';
import { Button } from './components/ui/button';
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
  <div class="student-entry">
    <header>
      <strong><img src="./assets/brand.svg" alt="" width="34" height="34" />DeerMind</strong>
      <a v-if="!busy && phase !== 'other'" href="/admin/">管理端<ArrowUpRight :size="17" /></a>
    </header>
    <div class="entry-scroll">
      <div class="entry-center">
        <section
          :class="{ status: phase !== 'anonymous' && !submitting }"
          aria-labelledby="student-login-title"
        >
          <template v-if="phase === 'anonymous' || submitting">
            <div class="intro">
              <img alt="" src="./assets/teacher.svg" width="116" height="92" />
              <div>
                <h1 id="student-login-title">登录学习空间</h1>
                <p>使用已分配的学生账号</p>
              </div>
            </div>
            <form novalidate :aria-busy="busy" @submit.prevent="submit">
              <div class="field">
                <label for="student-login">学生账号</label>
                <div class="control">
                  <UserRound :size="20" />
                  <Input
                    id="student-login"
                    ref="accountField"
                    v-model="login"
                    name="username"
                    autocomplete="username"
                    autocapitalize="none"
                    :spellcheck="false"
                    :disabled="busy"
                    required
                    maxlength="256"
                    placeholder="请输入学生账号"
                    :aria-invalid="checked && !login.trim()"
                    aria-describedby="account-hint"
                  />
                </div>
                <span v-if="checked && !login.trim()" id="account-hint" role="alert"
                  >请输入学生账号。</span
                >
              </div>
              <div class="field">
                <label for="student-password">密码</label>
                <div class="control">
                  <LockKeyhole :size="20" />
                  <Input
                    id="student-password"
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
                  <Button
                    variant="ghost"
                    type="button"
                    class="visibility"
                    :aria-label="visible ? '隐藏密码' : '显示密码'"
                    :aria-pressed="visible"
                    :disabled="busy"
                    @click="visible = !visible"
                  >
                    <EyeOff v-if="visible" :size="20" /><Eye v-else :size="20" />
                  </Button>
                </div>
                <span v-if="checked && !password" id="password-hint" role="alert"
                  >请输入密码。</span
                >
              </div>
              <div v-if="!busy && (seconds || (error && !retryAt))" class="notice" role="alert">
                {{ seconds ? '尝试次数较多，请在 ' + seconds + ' 秒后重试。' : error }}
              </div>
              <Button
                id="loginSubmit"
                variant="ghost"
                class="primary"
                type="submit"
                :disabled="busy || seconds > 0"
              >
                {{ busy ? '正在登录…' : '登录' }}<ArrowRight v-if="!busy" :size="17" />
              </Button>
            </form>
          </template>
          <template v-else-if="phase === 'other'">
            <img src="./assets/story.svg" alt="" width="86" height="75" />
            <h1 id="student-login-title">当前登录的是管理员账号</h1>
            <p>使用学生功能，请先退出，再用学生账号登录。</p>
            <p v-if="error" role="alert">{{ error }}</p>
            <div class="other-actions">
              <a href="/admin/" class="primary">前往管理端 <ArrowRight :size="17" /></a>
              <Button variant="ghost" :disabled="busy" @click="signOut">退出登录</Button>
            </div>
          </template>
          <template v-else>
            <h1 id="student-login-title">
              {{ phase === 'checking' ? '正在确认登录状态…' : '暂时无法确认登录状态' }}
            </h1>
            <p v-if="error" role="alert">{{ error }}</p>
            <Button
              v-if="phase === 'unavailable'"
              variant="ghost"
              class="primary"
              type="button"
              :disabled="busy"
              @click="retry"
            >
              重新检查登录状态
            </Button>
          </template>
        </section>
      </div>
    </div>
  </div>
</template>
<style scoped>
.student-entry {
  display: grid;
  grid-template-rows: 64px minmax(0, 1fr);
  height: 100dvh;
  color: #1c2b45;
  font:
    16px/24px 'Microsoft YaHei',
    'PingFang SC',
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
  border-bottom: 1px solid #dce5f1;
}
header strong {
  gap: 10px;
  color: #1c2b45;
  font:
    700 24px/24px Arial,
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
  color: #315ed8;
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
  border: 1px solid #dce5f1;
}
h1,
p {
  margin: 0;
}
h1 {
  font-size: 24px;
  line-height: 34px;
  color: #1c2b45;
  font-weight: 700;
}
p {
  color: #526580;
  margin-top: 4px;
}
form,
.field {
  display: grid;
}
form {
  margin-top: 20px;
  gap: 18px;
}
.field {
  gap: 8px;
}
label {
  font-weight: 600;
  color: #1c2b45;
}
.control {
  border: 1px solid #8295b1;
  height: 52px;
  border-radius: 14px;
  min-width: 0;
}
.control:focus-within {
  outline: 3px solid #315ed8;
  outline-offset: 1px;
}
input {
  font: inherit;
  background: transparent;
  color: inherit;
  flex: 1;
  min-width: 0;
  border: 0;
  height: 46px;
  outline: none;
}
input::placeholder {
  color: #526580;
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
  outline: 3px solid #315ed8;
  outline-offset: 1px;
}
.visibility {
  padding: 0;
}
.primary {
  color: white;
  background: #315ed8;
  font-weight: 600;
}
.primary:hover:enabled {
  background: #254fc6;
}
.primary:disabled {
  color: #526580;
  background: #e4ebf5;
}
section > .primary {
  margin-top: 20px;
  width: 100%;
}
[role='alert'] {
  color: #755118;
}
.notice {
  padding: 10px 14px;
  background: #fff4dc;
  border-radius: 10px;
}

.student-entry {
  container-type: size;
}
a {
  color: #526580;
  font-weight: 500;
  min-height: 44px;
  padding-inline: 8px;
  border-radius: 10px;
}
.entry-scroll {
  position: relative;
  isolation: isolate;
  background: linear-gradient(#e6f4ff, #f0f8ff 49%, #d9f0ff);
}
.entry-scroll::before {
  content: '';
  pointer-events: none;
  position: absolute;
  inset: 7% 8% auto;
  height: 43%;
  background: url('./assets/clouds.svg') center top/contain no-repeat;
  z-index: -2;
}
.entry-scroll::after {
  content: '';
  pointer-events: none;
  position: absolute;
  inset: 0;
  z-index: -1;
  background:
    linear-gradient(#e7f4ff00, #eaf6ff 56%, #eaf6ff00 88%),
    url('./assets/meadow.svg') center bottom/100% clamp(132px, 14.074vw, 245px) no-repeat;
}
.entry-center {
  padding: 32px 24px clamp(38px, 12cqh, 124px);
}
section {
  padding: 0 28px 28px;
  width: min(100%, 448px);
  border-radius: 18px;
  box-shadow: 0 14px 48px #295e9114;
}
section > h1 {
  margin-top: 28px;
}
.intro {
  gap: 16px;
  padding-top: 20px;
  border-bottom: 1px solid #dce5f1;
}
.intro p {
  line-height: 26px;
}
.control {
  gap: 10px;
  padding: 0 4px 0 14px;
  color: #526580;
}
input {
  font-size: 18px;
  color: #1c2b45;
}
.visibility {
  width: 44px;
  height: 44px;
  border-radius: 10px;
}
.primary {
  gap: 8px;
  margin-top: 4px;
  min-height: 48px;
  border-radius: 10px;
}
section.status {
  width: min(516px, 100%);
  padding: 28px;
  display: grid;
  justify-items: center;
  text-align: center;
  gap: 14px;
}
.status h1 {
  margin: 0;
}
.other-actions {
  display: flex;
  align-items: center;
  gap: 16px;
}
.other-actions a {
  color: white;
  padding-inline: 20px;
}
@media (max-width: 959px) {
  .entry-center {
    padding: 24px 20px clamp(38px, 12cqh, 124px);
  }
  header {
    padding-inline: 20px;
  }
  header strong {
    font-size: 22px;
  }
  h1 {
    font-size: 22px;
    line-height: 32px;
  }
}
@media (max-width: 470px) {
  .intro img {
    width: 74px;
    height: auto;
  }
  section {
    padding-inline: 16px;
  }
  .entry-center {
    padding-inline: 12px;
  }
}
.control input {
  padding: 0 2px;
  width: auto;
  box-shadow: none;
}
.control .visibility {
  background: none;
  box-shadow: none;
}
button.primary {
  height: auto;
  box-shadow: none;
}
@media (max-height: 629px) {
  .entry-center {
    padding-block: 16px;
  }
  .intro {
    padding-top: 4px;
  }
  .intro img {
    height: 70px;
    width: 92px;
  }
  form {
    margin-top: 12px;
  }
  .entry-scroll::before,
  .entry-scroll::after {
    display: none;
  }
}
</style>
