import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

function readProjectFile(path) {
  const candidates = [
    resolve(path),
    resolve("ruoyi-fastapi-frontend", path),
  ];
  const file = candidates.find((item) => existsSync(item));
  assert.ok(file, `missing test fixture: ${path}`);
  return readFileSync(file, "utf8");
}

const dashboardSource = readProjectFile("src/views/dashboard/index.vue");

const qualityExceptionLoad = dashboardSource.match(
  /showQualityWorkbench\.value && canViewQualityException\.value[\s\S]*?\? listProductionException\((\{[\s\S]*?\})\)/
);
assert.ok(qualityExceptionLoad, "dashboard should load exception-center rows for quality workbench");
assert.match(qualityExceptionLoad[1], /activeOnly:\s*1/, "quality exception reminder should only load active exceptions");
assert.doesNotMatch(
  qualityExceptionLoad[1],
  /sourceType:\s*['"]quality['"]/,
  "quality exception reminder should not hide non-quality-source exception-center rows"
);

const qualityExceptionNavigation = dashboardSource.match(
  /item\?\.source === 'quality_exception'[\s\S]*?navigate\(\{ path: '\/scheduling\/planning\/exception-center', query: \{([\s\S]*?)\} \}/
);
assert.ok(qualityExceptionNavigation, "quality exception todo should navigate to the exception center");
assert.match(qualityExceptionNavigation[1], /exceptionId:/, "quality exception todo should deep-link to the selected exception");
assert.doesNotMatch(
  qualityExceptionNavigation[1],
  /sourceType:\s*['"]quality['"]/,
  "quality exception todo should not reapply the old quality source filter"
);

assert.match(dashboardSource, /label:\s*['"]\u5f02\u5e38\u5f85\u5904\u7406['"]/, "quality workbench should label active exceptions clearly");
assert.match(dashboardSource, /\u6682\u65e0\u5f85\u5904\u7406\u5f02\u5e38/, "quality workbench should use the active-exception empty text");

const canShowTodoItemBody = dashboardSource.match(/function canShowTodoItem\(item\) \{([\s\S]*?)\n\}/)?.[1] || "";
assert.match(canShowTodoItemBody, /canViewTodoItem\(item\)/, "todo center should keep permission checks before showing pending items");
assert.match(
  canShowTodoItemBody,
  /isWorkbenchReminderItemAcknowledged/,
  "opening a single reminder should mark only that item as viewed and reduce the visible reminder count"
);

const markReminderAckBody = dashboardSource.match(
  /function markLocalWorkbenchReminderAcknowledged\(signature, itemKeys = buildWorkbenchReminderItemKeys\(\)\) \{([\s\S]*?)\n\}/
)?.[1] || "";
assert.doesNotMatch(
  markReminderAckBody,
  /mergeLocalWorkbenchReminderItemKeys/,
  "postponing a group reminder should suppress the popup without marking every item as viewed"
);

assert.match(
  dashboardSource,
  /WORKBENCH_REMINDER_ITEM_ACK_KEY_PREFIX\s*=\s*['"]dashboard:workbenchReminderItemViewed:v2['"]/,
  "item-view acknowledgement storage should ignore legacy group-acknowledged item cache"
);

console.log("dashboard quality exception reminder static checks passed");
