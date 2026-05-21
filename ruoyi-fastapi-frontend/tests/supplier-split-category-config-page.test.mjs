import fs from "fs";
import assert from "node:assert/strict";

const page = fs.readFileSync("ruoyi-fastapi-frontend/src/views/master/supplierSplitCategoryConfig/index.vue", "utf8");

assert.match(page, /materialCategory/);
assert.match(page, /categoryName/);
assert.match(page, /enabled/);
assert.match(page, /priorityNo/);

const tableStart = page.indexOf("<el-table");
const tableEnd = page.indexOf("</el-table>", tableStart);
const tableMarkup = page.slice(tableStart, tableEnd);
const columnOrder = [...tableMarkup.matchAll(/<el-table-column[\s\S]*?label="([^"]+)"/g)].map(match => match[1]);

assert.deepEqual(
  columnOrder,
  ["物料品类", "分组名", "优先级", "供应商", "启用", "备注", "操作"],
  "supplier split category config table columns should follow the requested business order"
);

assert.match(
  tableMarkup,
  /materialCategoryLabel\(row\.materialCategory\)/,
  "material category column should render Chinese labels instead of raw category codes"
);

const dialogStart = page.indexOf("<el-dialog");
const dialogEnd = page.indexOf("</el-dialog>", dialogStart);
const dialogMarkup = page.slice(dialogStart, dialogEnd);
const formItemOrder = [...dialogMarkup.matchAll(/<el-form-item[\s\S]*?label="([^"]+)"/g)].map(match => match[1]);

assert.deepEqual(
  formItemOrder,
  ["物料品类", "分组名", "优先级", "供应商", "供应商ID", "启用状态", "备注"],
  "supplier split category config form should maintain suppliers inside a selected category group"
);
