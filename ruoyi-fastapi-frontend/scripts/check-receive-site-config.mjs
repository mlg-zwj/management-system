import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const routerSource = readFileSync(resolve("src/router/index.js"), "utf8");
const receiveSiteApi = readFileSync(resolve("src/api/purchase/receiveSite.js"), "utf8");
const receiveSitePriorityApi = readFileSync(resolve("src/api/purchase/receiveSitePriority.js"), "utf8");
const receiveSitePage = readFileSync(resolve("src/views/purchase/receiveSite/index.vue"), "utf8");
const receiveSitePriorityPage = readFileSync(resolve("src/views/purchase/receiveSitePriority/index.vue"), "utf8");

const checks = [
  {
    label: "收货点路由权限切换为专用权限",
    pass: /path:\s*'\/purchase\/receive-site'[\s\S]*?permissions:\s*\['purchase:receiveSite:list'\]/m.test(routerSource),
  },
  {
    label: "收货供应商路由权限切换为专用权限",
    pass: /path:\s*'\/purchase\/receive-site-priority'[\s\S]*?permissions:\s*\['purchase:receiveSitePriority:list'\]/m.test(routerSource),
  },
  {
    label: "收货点路由标题收敛为方案命名",
    pass: /name:\s*'PurchaseReceiveSite'[\s\S]*?title:\s*'收货点'/m.test(routerSource),
  },
  {
    label: "收货供应商路由标题收敛为方案命名",
    pass: /name:\s*'PurchaseReceiveSitePriority'[\s\S]*?title:\s*'收货供应商'/m.test(routerSource),
  },
  {
    label: "收货点 API 暴露更新接口",
    pass: /export function updateReceiveSite\(data\)/.test(receiveSiteApi) && /method:\s*'put'/.test(receiveSiteApi),
  },
  {
    label: "收货供应商 API 暴露更新接口",
    pass:
      /export function updateReceiveSitePriority\(data\)/.test(receiveSitePriorityApi) &&
      /method:\s*'put'/.test(receiveSitePriorityApi),
  },
  {
    label: "收货点页面支持筛选与编辑",
    pass:
      /handleEdit/.test(receiveSitePage) &&
      /updateReceiveSite/.test(receiveSitePage) &&
      /siteType/.test(receiveSitePage) &&
      /status/.test(receiveSitePage),
  },
  {
    label: "收货供应商页面支持筛选与编辑",
    pass:
      /handleEdit/.test(receiveSitePriorityPage) &&
      /updateReceiveSitePriority/.test(receiveSitePriorityPage) &&
      /receiveSiteId/.test(receiveSitePriorityPage) &&
      /supplierId/.test(receiveSitePriorityPage),
  },
];

const failed = checks.filter(item => !item.pass);
if (failed.length) {
  throw new Error(`Receive site config checks failed:\n${failed.map(item => `- ${item.label}`).join("\n")}`);
}

console.log("Receive site route, api, and page checks passed.");
