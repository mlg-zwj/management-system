<template>
  <div v-if="!item.hidden">
    <template v-if="hasOneShowingChild(item.children, item) && (!onlyOneChild.children || onlyOneChild.noShowingChildren) && !item.alwaysShow">
      <app-link v-if="onlyOneChild.meta" :to="resolvePath(onlyOneChild.path, onlyOneChild.query)">
        <el-menu-item :index="resolvePath(onlyOneChild.path)" :class="{ 'submenu-title-noDropdown': !isNest }">
          <svg-icon :icon-class="onlyOneChild.meta.icon || (item.meta && item.meta.icon)"/>
          <template #title>
            <span class="menu-title" :title="hasTitle(onlyOneChild.meta.title)">{{ onlyOneChild.meta.title }}</span>
            <el-badge v-if="isChatMenu && chatStore.totalUnread > 0"
                      :value="chatStore.totalUnread"
                      :max="99"
                      class="chat-menu-badge" />
            <span
              v-if="childMenuBadgeCount > 0"
              class="menu-count-badge"
            >
              {{ formatMenuCount(childMenuBadgeCount) }}
            </span>
          </template>
        </el-menu-item>
      </app-link>
    </template>

    <el-sub-menu v-else ref="subMenu" :index="resolvePath(item.path)" teleported>
      <template v-if="item.meta" #title>
        <svg-icon :icon-class="item.meta && item.meta.icon" />
        <span class="menu-title" :title="hasTitle(item.meta.title)">{{ item.meta.title }}</span>
        <span
          v-if="parentMenuBadgeCount > 0"
          class="menu-count-badge"
        >
          {{ formatMenuCount(parentMenuBadgeCount) }}
        </span>
      </template>

      <sidebar-item
        v-for="(child, index) in item.children"
        :key="child.path + index"
        :is-nest="true"
        :item="child"
        :base-path="resolvePath(child.path)"
        class="nest-menu"
      />
    </el-sub-menu>
  </div>
</template>

<script setup>
import { isExternal } from '@/utils/validate'
import AppLink from './Link'
import { getNormalPath } from '@/utils/ruoyi'
import useChatStore from '@/store/modules/chat'
import useMessageStore from '@/store/modules/message'

const chatStore = useChatStore()
const messageStore = useMessageStore()

const props = defineProps({
  // route object
  item: {
    type: Object,
    required: true
  },
  isNest: {
    type: Boolean,
    default: false
  },
  basePath: {
    type: String,
    default: ''
  }
})

const onlyOneChild = ref({});

function hasOneShowingChild(children = [], parent) {
  if (!children) {
    children = [];
  }
  const showingChildren = children.filter(item => {
    if (item.hidden) {
      return false
    }
    onlyOneChild.value = item
    return true
  })

  // When there is only one child router, the child router is displayed by default
  if (showingChildren.length === 1) {
    return true
  }

  // Show parent if there are no child router to display
  if (showingChildren.length === 0) {
    onlyOneChild.value = { ...parent, path: '', noShowingChildren: true }
    return true
  }

  return false
};

function resolvePath(routePath, routeQuery) {
  if (isExternal(routePath)) {
    return routePath
  }
  if (isExternal(props.basePath)) {
    return props.basePath
  }
  if (routeQuery) {
    let query = JSON.parse(routeQuery);
    return { path: getNormalPath(routePath.startsWith('/') ? routePath : props.basePath + '/' + routePath), query: query }
  }
  if (routePath.startsWith('/')) {
    return getNormalPath(routePath)
  }
  return getNormalPath(props.basePath + '/' + routePath)
}

function hasTitle(title){
  if (title.length > 5) {
    return title;
  } else {
    return "";
  }
}

const isChatMenu = computed(() => {
  const p = resolvePath(onlyOneChild.value.path)
  return typeof p === 'string' && p === '/outsource/chat'
})

const childMenuBadgeCount = computed(() => {
  const p = resolvePath(onlyOneChild.value.path)
  return getMessageMenuBadgeCount(onlyOneChild.value, p)
})

const parentMenuBadgeCount = computed(() => {
  const p = resolvePath(props.item.path)
  return getMessageMenuBadgeCount(props.item, p)
})

function getMessageMenuBadgeCount(route = {}, path = '') {
  if (isMessageManagementMenu(route, path)) return messageStore.managementTotal
  if (isMyTodoMenu(route, path)) return messageStore.todoPending
  if (isMyApplicationMenu(route, path)) return messageStore.applicationPending
  if (isMessageCenterMenu(route, path)) return messageStore.messageUnread
  return 0
}

function routeNameOf(route = {}) {
  return route.name || route.routeName || ''
}

function routeComponentOf(route = {}) {
  return typeof route.component === 'string' ? route.component : ''
}

function routeTitleOf(route = {}) {
  return route.meta?.title || route.menuName || route.menu_name || ''
}

function isMessageManagementMenu(route = {}, path = '') {
  const routeName = routeNameOf(route)
  const title = routeTitleOf(route)
  return title === '消息管理'
    || title === '审批中心'
    || routeName === 'Workflow'
    || route.path === 'workflow'
    || route.path === '/workflow'
    || (typeof path === 'string' && path === '/workflow')
}

function isMyTodoMenu(route = {}, path = '') {
  const routeName = routeNameOf(route)
  const component = routeComponentOf(route)
  const title = routeTitleOf(route)
  return title === '我的待办'
    || title === '待我审批'
    || routeName === 'MyTodo'
    || component === 'workflow/myTodo/index'
    || component === 'workflow/myTodo'
    || route.path === 'myTodo'
    || route.path === '/workflow/myTodo'
    || (typeof path === 'string' && path === '/workflow/myTodo')
}

function isMyApplicationMenu(route = {}, path = '') {
  const routeName = routeNameOf(route)
  const component = routeComponentOf(route)
  const title = routeTitleOf(route)
  return title === '我的申请'
    || title === '我发起的'
    || routeName === 'MyApplication'
    || component === 'workflow/myApplication/index'
    || component === 'workflow/myApplication'
    || route.path === 'myApplication'
    || route.path === '/workflow/myApplication'
    || (typeof path === 'string' && path === '/workflow/myApplication')
}

function isMessageCenterMenu(route = {}, path = '') {
  const routeName = routeNameOf(route)
  const title = routeTitleOf(route)
  return title === '消息中心'
    || routeName === 'ApprovalMessage'
    || route.component === 'message/index'
    || routeComponentOf(route) === 'message/index'
    || route.path === 'approvalMessage'
    || route.path === '/workflow/approvalMessage'
    || (typeof path === 'string' && path === '/workflow/approvalMessage')
}

function formatMenuCount(value) {
  const count = Number(value || 0)
  return count > 99 ? '99+' : String(count)
}
</script>

<style scoped>
.chat-menu-badge {
  margin-left: 6px;
}
.chat-menu-badge :deep(.el-badge__content) {
  border: 0;
  background: #409eff;
  color: #fff !important;
  font-size: 10px;
  font-weight: 600;
  height: 16px;
  line-height: 16px;
  padding: 0 5px;
  box-shadow: 0 2px 5px rgba(64, 158, 255, 0.24);
}

.menu-count-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  min-width: 22px;
  height: 16px;
  margin-left: 6px;
  padding: 0 5px;
  border-radius: 999px;
  background: #409eff;
  color: #fff !important;
  font-size: 10px;
  font-weight: 600;
  line-height: 16px;
  vertical-align: middle;
  box-shadow: 0 2px 5px rgba(64, 158, 255, 0.24);
}

.el-menu-item.is-active .menu-count-badge,
.el-sub-menu.is-active .menu-count-badge,
.el-sub-menu__title .menu-count-badge {
  color: #fff !important;
}
</style>
