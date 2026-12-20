<script setup lang="ts">
// 按管理端地址片段选择工作区，退出登录时清除建域草稿并回到领域页。
import {
  ElConfigProvider,
  ElButton,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
} from 'element-plus';
import zhCn from 'element-plus/es/locale/lang/zh-cn';
import { ref } from 'vue';
import { useMediaQuery } from '@vueuse/core';
import {
  PanelLeft,
  PanelLeftClose,
  Layers,
  MessagesSquare,
  Target,
  GraduationCap,
  UserRound,
} from '@lucide/vue';

import AuthGate from '../shared/auth/AuthGate.vue';
import AdminSignIn from './AdminSignIn.vue';
import DomainWorkspace from './features/domain/DomainWorkspace.vue';
import { clearCreateDraft } from './features/domain/draft';
import TextbookWorkspace from './features/materials/TextbookWorkspace.vue';
import ActivityGuides from './features/interaction/ActivityGuides.vue';
import TargetWorkspace from './features/learning/TargetWorkspace.vue';
import SpaceWorkspace from './features/learning/SpaceWorkspace.vue';

const small = useMediaQuery('(max-width: 900px)');
const collapsed = ref(false);
const menuOpen = ref(false);
const definitionPages = [
  { id: 'domain', icon: Layers, label: '领域管理' },
  { id: 'interaction', icon: MessagesSquare, label: '交互活动' },
  { id: 'targets', icon: Target, label: '学习目标' },
] as const;
type Page = (typeof definitionPages)[number]['id'] | 'spaces' | 'textbooks';
function route(): Page {
  const id = location.hash.slice(1).split('?')[0];
  if (id === 'claims' || id === 'evaluation') return 'domain';
  if (
    id === 'spaces' ||
    (id === 'textbooks' && new URLSearchParams(location.search).has('textbook'))
  )
    return id;
  return definitionPages.find((p) => p.id === id)?.id ?? 'domain';
}
const selection = ref<Page>(route());
const domainWorkspace = ref<InstanceType<typeof DomainWorkspace>>();
window.addEventListener('hashchange', () => {
  selection.value = route();
});
function navigate(page: Page) {
  if (page === 'domain') domainWorkspace.value?.backToList();
  window.location.hash = page;
  selection.value = page;
}

function resetWorkspace() {
  clearCreateDraft();
  selection.value = 'domain';
}
</script>

<template>
  <ElConfigProvider :locale="zhCn">
    <div class="admin-app">
      <AuthGate role="admin" @sign-out="resetWorkspace">
        <template #entry="entry">
          <AdminSignIn v-bind="entry" />
        </template>
        <template
          #workspace="{
            session,
            busy,
            error,
            signOut,
            realtimeState,
            reconnect,
            storageUnavailable,
          }"
        >
          <div
            class="admin-frame"
            :class="{ 'nav-closed': !small && collapsed, 'nav-open': small && menuOpen }"
            @keydown.esc="menuOpen = false"
          >
            <header class="admin-topbar">
              <ElButton
                text
                aria-label="切换导航栏"
                aria-controls="admin-nav"
                :aria-expanded="small ? menuOpen : !collapsed"
                @click="small ? (menuOpen = !menuOpen) : (collapsed = !collapsed)"
                ><component
                  :is="(small ? !menuOpen : collapsed) ? PanelLeft : PanelLeftClose"
                  :size="17"
              /></ElButton>
              <div id="admin-path">
                <span>{{
                  definitionPages.find((p) => p.id === selection)?.label ??
                  (selection === 'spaces' ? '学习空间' : '领域管理')
                }}</span>
              </div>
              <ElDropdown trigger="click" :disabled="busy" @command="signOut">
                <ElButton
                  text
                  aria-label="管理员账号与退出登录"
                  :title="session.account.display_name"
                  ><UserRound :size="15" /> 管理员</ElButton
                >
                <template #dropdown>
                  <ElDropdownMenu>
                    <ElDropdownItem disabled>{{ session.account.display_name }}</ElDropdownItem>
                    <ElDropdownItem command="sign-out">退出登录</ElDropdownItem>
                  </ElDropdownMenu>
                </template>
              </ElDropdown>
            </header>

            <ElButton
              v-if="small && menuOpen"
              class="nav-mask"
              aria-label="收起导航"
              @click="menuOpen = false"
            />
            <aside
              id="admin-nav"
              class="admin-sidebar"
              :inert="small ? !menuOpen : collapsed"
              @click="menuOpen = false"
            >
              <strong class="deer-brand"
                ><svg viewBox="0 0 32 32" width="32" height="32" aria-hidden="true">
                  <rect width="32" height="32" rx="9" fill="#325bf5" />
                  <path
                    d="M6 6l1 6 9 5 9-5 1-6M11 5v9m10-9v9m-5-6v10"
                    fill="none"
                    stroke="white"
                    stroke-width="1.8"
                    stroke-linecap="round"
                  />
                  <path d="M6 16l9 4 1 7-7-5zm20 0-9 4-1 7 7-5z" fill="#fff" /></svg
                >DeerMind</strong
              >
              <div id="course-nav"></div>
              <nav aria-label="管理功能">
                <div class="admin-nav-group" aria-label="内容与定义">
                  <p>内容与定义</p>
                  <ElButton
                    v-for="page in definitionPages"
                    :key="page.id"
                    text
                    :aria-current="
                      (selection === 'textbooks' ? 'domain' : selection) === page.id
                        ? 'page'
                        : undefined
                    "
                    @click="navigate(page.id)"
                  >
                    <component :is="page.icon" :size="17" />{{ page.label }}
                  </ElButton>
                </div>
                <div class="admin-nav-group" aria-label="学习运行">
                  <p>学习运行</p>
                  <ElButton
                    text
                    :aria-current="selection === 'spaces' ? 'page' : undefined"
                    @click="navigate('spaces')"
                  >
                    <GraduationCap :size="17" />学习空间
                  </ElButton>
                </div>
              </nav>
            </aside>

            <main class="admin-main">
              <p v-if="error" role="alert">{{ error }}</p>
              <p v-if="storageUnavailable" role="status">
                待核对的消息暂存在本页，刷新后可能丢失。
              </p>
              <p v-if="realtimeState === 'reconnecting'" role="status">实时连接中断，正在重连…</p>
              <p v-else-if="realtimeState === 'unavailable'" role="status">
                实时连接暂不可用。<ElButton text @click="reconnect">重新连接</ElButton>
              </p>
              <DomainWorkspace
                v-if="selection === 'domain'"
                ref="domainWorkspace"
                :session="session"
              />
              <TextbookWorkspace v-else-if="selection === 'textbooks'" :session="session" />
              <ActivityGuides v-else-if="selection === 'interaction'" :session="session" />
              <TargetWorkspace v-else-if="selection === 'targets'" :session="session" />
              <SpaceWorkspace v-else :session="session" />
            </main>
          </div>
        </template>
      </AuthGate>
    </div>
  </ElConfigProvider>
</template>
