import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/warehouse/inboundAllocation/index.vue"),
  "utf8",
);
const apiSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/api/warehouse/inboundAllocation.js"),
  "utf8",
);
const controllerSource = readFileSync(
  resolve("ruoyi-fastapi-backend/module_admin/controller/inbound_allocation_controller.py"),
  "utf8",
);
const serviceSource = readFileSync(
  resolve("ruoyi-fastapi-backend/module_admin/service/inbound_allocation_service.py"),
  "utf8",
);
const daoSource = readFileSync(
  resolve("ruoyi-fastapi-backend/module_admin/dao/inbound_allocation_dao.py"),
  "utf8",
);

assert.match(
  apiSource,
  /export function getMaterialRequirements\s*\(\s*materialId\s*,\s*query\s*=\s*\{\s*\}\s*\)/,
  "requirements api should accept query context from the selected inbound detail",
);
assert.match(
  apiSource,
  /params:\s*query/,
  "requirements api should send query params such as inboundDetailId",
);
assert.match(
  apiSource,
  /const normalizedMaterialId\s*=\s*materialId\s*\?\?\s*query\.materialId\s*\?\?\s*query\.material_id\s*\?\?\s*0/,
  "requirements api should never build /requirements/null when materialId is missing",
);
assert.match(
  apiSource,
  /export function releaseInboundAllocationToFreeStock\s*\(/,
  "api should expose a release-to-free-stock endpoint",
);

assert.match(
  pageSource,
  /getMaterialRequirements\(detail\.materialId\s*\?\?\s*detail\.material_id,\s*\{[\s\S]*inboundDetailId:\s*detail\.id[\s\S]*materialId:\s*detail\.materialId\s*\?\?\s*detail\.material_id[\s\S]*\}\)/,
  "allocation dialog should load candidates using the selected inbound detail context",
);
assert.match(pageSource, /freeStockOpen/, "page should maintain a free-stock dialog state");
assert.match(pageSource, /openFreeStockDialog/, "page should expose a release-to-free-stock action");
assert.match(pageSource, /releaseInboundAllocationToFreeStock/, "page should call the free-stock release api");
assert.match(pageSource, /freeStockReasonType/, "page should collect a release reason type");
assert.match(pageSource, /freeStockQuantity/, "page should collect a release quantity");
assert.match(
  pageSource,
  /function canShowAllocationDetail\(detail = \{\}\)[\s\S]*ownershipModeSnapshot[\s\S]*allocate_after_inbound/,
  "allocation detail pool should include all allocate-after-inbound details",
);
assert.doesNotMatch(
  pageSource,
  /\.filter\(\(item\) => \{[\s\S]*if \(!canAllocateDetail\(item\)\)/,
  "allocation detail pool should not hide already allocated rows",
);
assert.match(
  pageSource,
  /rawUnassignedQuantity === undefined \|\| rawUnassignedQuantity === null[\s\S]*inboundQuantity - assignedQuantity/,
  "allocation detail pool should derive unassigned quantity for legacy rows",
);
assert.match(
  pageSource,
  /excludeProcessorPartInventory:\s*true/,
  "allocation detail pool should ask backend to exclude processor finished and semi-finished inbound details",
);
assert.match(
  pageSource,
  /requireActiveMaterial:\s*true/,
  "allocation detail pool should ask backend to exclude details linked to deleted materials",
);
assert.match(
  pageSource,
  /if \(!item\.materialId\)[\s\S]*return false/,
  "allocation detail pool should hide rows without an active material id",
);
assert.match(
  pageSource,
  /processorInboundTarget === "finished"[\s\S]*processorInboundTarget === "semi_finished"[\s\S]*return false/,
  "allocation detail pool should hide processor finished and semi-finished rows on the client as a fallback",
);
assert.match(
  pageSource,
  /processorDeliveryId[\s\S]*processorDeliveryDetailId[\s\S]*outsourceOrderId[\s\S]*return false/,
  "allocation detail pool should hide processor delivery rows on the client as a fallback",
);

assert.match(
  controllerSource,
  /@inbound_allocation_controller\.post\(\s*['"]\/free-stock['"]/s,
  "backend should expose a free-stock release endpoint",
);
assert.match(
  serviceSource,
  /release_to_free_stock_services/,
  "service should implement release-to-free-stock behavior",
);
assert.match(
  serviceSource,
  /get_mold_requirements_services\(cls,\s*db:\s*AsyncSession,\s*material_id:\s*int,\s*inbound_detail_id:\s*int\s*\|\s*None\s*=\s*None/s,
  "requirements service should accept inbound detail context",
);
assert.match(
  serviceSource,
  /mold_no.*board_part_code|board_part_code.*mold_no/s,
  "service should enforce mold number and part code constraints",
);
assert.match(
  daoSource,
  /get_target_requirements\(cls,\s*db:\s*AsyncSession,\s*material_id:\s*int,\s*\*,\s*mold_no:/s,
  "target requirement query should accept mold and part-code filters",
);
