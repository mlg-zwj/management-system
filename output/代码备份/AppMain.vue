<template>
  <section
    :class="[
      'app-main',
      {
        'app-main--fixed-header': fixedHeader,
        'app-main--with-tags': hasTagsView,
        'app-main--drive': isProductionDrive,
        'app-main--visual-screen': isVisualScreen
      }
    ]"
  >
    <router-view v-slot="{ Component, route }">
      <transition name="fade-transform" mode="out-in">
        <keep-alive :include="tagsViewStore.cachedViews">
          <component v-if="!route.meta.link" :is="Component" :key="route.path"/>
        </keep-alive>
      </transition>
    </router-view>
    <iframe-toggle />
    <copyright />
  </section>
</template>

<script setup>
import copyright from "./Copyright/index"
import iframeToggle from "./IframeToggle/index"
import useTagsViewStore from '@/store/modules/tagsView'
import useSettingsStore from '@/store/modules/settings'

const route = useRoute()
const tagsViewStore = useTagsViewStore()
const settingsStore = useSettingsStore()

const isProductionDrive = computed(() => route.name === 'ProductionDrive' || route.path === '/production/drive/index')
const isVisualScreen = computed(() => route.name === 'ProductionVisualScreen' || route.path === '/visualScreen/index')
const fixedHeader = computed(() => settingsStore.fixedHeader)
const hasTagsView = computed(() => settingsStore.tagsView)

watch(
  () => route.fullPath,
  () => {
    syncRouteState()
  },
  { immediate: true, flush: 'sync' }
)

function syncRouteState() {
  syncPageModeClasses()
  if (route.name) {
    tagsViewStore.addView(route)
  }
  if (route.meta.link) {
    tagsViewStore.addIframeView(route)
  }
}

function syncPageModeClasses() {
  const html = document.documentElement
  const body = document.body
  const appMain = document.querySelector('.app-main')

  html.classList.toggle('visual-screen-page', isVisualScreen.value)
  body.classList.toggle('visual-screen-page', isVisualScreen.value)
  appMain?.classList.toggle('visual-screen-app-main', isVisualScreen.value)

  if (!isVisualScreen.value) {
    html.classList.remove('visual-screen-page', 'visual-screen-show-mode', 'visual-screen-drive-mode')
    body.classList.remove('visual-screen-page', 'visual-screen-show-mode', 'visual-screen-drive-mode')
    appMain?.classList.remove('visual-screen-app-main', 'visual-screen-show-mode', 'visual-screen-drive-mode')
  }
}
</script>

<style lang="scss" scoped>
.app-main {
  min-height: calc(100vh - 50px);
  height: calc(100vh - 50px);
  width: 100%;
  position: relative;
  min-height: 0;
  overflow-y: auto;
  scrollbar-gutter: stable;
  background: #fff;
  margin-top: 0;
}

.app-main:has(.copyright) {
  padding-bottom: 36px;
}

.app-main.app-main--fixed-header {
  margin-top: 50px;
}

.app-main.app-main--with-tags {
  min-height: calc(100vh - 84px);
  height: calc(100vh - 84px);
  margin-top: 84px;
}

.app-main.app-main--drive,
.app-main.app-main--visual-screen {
  overflow: hidden;
  padding-bottom: 0;
}

.app-main.app-main--drive {
  scrollbar-gutter: auto;
}

.app-main.app-main--drive:has(.copyright) {
  padding-bottom: 0;
}

@media screen and (max-width: 991px) {
  .app-main.app-main--fixed-header {
    padding-bottom: max(60px, calc(constant(safe-area-inset-bottom) + 40px));
    padding-bottom: max(60px, calc(env(safe-area-inset-bottom) + 40px));
    overscroll-behavior-y: none;
  }

  .app-main.app-main--fixed-header.app-main--with-tags {
    padding-bottom: max(60px, calc(constant(safe-area-inset-bottom) + 40px));
    padding-bottom: max(60px, calc(env(safe-area-inset-bottom) + 40px));
    overscroll-behavior-y: none;
  }
}

@supports (-webkit-touch-callout: none) {
  @media screen and (max-width: 991px) {
    .app-main.app-main--fixed-header {
      padding-bottom: max(17px, calc(constant(safe-area-inset-bottom) + 10px));
      padding-bottom: max(17px, calc(env(safe-area-inset-bottom) + 10px));
      height: calc(100svh - 50px);
      height: calc(100dvh - 50px);
    }

    .app-main.app-main--fixed-header.app-main--with-tags {
      padding-bottom: max(17px, calc(constant(safe-area-inset-bottom) + 10px));
      padding-bottom: max(17px, calc(env(safe-area-inset-bottom) + 10px));
      height: calc(100svh - 84px);
      height: calc(100dvh - 84px);
    }
  }
}
</style>

<style lang="scss">
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

::-webkit-scrollbar-track {
  background-color: #f1f1f1;
}

::-webkit-scrollbar-thumb {
  background-color: #c0c0c0;
  border-radius: 3px;
}
</style>
