<template>
  <div :class="{ 'has-logo': showLogo }" class="sidebar-container">
    <logo v-if="showLogo" :collapse="isCollapse" />
    <el-scrollbar wrap-class="scrollbar-wrapper">
      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapse"
        :background-color="getMenuBackground"
        :text-color="getMenuTextColor"
        :unique-opened="true"
        :active-text-color="theme"
        :collapse-transition="false"
        mode="vertical"
        :class="sideTheme"
      >
        <sidebar-item
          v-for="(route, index) in sidebarRouters"
          :key="route.path + index"
          :item="route"
          :base-path="route.path"
        />
      </el-menu>
    </el-scrollbar>
  </div>
</template>

<script setup>
import Logo from './Logo'
import SidebarItem from './SidebarItem'
import variables from '@/assets/styles/variables.module.scss'
import useAppStore from '@/store/modules/app'
import useSettingsStore from '@/store/modules/settings'
import usePermissionStore from '@/store/modules/permission'

const route = useRoute();
const appStore = useAppStore()
const settingsStore = useSettingsStore()
const permissionStore = usePermissionStore()

const sidebarRouters = computed(() => buildDashboardSidebarRoutes(permissionStore.sidebarRouters));
const showLogo = computed(() => settingsStore.sidebarLogo);
const sideTheme = computed(() => settingsStore.sideTheme);
const theme = computed(() => settingsStore.theme);
const isCollapse = computed(() => !appStore.sidebar.opened);

function buildDashboardSidebarRoutes(routes = []) {
  normalizeDashboardTitles(routes)
  if (routes.some(route => route.path === '/dashboard' && route.meta?.title === '仪表盘')) {
    return routes
  }

  const dashboardChildren = []
  const restRoutes = []

  routes.forEach(route => {
    const workspaceRoute = normalizeWorkspaceRoute(route)
    if (workspaceRoute) {
      dashboardChildren.push(workspaceRoute)
      return
    }

    const visualScreenRoute = normalizeVisualScreenRoute(route)
    if (visualScreenRoute) {
      dashboardChildren.push(visualScreenRoute)
      return
    }

    const partStatusRoute = normalizePartStatusRoute(route)
    if (partStatusRoute) {
      dashboardChildren.push(partStatusRoute)
      return
    }

    const schedulingMonitorRoute = normalizeSchedulingMonitorRoute(route)
    if (schedulingMonitorRoute) {
      dashboardChildren.push(schedulingMonitorRoute)
      const prunedRoute = pruneRoute(route, isSchedulingMonitorRoute)
      if (prunedRoute) {
        restRoutes.push(prunedRoute)
      }
      return
    }

    restRoutes.push(route)
  })

  if (!dashboardChildren.length) {
    return routes
  }

  return [
    {
      path: '/dashboard',
      redirect: 'noRedirect',
      alwaysShow: true,
      meta: { title: '仪表盘', icon: 'dashboard' },
      children: dashboardChildren,
    },
    ...restRoutes,
  ]
}

function normalizeWorkspaceRoute(route) {
  const firstChild = route.children?.[0]
  if (route.path !== '' || firstChild?.path !== '/index') {
    return null
  }
  return {
    ...firstChild,
    path: '/index',
    meta: {
      ...(firstChild.meta || {}),
      title: '工作台',
      icon: firstChild.meta?.icon || 'dashboard',
    },
  }
}

function normalizeVisualScreenRoute(route) {
  if (route.path !== '/visualScreen' && route.path !== 'visualScreen') {
    return null
  }
  const firstChild = route.children?.find(child => !child.hidden) || route.children?.[0]
  if (!firstChild) {
    return null
  }
  return {
    ...firstChild,
    path: '/visualScreen/index',
    meta: {
      ...(firstChild.meta || {}),
      title: '工单运营看板',
      icon: firstChild.meta?.icon || route.meta?.icon || 'monitor',
    },
  }
}

function normalizePartStatusRoute(route) {
  if (route.path !== '/part-status/query' && route.path !== 'part-status/query' && route.name !== 'PartStatusQuery') {
    return null
  }
  const firstChild = route.children?.[0] || route
  return {
    ...firstChild,
    path: '/part-status/query',
    meta: {
      ...(firstChild.meta || {}),
      title: '零件状态查询',
      icon: firstChild.meta?.icon || route.meta?.icon || 'search',
    },
  }
}

function normalizeDashboardTitles(routes = []) {
  routes.forEach(route => {
    if (route.path === '/part-status/query' || route.path === 'part-status/query' || route.name === 'PartStatusQuery') {
      route.meta = {
        ...(route.meta || {}),
        title: '零件状态查询',
        icon: route.meta?.icon || 'search',
      }
    }
    if (route.path === '/dashboard') {
      route.children = (route.children || []).map(child => normalizePartStatusRoute(child) || child)
    }
    if (route.children?.length) {
      normalizeDashboardTitles(route.children)
    }
  })
}

function normalizeSchedulingMonitorRoute(route) {
  const matched = findRoute(route, isSchedulingMonitorRoute)
  if (!matched) {
    return null
  }
  return {
    ...matched.route,
    path: matched.path,
    meta: {
      ...(matched.route.meta || {}),
      title: '排产运营看板',
      icon: matched.route.meta?.icon || 'monitor',
    },
  }
}

function findRoute(route, predicate, basePath = '') {
  const currentPath = resolveRoutePath(basePath, route.path)
  if (predicate(route)) {
    return { route, path: currentPath }
  }
  for (const child of route.children || []) {
    const matched = findRoute(child, predicate, currentPath)
    if (matched) {
      return matched
    }
  }
  return null
}

function isSchedulingMonitorRoute(route) {
  return route.name === 'SchedulingProductionMonitor' || route.meta?.title === '排产运营看板'
}

function pruneRoute(route, predicate) {
  if (predicate(route)) {
    return null
  }
  if (!route.children?.length) {
    return route
  }
  const children = route.children
    .map(child => pruneRoute(child, predicate))
    .filter(Boolean)

  if (!children.length) {
    return null
  }
  return {
    ...route,
    children,
  }
}

function resolveRoutePath(basePath, routePath = '') {
  if (!routePath) {
    return basePath || ''
  }
  if (routePath.startsWith('/')) {
    return routePath
  }
  const normalizedBase = basePath && basePath !== '/' ? basePath.replace(/\/+$/, '') : ''
  return `${normalizedBase}/${routePath}`.replace(/\/+/g, '/')
}

// 获取菜单背景色
const getMenuBackground = computed(() => {
  if (settingsStore.isDark) {
    return 'var(--sidebar-bg)';
  }
  return sideTheme.value === 'theme-dark' ? variables.menuBg : variables.menuLightBg;
});

// 获取菜单文字颜色
const getMenuTextColor = computed(() => {
  if (settingsStore.isDark) {
    return 'var(--sidebar-text)';
  }
  return sideTheme.value === 'theme-dark' ? variables.menuText : variables.menuLightText;
});

const activeMenu = computed(() => {
  const { meta, path } = route;
  if (meta.activeMenu) {
    return meta.activeMenu;
  }
  return path;
});
</script>

<style lang="scss" scoped>
.sidebar-container {
  background-color: v-bind(getMenuBackground);
  
  .scrollbar-wrapper {
    background-color: v-bind(getMenuBackground);
  }

  .el-menu {
    border: none;
    height: 100%;
    width: 100% !important;
    
    .el-menu-item, .el-sub-menu__title {
      &:hover {
        background-color: var(--menu-hover, rgba(0, 0, 0, 0.06)) !important;
      }
    }

    .el-menu-item {
      color: v-bind(getMenuTextColor);
      
      &.is-active {
        color: var(--menu-active-text, #409eff);
        background-color: var(--menu-hover, rgba(0, 0, 0, 0.06)) !important;
      }
    }

    .el-sub-menu__title {
      color: v-bind(getMenuTextColor);
    }
  }
}
</style>
