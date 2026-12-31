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
import { nextTick, ref, watch } from 'vue';
import { useMediaQuery } from '@vueuse/core';
import {
  PanelLeft,
  PanelLeftClose,
  Layers,
  Target,
  GraduationCap,
  UserRound,
  ChevronDown,
  Cpu,
} from '@lucide/vue';
import PendingWork from './features/PendingWork.vue';
import ModelWorkspace from './features/models/ModelWorkspace.vue';

import AuthGate from '../shared/auth/AuthGate.vue';
import AdminSignIn from './AdminSignIn.vue';
import DomainWorkspace from './features/domain/DomainWorkspace.vue';
import { clearCreateDraft } from './features/domain/draft';
import TextbookWorkspace from './features/materials/TextbookWorkspace.vue';
import TargetWorkspace from './features/learning/TargetWorkspace.vue';
import SpaceWorkspace from './features/learning/SpaceWorkspace.vue';

const small = useMediaQuery('(max-width: 1199px)');
const collapsed = ref(false);
const menuOpen = ref(false);
const menuTrigger = ref<InstanceType<typeof ElButton>>();
const side = ref<HTMLElement>();
watch(small, () => {
  menuOpen.value = false;
});
watch(menuOpen, async (value) => {
  await nextTick();
  if (!small.value) return;
  if (value)
    side.value
      ?.querySelector<HTMLButtonElement>('button[aria-current="page"],button:not(:disabled)')
      ?.focus();
  else menuTrigger.value?.$el.focus();
});
const pages = [
  { id: 'domain', icon: Layers, label: '领域管理' },
  { id: 'targets', icon: Target, label: '学习目标' },
  { id: 'spaces', icon: GraduationCap, label: '学习空间' },
  { id: 'models', icon: Cpu, label: 'AI 模型管理' },
] as const;
type Page = (typeof pages)[number]['id'] | 'textbooks';
function route(): Page {
  const id = location.hash.slice(1).split('?')[0];
  if (id === 'claims' || id === 'evaluation') return 'domain';
  if (
    id === 'spaces' ||
    id === 'models' ||
    (id === 'textbooks' && new URLSearchParams(location.search).has('textbook'))
  )
    return id;
  return pages.find((p) => p.id === id)?.id ?? 'domain';
}
const selection = ref<Page>(route());
const targets = ref<InstanceType<typeof TargetWorkspace>>();
const models = ref<InstanceType<typeof ModelWorkspace>>();
const domainWorkspace = ref<InstanceType<typeof DomainWorkspace>>();
window.addEventListener('hashchange', async () => {
  if (
    selection.value === 'targets' &&
    route() !== 'targets' &&
    (await targets.value?.preventLeave())
  ) {
    window.history.replaceState(null, '', '#targets');
    return;
  }
  if (
    selection.value === 'models' &&
    route() !== 'models' &&
    (await models.value?.preventLeave())
  ) {
    window.history.replaceState(null, '', '#models');
    return;
  }
  selection.value = route();
});
async function navigate(page: Page) {
  if (selection.value === 'targets' && page !== 'targets' && (await targets.value?.preventLeave()))
    return;
  if (selection.value === 'models' && page !== 'models' && (await models.value?.preventLeave()))
    return;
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
            <header class="admin-topbar" :inert="small && menuOpen">
              <ElButton
                ref="menuTrigger"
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
                <span>{{ pages.find((p) => p.id === selection)?.label ?? '领域管理' }}</span>
              </div>
              <PendingWork :key="session.session_id" :session="session" />
              <ElDropdown trigger="click" :disabled="busy" @command="signOut">
                <ElButton
                  text
                  aria-label="管理员账号与退出登录"
                  :title="session.account.display_name"
                  ><UserRound :size="16" /><span class="account-label">管理员</span
                  ><ChevronDown :size="14"
                /></ElButton>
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
              ref="side"
              class="admin-sidebar"
              :inert="small ? !menuOpen : collapsed"
              @click="menuOpen = false"
            >
              <strong class="deer-brand"
                ><img src="./brand.svg" width="32" height="32" alt="" />DeerMind</strong
              >
              <div id="course-nav"></div>
              <nav aria-label="管理功能">
                <div class="admin-nav-group">
                  <ElButton
                    v-for="page in pages"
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
              </nav>
            </aside>

            <main class="admin-main" :inert="small && menuOpen">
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
              <TargetWorkspace
                v-else-if="selection === 'targets'"
                ref="targets"
                :session="session"
              />
              <ModelWorkspace v-else-if="selection === 'models'" ref="models" :session="session" />
              <SpaceWorkspace v-else :session="session" />
            </main>
          </div>
        </template>
      </AuthGate>
    </div>
  </ElConfigProvider>
</template>
