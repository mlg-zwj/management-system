import fs from "fs";
import assert from "node:assert/strict";

const page = fs.readFileSync("ruoyi-fastapi-frontend/src/views/master/supplier/index.vue", "utf8");

const tableStart = page.indexOf("<el-table");
const tableEnd = page.indexOf("</el-table>", tableStart);
const tableMarkup = page.slice(tableStart, tableEnd);

assert.doesNotMatch(
  tableMarkup,
  /prop="priority"/,
  "supplier page table should hide global supplier priority"
);

const dialogStart = page.indexOf("<el-dialog");
const dialogEnd = page.indexOf("</el-dialog>", dialogStart);
const dialogMarkup = page.slice(dialogStart, dialogEnd);

assert.doesNotMatch(
  dialogMarkup,
  /prop="priority"/,
  "supplier page form should hide global supplier priority"
);
