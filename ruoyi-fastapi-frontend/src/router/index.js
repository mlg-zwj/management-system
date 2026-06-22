import { createWebHistory, createRouter } from 'vue-router'
/* Layout */
import Layout from '@/layout'

/**
 * Note: 路由配置项
 *
 * hidden: true                     // 当设置 true 的时候该路由不会再侧边栏出现 如401，login等页面，或者如一些编辑页面/edit/1
 * alwaysShow: true                 // 当你一个路由下面的 children 声明的路由大于1个时，自动会变成嵌套的模式--如组件页面
 *                                  // 只有一个时，会将那个子路由当做根路由显示在侧边栏--如引导页面
 *                                  // 若你想不管路由下面的 children 声明的个数都显示你的根路由
 *                                  // 你可以设置 alwaysShow: true，这样它就会忽略之前定义的规则，一直显示根路由
 * redirect: noRedirect             // 当设置 noRedirect 的时候该路由在面包屑导航中不可被点击
 * name:'router-name'               // 设定路由的名字，一定要填写不然使用<keep-alive>时会出现各种问题
 * query: '{"id": 1, "name": "ry"}' // 访问路由的默认传递参数
 * roles: ['admin', 'common']       // 访问路由的角色权限
 * permissions: ['a:a:a', 'b:b:b']  // 访问路由的菜单权限
 * meta : {
    noCache: true                   // 如果设置为true，则不会被 <keep-alive> 缓存(默认 false)
    title: 'title'                  // 设置该路由在侧边栏和面包屑中展示的名字
    icon: 'svg-name'                // 设置该路由的图标，对应路径src/assets/icons/svg
    breadcrumb: false               // 如果设置为false，则不会在breadcrumb面包屑中显示
    activeMenu: '/system/user'      // 当路由设置了该属性，则会高亮相对应的侧边栏。
  }
 */

// 公共路由
export const constantRoutes = [
  {
    path: '/redirect',
    component: Layout,
    hidden: true,
    children: [
      {
        path: '/redirect/:path(.*)',
        component: () => import('@/views/redirect/index.vue')
      }
    ]
  },
  {
    path: '/login',
    component: () => import('@/views/login'),
    hidden: true
  },
  {
    path: '/register',
    component: () => import('@/views/register'),
    hidden: true
  },
  {
    path: '/scan/work-order/:workOrderId(\\d+)',
    component: () => import('@/views/scan/workOrder/index.vue'),
    name: 'ScanWorkOrder',
    hidden: true,
    meta: { title: '工单扫码详情', noCache: true }
  },
  {
    path: '/401',
    component: () => import('@/views/error/401'),
    hidden: true
  },
  {
    path: '',
    component: Layout,
    redirect: '/index',
    children: [
      {
        path: '/index',
        component: () => import('@/views/dashboard/index'),
        name: 'Index',
        meta: { title: '首页', icon: 'dashboard', affix: true }
      }
    ]
  },
  {
    path: '/user',
    component: Layout,
    hidden: true,
    redirect: 'noredirect',
    children: [
      {
        path: 'profile/:activeTab?',
        component: () => import('@/views/system/user/profile/index'),
        name: 'Profile',
        meta: { title: '个人中心', icon: 'user' }
      }
    ]
  },
  {
    path: '/design/upload',
    redirect: '/design/upload/index',
    component: Layout,
    hidden: true,
    permissions: ['design:upload:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/design/upload/index.vue'),
        name: 'DesignUpload',
        meta: { title: '设计上传', activeMenu: '/design/upload' }
      }
    ]
  },
  {
    path: '/abnormal/report',
    redirect: '/abnormal/report/index',
    component: Layout,
    hidden: true,
    permissions: ['production:exception:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/production/exception/index.vue'),
        name: 'AbnormalReportFallback',
        meta: { title: '异常上报', activeMenu: '/abnormal/report' }
      }
    ]
  },
  {
    path: '/ai/procurementConversation',
    redirect: to => ({ path: '/ai/procurement-conversation', query: to.query }),
    hidden: true
  },
  {
    path: '/ai/procurement-conversation',
    component: Layout,
    hidden: true,
    children: [
      {
        path: '',
        component: () => import('@/views/ai/procurementConversation/index.vue'),
        name: 'AiProcurementConversationFallback',
        meta: { title: '采购 AI 会话', activeMenu: '/ai/procurement-conversation' }
      }
    ]
  },
  {
    path: '/ai/procurement-conversation/:roleResident',
    component: Layout,
    hidden: true,
    children: [
      {
        path: '',
        component: () => import('@/views/ai/procurementConversation/index.vue'),
        name: 'AiProcurementConversationRole',
        meta: { title: '角色 AI 会话', activeMenu: '/ai/procurement-conversation' }
      }
    ]
  },
  {
    path: '/scheduling/smart',
    redirect: to => ({ path: '/scheduling/planning/smart', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/order',
    redirect: to => ({ path: '/scheduling/planning/order', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/gantt',
    redirect: to => ({ path: '/scheduling/planning/gantt', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/machine-schedule',
    redirect: to => ({ path: '/scheduling/planning/machine-schedule', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/route-adjustment',
    redirect: to => ({ path: '/scheduling/planning/route-adjustment', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/exception',
    redirect: to => ({ path: '/scheduling/planning/exception', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/business/urgent-order',
    redirect: to => ({ path: '/scheduling/planning/urgent-order', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/device-runtime-status',
    redirect: to => ({ path: '/scheduling/production/device-runtime-status', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/device-work-report',
    redirect: to => ({ path: '/scheduling/production/device-work-report', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/worker-coverage-config',
    redirect: to => ({ path: '/scheduling/resource/worker-coverage-config', query: to.query }),
    hidden: true
  },
  {
    path: '/project/trace',
    redirect: to => ({ path: '/scheduling/planning/project-trace', query: to.query }),
    hidden: true
  },
  {
    path: '/execution/monitor',
    redirect: to => ({ path: '/scheduling/cockpit/monitor', query: to.query }),
    hidden: true
  },
  {
    path: '/assets/equipment',
    redirect: to => ({ path: '/scheduling/resource/equipment', query: to.query }),
    hidden: true
  },
  {
    path: '/assets/tooling',
    redirect: to => ({ path: '/scheduling/resource/tooling', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/dashboard',
    redirect: to => ({ path: '/scheduling/cockpit/dashboard', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/center/:pathMatch(.*)*',
    redirect: to => ({ path: `/scheduling/planning/${to.params.pathMatch || ''}`.replace(/\/+$/, ''), query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/project/trace',
    redirect: to => ({ path: '/scheduling/planning/project-trace', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/execution/monitor',
    redirect: to => ({ path: '/scheduling/cockpit/monitor', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/assets/:pathMatch(.*)*',
    redirect: to => ({ path: `/scheduling/resource/${to.params.pathMatch || ''}`.replace(/\/+$/, ''), query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling/production/worker-coverage-config',
    redirect: to => ({ path: '/scheduling/resource/worker-coverage-config', query: to.query }),
    hidden: true
  },
  {
    path: '/scheduling-embed/gantt',
    component: () => import('@/views/scheduling/center/GanttChart.vue'),
    name: 'SchedulingGanttEmbed',
    hidden: true,
    meta: { title: '甘特图', noCache: true }
  },
  {
    path: '/scheduling-embed/machine-schedule',
    component: () => import('@/views/scheduling/center/MachineSchedule.vue'),
    name: 'SchedulingMachineScheduleEmbed',
    hidden: true,
    meta: { title: '机台排程', noCache: true }
  },
  {
    path: '/scheduling-embed/dashboard',
    component: () => import('@/views/scheduling/dashboard/Dashboard.vue'),
    name: 'SchedulingDashboardEmbed',
    hidden: true,
    meta: { title: '排产工作台', noCache: true }
  },
  {
    path: '/scheduling-embed/urgent-order',
    component: () => import('@/views/scheduling/center/UrgentOrder.vue'),
    name: 'SchedulingUrgentOrderEmbed',
    hidden: true,
    meta: { title: '紧急插单', noCache: true }
  },
  {
    path: '/scheduling-embed/route-adjustment',
    component: () => import('@/views/scheduling/center/RouteAdjustment.vue'),
    name: 'SchedulingRouteAdjustmentEmbed',
    hidden: true,
    meta: { title: '工艺路线调整', noCache: true }
  },
  {
    path: '/scheduling',
    component: Layout,
    hidden: true,
    children: [
      {
        path: 'cockpit/dashboard',
        component: () => import('@/views/scheduling/dashboard/Dashboard.vue'),
        name: 'SchedulingDashboardFallback',
        meta: { title: '工作台', activeMenu: '/scheduling/cockpit/dashboard' }
      },
      {
        path: 'cockpit/monitor',
        component: () => import('@/views/scheduling/execution/ProductionMonitor.vue'),
        name: 'SchedulingProductionMonitorFallback',
        meta: { title: '运营看板', activeMenu: '/scheduling/cockpit/monitor' }
      },
      {
        path: 'planning/smart',
        component: () => import('@/views/scheduling/center/SmartScheduling.vue'),
        name: 'SchedulingSmartFallback',
        meta: { title: '预排产', activeMenu: '/scheduling/planning/smart' }
      },
      {
        path: 'planning/order',
        component: () => import('@/views/scheduling/center/OrderScheduling.vue'),
        name: 'SchedulingOrderFallback',
        meta: { title: '订单排程', activeMenu: '/scheduling/planning/order' }
      },
      {
        path: 'planning/gantt',
        component: () => import('@/views/scheduling/center/GanttChart.vue'),
        name: 'SchedulingGanttFallback',
        meta: { title: '甘特计划', activeMenu: '/scheduling/planning/gantt' }
      },
      {
        path: 'planning/machine-schedule',
        component: () => import('@/views/scheduling/center/MachineSchedule.vue'),
        name: 'SchedulingMachineScheduleFallback',
        meta: { title: '机台排程', activeMenu: '/scheduling/planning/machine-schedule' }
      },
      {
        path: 'planning/project-trace',
        component: () => import('@/views/scheduling/project/ProjectTrace.vue'),
        name: 'SchedulingProjectTraceFallback',
        meta: { title: '项目进度', activeMenu: '/scheduling/planning/project-trace' }
      },
      {
        path: 'planning/route-adjustment',
        component: () => import('@/views/scheduling/center/RouteAdjustment.vue'),
        name: 'SchedulingRouteAdjustmentFallback',
        meta: { title: '工艺调整', activeMenu: '/scheduling/planning/route-adjustment' }
      },
      {
        path: 'planning/exception',
        component: () => import('@/views/scheduling/center/ExceptionMgmt.vue'),
        name: 'SchedulingExceptionFallback',
        meta: { title: '异常管理', activeMenu: '/scheduling/planning/exception' }
      },
      {
        path: 'planning/exception-center',
        component: () => import('@/views/production/exceptionCenter/index.vue'),
        name: 'ProductionExceptionCenter',
        meta: { title: '异常中心', activeMenu: '/scheduling/planning/exception-center' }
      },
      {
        path: 'planning/urgent-order',
        component: () => import('@/views/scheduling/center/UrgentOrder.vue'),
        name: 'SchedulingUrgentOrderFallback',
        meta: { title: '紧急插单', activeMenu: '/scheduling/planning/urgent-order' }
      },
      {
        path: 'production/device-runtime-status',
        component: () => import('@/views/scheduling/center/DeviceRuntimeStatus.vue'),
        name: 'SchedulingDeviceRuntimeStatusFallback',
        meta: { title: '设备状态', activeMenu: '/scheduling/production/device-runtime-status' }
      },
      {
        path: 'production/device-work-report',
        component: () => import('@/views/scheduling/center/DeviceWorkReport.vue'),
        name: 'SchedulingDeviceWorkReportFallback',
        meta: { title: '设备报工', activeMenu: '/scheduling/production/device-work-report' }
      },
      {
        path: 'resource/worker-coverage-config',
        component: () => import('@/views/scheduling/center/WorkerCoverageConfig.vue'),
        name: 'SchedulingWorkerCoverageConfigFallback',
        meta: { title: '排班配置', activeMenu: '/scheduling/resource/worker-coverage-config' }
      },
      {
        path: 'resource/equipment',
        component: () => import('@/views/scheduling/assets/EquipmentMgmt.vue'),
        name: 'SchedulingEquipmentFallback',
        meta: { title: '设备管理', activeMenu: '/scheduling/resource/equipment' }
      },
      {
        path: 'resource/tooling',
        component: () => import('@/views/scheduling/assets/ToolingCenter.vue'),
        name: 'SchedulingToolingFallback',
        meta: { title: '刀具中心', activeMenu: '/scheduling/resource/tooling' }
      }
    ]
  },
  {
    path: '/supplier/quote',
    redirect: to => ({ path: '/supplier/quote/index', query: to.query }),
    component: Layout,
    hidden: true,
    permissions: ['supplier:quote:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/supplier/quote/index.vue'),
        name: 'SupplierQuote',
        meta: { title: '供应商报价任务', activeMenu: '/supplier/quote' }
      }
    ]
  },
  {
    path: '/supplier/order',
    redirect: to => ({ path: '/supplier/order/index', query: to.query }),
    component: Layout,
    hidden: true,
    permissions: ['supplier:purchaseOrder:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/supplier/order/index.vue'),
        name: 'SupplierOrder',
        meta: { title: '供应商采购订单', activeMenu: '/supplier/order' }
      }
    ]
  },
  {
    path: '/supplier/delivery',
    redirect: to => ({ path: '/supplier/delivery/index', query: to.query }),
    component: Layout,
    hidden: true,
    permissions: ['supplier:delivery:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/supplier/delivery/index.vue'),
        name: 'SupplierDelivery',
        meta: { title: '供应商发货管理', activeMenu: '/supplier/delivery' }
      }
    ]
  },
  {
    path: '/supplier/deliveryException',
    redirect: to => ({ path: '/supplier/deliveryException/index', query: to.query }),
    component: Layout,
    hidden: true,
    permissions: ['supplier:delivery:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/supplier/deliveryException/index.vue'),
        name: 'SupplierDeliveryException',
        meta: { title: '供应商发货异常', activeMenu: '/supplier/deliveryException' }
      }
    ]
  },
  {
    path: '/supplier/query',
    redirect: to => ({ path: '/supplier/query/index', query: to.query }),
    component: Layout,
    hidden: true,
    permissions: ['supplier:purchaseOrder:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/supplier/query/index.vue'),
        name: 'SupplierMoldQuery',
        meta: { title: '供应商模号查询', activeMenu: '/supplier/query' }
      }
    ]
  },
  {
    path: '/supplier/inbound',
    redirect: to => ({ path: '/supplier/inbound/index', query: to.query }),
    component: Layout,
    hidden: true,
    permissions: ['supplier:inbound:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/supplier/inbound/index.vue'),
        name: 'SupplierInbound',
        meta: { title: '供应商入库记录', activeMenu: '/supplier/inbound' }
      }
    ]
  },
  {
    path: '/supplier/processConfirm',
    redirect: to => ({ path: '/supplier/processConfirm/index', query: to.query }),
    component: Layout,
    hidden: true,
    permissions: ['supplier:processConfirm:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/supplier/processConfirm/index.vue'),
        name: 'SupplierProcessConfirm',
        meta: { title: '供应商加工确认', activeMenu: '/supplier/processConfirm' }
      }
    ]
  }
]

export const notFoundRoute = {
  path: "/:pathMatch(.*)*",
  name: 'NotFound',
  component: () => import('@/views/error/404'),
  hidden: true
}

// 动态路由，基于用户权限动态去加载
export const dynamicRoutes = [
  {
    path: '/system/user-auth',
    component: Layout,
    hidden: true,
    permissions: ['system:user:edit'],
    children: [
      {
        path: 'role/:userId(\\d+)',
        component: () => import('@/views/system/user/authRole'),
        name: 'AuthRole',
        meta: { title: '分配角色', activeMenu: '/system/user' }
      }
    ]
  },
  {
    path: '/system/role-auth',
    component: Layout,
    hidden: true,
    permissions: ['system:role:edit'],
    children: [
      {
        path: 'user/:roleId(\\d+)',
        component: () => import('@/views/system/role/authUser'),
        name: 'AuthUser',
        meta: { title: '分配用户', activeMenu: '/system/role' }
      }
    ]
  },
  {
    path: '/system/dict-data',
    component: Layout,
    hidden: true,
    permissions: ['system:dict:list'],
    children: [
      {
        path: 'index/:dictId(\\d+)',
        component: () => import('@/views/system/dict/data'),
        name: 'Data',
        meta: { title: '字典数据', activeMenu: '/system/dict' }
      }
    ]
  },
  {
    path: '/monitor/job-log',
    component: Layout,
    hidden: true,
    permissions: ['monitor:job:list'],
    children: [
      {
        path: 'index/:jobId(\\d+)',
        component: () => import('@/views/monitor/job/log'),
        name: 'JobLog',
        meta: { title: '调度日志', activeMenu: '/monitor/job' }
      }
    ]
  },
  {
    path: '/tool/gen-edit',
    component: Layout,
    hidden: true,
    permissions: ['tool:gen:edit'],
    children: [
      {
        path: 'index/:tableId(\\d+)',
        component: () => import('@/views/tool/gen/editTable'),
        name: 'GenEdit',
        meta: { title: '修改生成配置', activeMenu: '/tool/gen' }
      }
    ]
  },
  {
    path: '/system/mold-detail',
    component: Layout,
    hidden: true,
    permissions: ['system:mold:query'],
    children: [
      {
        path: 'index/:moldId(\\d+)',
        component: () => import('@/views/system/mold/detail'),
        name: 'MoldDetail',
        meta: { title: '模具详情', activeMenu: '/system/mold' }
      }
    ]
  },
  {
    path: '/system/part-detail',
    component: Layout,
    hidden: true,
    permissions: ['system:part:query'],
    children: [
      {
        path: 'index/:partId(\\d+)',
        component: () => import('@/views/system/part/detail'),
        name: 'PartDetail',
        meta: { title: '零件详情', activeMenu: '/system/part' }
      }
    ]
  },
  {
    path: '/system/bom',
    component: Layout,
    hidden: false,
    permissions: ['system:bom:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/system/bom/index'),
        name: 'Bom',
        meta: { title: 'BOM管理', icon: 'tree' }
      }
    ]
  },
  {
    path: '/system/project-detail',
    component: Layout,
    hidden: true,
    permissions: ['system:project:query'],
    children: [
      {
        path: 'index/:projectId(\\d+)',
        component: () => import('@/views/system/project/detail'),
        name: 'ProjectDetail',
        meta: { title: '项目详情', activeMenu: '/data/project' }
      }
    ]
  },
  {
    path: '/system/contract-detail',
    component: Layout,
    hidden: true,
    permissions: ['system:contract:query'],
    children: [
      {
        path: 'index/:contractId(\\d+)',
        component: () => import('@/views/system/contract/detail'),
        name: 'ContractDetail',
        meta: { title: '合同详情', activeMenu: '/system/contract' }
      }
    ]
  },
  {
    path: '/production/workOrder-workspace',
    component: Layout,
    hidden: true,
    permissions: ['production:workOrder:query'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/production/workOrder/workspace'),
        name: 'WorkOrderWorkspace',
        meta: { title: '生成工单工作台', activeMenu: '/production/workOrder' }
      }
    ]
  },
  {
    path: '/production/workOrder-execution',
    component: Layout,
    hidden: true,
    permissions: ['production:workOrder:query'],
    children: [
      {
        path: 'index/:workOrderId(\\d+)',
        component: () => import('@/views/production/workOrder/execution'),
        name: 'WorkOrderExecution',
        meta: { title: '工单执行详情', activeMenu: '/production/workOrder' }
      }
    ]
  },
  {
    path: '/production/preplanOrder',
    component: Layout,
    hidden: false,
    redirect: '/production/preplanOrder/index',
    permissions: ['production:preplanOrder:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/production/preplanOrder/index.vue'),
        name: 'PreplanOrder',
        meta: { title: '预排产工单', icon: 'list', activeMenu: '/production/preplanOrder' }
      }
    ]
  },
  {
    path: '/production/procedureWorkReport',
    component: Layout,
    hidden: true,
    redirect: '/production/procedureWorkReport/index',
    permissions: ['production:procedureWorkReport:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/production/procedureWorkReport/index.vue'),
        name: 'ProcedureWorkReport',
        meta: { title: '工序报工', activeMenu: '/production/procedureWorkReport' }
      }
    ]
  },
  {
    path: '/production/partCheck',
    component: Layout,
    hidden: true,
    permissions: ['part:check:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/production/partCheck/index.vue'),
        name: 'ProductionPartCheck',
        meta: { title: '零件齐套检查', activeMenu: '/production/workOrder' }
      }
    ]
  },
  {
    path: '/production/drive',
    component: Layout,
    hidden: true,
    permissions: ['production:visualScreen:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/production/drive/index.vue'),
        name: 'ProductionDrive',
        meta: { title: '生产驾驶页', activeMenu: '/visualScreen/index' }
      }
    ]
  },
  {
    path: '/part-status/query',
    component: Layout,
    hidden: false,
    permissions: ['partStatus:query'],
    children: [
      {
        path: '',
        component: () => import('@/views/partStatus/query/index.vue'),
        name: 'PartStatusQuery',
        meta: { title: '零件状态查询', icon: 'search', activeMenu: '/part-status/query' }
      }
    ]
  },
  {
    path: '/entrust/project',
    component: Layout,
    hidden: true,
    permissions: ['system:mold:edit'],
    children: [
      {
        path: '',
        component: () => import('@/views/entrust/project/index.vue'),
        name: 'EntrustProjectMoldOutsourceFallback',
        meta: { title: '模具委外项目', activeMenu: '/entrust/project' }
      }
    ]
  },
  {
    path: '/entrust/order',
    redirect: to => ({
      path: '/outsource/order',
      query: to.query,
    }),
  },
  {
    path: '/entrust/inquiry',
    redirect: to => ({
      path: '/outsource/inquiry',
      query: to.query,
    }),
  },
  {
    path: '/purchase/split-workbench',
    redirect: '/purchase/split-workbench/index',
    component: Layout,
    hidden: true,
    permissions: ['purchase:workbench:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/purchase/splitWorkbench/index.vue'),
        name: 'PurchaseSplitWorkbench',
        meta: { title: '拆单分组', activeMenu: '/purchase/workbench' }
      }
    ]
  },
  {
    path: '/purchase/decision',
    redirect: '/purchase/decision/index',
    component: Layout,
    hidden: true,
    permissions: ['purchase:workbench:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/purchase/decision/index.vue'),
        name: 'PurchaseDecision',
        meta: { title: '采购决策', activeMenu: '/purchase/workbench' }
      }
    ]
  },
  {
    path: '/purchase/receive-site',
    redirect: '/purchase/receive-site/index',
    component: Layout,
    hidden: true,
    permissions: ['purchase:receiveSite:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/purchase/receiveSite/index.vue'),
        name: 'PurchaseReceiveSite',
        meta: { title: '收货点', activeMenu: '/purchase/workbench' }
      }
    ]
  },
  {
    path: '/purchase/receive-site-priority',
    redirect: '/purchase/receive-site-priority/index',
    component: Layout,
    hidden: true,
    permissions: ['purchase:receiveSitePriority:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/purchase/receiveSitePriority/index.vue'),
        name: 'PurchaseReceiveSitePriority',
        meta: { title: '收货供应商', activeMenu: '/purchase/workbench' }
      }
    ]
  },
  {
    path: '/purchase/arrival-confirm',
    redirect: '/purchase/arrival-confirm/index',
    component: Layout,
    hidden: true,
    permissions: ['purchase:supplierDelivery:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/purchase/arrivalConfirm/index.vue'),
        name: 'PurchaseArrivalConfirm',
        meta: { title: '到货确认', activeMenu: '/purchase/workbench' }
      }
    ]
  },
  {
    path: '/purchase/overview',
    redirect: '/purchase/overview/index',
    component: Layout,
    hidden: true,
    permissions: ['purchase:workbench:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/purchase/overview/index.vue'),
        name: 'PurchaseOverview',
        meta: { title: '采购视图', activeMenu: '/purchase/workbench' }
      }
    ]
  },
  {
    path: '/master/supplierSplitCategoryConfig',
    redirect: '/master/supplierSplitCategoryConfig/index',
    component: Layout,
    hidden: true,
    permissions: ['master:supplierSplitCategoryConfig:list'],
    children: [
      {
        path: 'index',
        component: () => import('@/views/master/supplierSplitCategoryConfig/index.vue'),
        name: 'MasterSupplierSplitCategoryConfig',
        meta: { title: '供应商分组配置', activeMenu: '/master/supplier' }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes: constantRoutes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) {
      return savedPosition
    }
    return { top: 0 }
  },
});

export default router;
