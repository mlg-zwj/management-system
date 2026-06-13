import auth from '@/plugins/auth'
import router, { constantRoutes, dynamicRoutes, notFoundRoute } from '@/router'
import { getRouters } from '@/api/menu'
import Layout from '@/layout/index'
import ParentView from '@/components/ParentView'
import InnerLink from '@/layout/components/InnerLink'

// 匹配views里面所有的.vue文件
const modules = import.meta.glob('./../../views/**/*.vue')

const usePermissionStore = defineStore(
  'permission',
  {
    state: () => ({
      routes: [],
      addRoutes: [],
      defaultRoutes: [],
      topbarRouters: [],
      sidebarRouters: []
    }),
    actions: {
      setRoutes(routes) {
        this.addRoutes = routes
        this.routes = constantRoutes.concat(routes)
      },
      setDefaultRoutes(routes) {
        this.defaultRoutes = constantRoutes.concat(routes)
      },
      setTopbarRoutes(routes) {
        this.topbarRouters = routes
      },
      setSidebarRouters(routes) {
        this.sidebarRouters = routes
      },
      generateRoutes(roles) {
        return new Promise(resolve => {
          // 向后端请求路由数据
          getRouters().then(res => {
            const routeData = keepOnlyProcurementAiConversation(res.data)
            const sdata = JSON.parse(JSON.stringify(routeData))
            const rdata = JSON.parse(JSON.stringify(routeData))
            const defaultData = JSON.parse(JSON.stringify(routeData))
            const sidebarRoutes = filterAsyncRouter(sdata)
            const rewriteRoutes = filterAsyncRouter(rdata, false, true)
            const defaultRoutes = filterAsyncRouter(defaultData)
            const asyncRoutes = filterDynamicRoutes(dynamicRoutes)
            asyncRoutes.forEach(route => { router.addRoute(route) })
            if (!router.hasRoute('NotFound')) {
              router.addRoute(notFoundRoute)
            }
            this.setRoutes(rewriteRoutes)
            this.setSidebarRouters(buildDashboardSidebarRoutes(constantRoutes, sidebarRoutes))
            this.setDefaultRoutes(sidebarRoutes)
            this.setTopbarRoutes(defaultRoutes)
            resolve(rewriteRoutes)
          })
        })
      }
    }
  })

const LEGACY_AI_MENU_TITLES = new Set(['模型管理', 'AI 对话', 'AI对话', '技能管理'])
const LEGACY_AI_COMPONENTS = new Set(['ai/model/index', 'ai/chat/index', 'ai/skill/index'])
const LEGACY_AI_PATHS = new Set(['model', 'chat', 'skill'])

function keepOnlyProcurementAiConversation(routes = []) {
  const prunedRoutes = routes
    .map(route => pruneLegacyAiRoute(route))
    .filter(Boolean)

  return dedupeAiConversationRoutes(prunedRoutes)
}

function pruneLegacyAiRoute(route) {
  if (!route) {
    return null
  }
  const title = route.meta?.title || route.name || ''
  const component = typeof route.component === 'string' ? route.component : ''
  const path = String(route.path || '')
  const isLegacyAiRoute =
    LEGACY_AI_MENU_TITLES.has(title) ||
    LEGACY_AI_COMPONENTS.has(component) ||
    LEGACY_AI_PATHS.has(path)

  if (isLegacyAiRoute) {
    return null
  }

  const nextRoute = { ...route }
  if (Array.isArray(route.children)) {
    nextRoute.children = keepOnlyProcurementAiConversation(route.children)
  }

  const isAiParent = path === 'ai' || path === '/ai' || title === 'AI 管理' || title === 'AI管理'
  if (isAiParent && (!nextRoute.children || nextRoute.children.length === 0)) {
    return null
  }
  return nextRoute
}

function dedupeAiConversationRoutes(routes = []) {
  const routeIndexByKey = new Map()
  const dedupedRoutes = []

  routes.forEach(route => {
    const dedupeKey = getAiConversationRouteKey(route)
    if (!dedupeKey) {
      dedupedRoutes.push(route)
      return
    }

    const existingIndex = routeIndexByKey.get(dedupeKey)
    if (existingIndex === undefined) {
      routeIndexByKey.set(dedupeKey, dedupedRoutes.length)
      dedupedRoutes.push(route)
      return
    }

    if (dedupedRoutes[existingIndex]?.hidden && !route.hidden) {
      dedupedRoutes[existingIndex] = route
    }
  })

  return dedupedRoutes
}

function getAiConversationRouteKey(route) {
  const title = route.meta?.title || route.name || ''
  const path = String(route.path || '')
  const component = typeof route.component === 'string' ? route.component : ''
  const isAiConversationRoute =
    component === 'ai/procurementConversation/index' ||
    path.includes('procurement-conversation') ||
    title.endsWith('AI对话')

  if (!isAiConversationRoute) {
    return ''
  }

  const roleResident = getAiConversationRoleResident(route, path)
  return `ai-procurement-conversation:${roleResident || title || path}`
}

function getAiConversationRoleResident(route, path) {
  const queryRoleResident = getQueryRoleResident(route.query)
  if (queryRoleResident) {
    return queryRoleResident
  }

  const pathRoleResident = path.match(/procurement-conversation\/([^/?#]+)/)?.[1]
  return pathRoleResident ? pathRoleResident.replace(/-/g, '_') : ''
}

function getQueryRoleResident(query) {
  if (!query) {
    return ''
  }
  if (typeof query === 'object') {
    return String(query.roleResident || '').trim()
  }

  const queryText = String(query)
  try {
    const parsedQuery = JSON.parse(queryText)
    if (parsedQuery?.roleResident) {
      return String(parsedQuery.roleResident).trim()
    }
  } catch {
    // 非 JSON query 保持兼容，继续用正则兜底。
  }

  return queryText.match(/roleResident["'=\s:]+([a-zA-Z0-9_-]+)/)?.[1]?.trim() || ''
}
// 遍历后台传来的路由字符串，转换为组件对象
function filterAsyncRouter(asyncRouterMap, lastRouter = false, type = false) {
  return asyncRouterMap.filter(route => {
    normalizeMessageRouteTitle(route)
    if (type && route.children) {
      route.children = filterChildren(route.children)
    }
    if (route.component) {
      // Layout ParentView 组件特殊处理
      if (route.component === 'Layout') {
        route.component = Layout
      } else if (route.component === 'ParentView') {
        route.component = ParentView
      } else if (route.component === 'InnerLink') {
        route.component = InnerLink
      } else {
        route.component = loadView(route.component)
      }
    }
    if (route.children != null && route.children && route.children.length) {
      route.children = filterAsyncRouter(route.children, route, type)
    } else {
      delete route['children']
      delete route['redirect']
    }
    return true
  })
}

function normalizeMessageRouteTitle(route) {
  if (!route?.meta) {
    return
  }
  const routeName = route.name || route.routeName
  const routePath = route.path || ''
  const component = typeof route.component === 'string' ? route.component : ''
  if (routeName === 'Workflow' || routePath === 'workflow' || routePath === '/workflow') {
    route.meta.title = '消息管理'
  }
  if (
    routeName === 'ApprovalMessage'
    || routePath === 'approvalMessage'
    || routePath === '/workflow/approvalMessage'
    || component === 'message/index'
  ) {
    route.meta.title = '消息中心'
  }
}

function buildDashboardSidebarRoutes(constantRouteList, sidebarRouteList) {
  const routes = constantRouteList.concat(sidebarRouteList)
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
    return restRoutes
  }

  return [
    {
      path: '/dashboard',
      component: Layout,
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
  if (route.path !== '/part-status/query' && route.path !== 'part-status/query') {
    return null
  }
  const firstChild = route.children?.[0] || route
  return {
    ...firstChild,
    path: '/part-status/query',
    meta: {
      ...(firstChild.meta || {}),
      title: '零件状态查询',
      icon: firstChild.meta?.icon || 'search',
    },
  }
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

function filterChildren(childrenMap, lastRouter = false) {
  var children = []
  childrenMap.forEach(el => {
    el.path = lastRouter ? lastRouter.path + '/' + el.path : el.path
    if (el.children && el.children.length && el.component === 'ParentView') {
      children = children.concat(filterChildren(el.children, el))
    } else {
      children.push(el)
    }
  })
  return children
}

// 动态路由遍历，验证是否具备权限
export function filterDynamicRoutes(routes) {
  const res = []
  routes.forEach(route => {
    if (route.permissions) {
      if (auth.hasPermiOr(route.permissions)) {
        res.push(route)
      }
    } else if (route.roles) {
      if (auth.hasRoleOr(route.roles)) {
        res.push(route)
      }
    }
  })
  return res
}

export const loadView = (view) => {
  let res;
  for (const path in modules) {
    const dir = path.split('views/')[1].split('.vue')[0];
    if (dir === view) {
      res = () => modules[path]();
    }
  }
  return res
}

export default usePermissionStore
