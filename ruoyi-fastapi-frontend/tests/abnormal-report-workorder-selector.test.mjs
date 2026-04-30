import test from "node:test";
import assert from "node:assert/strict";

import {
  buildWorkOrderOptions,
  buildPartOptionsByWorkOrder,
} from "../src/views/abnormal/report/workOrderSelector.js";

test("buildWorkOrderOptions deduplicates work orders by order number", () => {
  const rows = [
    { orderNo: "WO202604290006", moldNo: "M250238-P5", partNo: "DIE-01", partName: "下模板" },
    { orderNo: "WO202604290006", moldNo: "M250238-P5", partNo: "UB-07", partName: "上锁块" },
    { orderNo: "WO202604290005", moldNo: "M250238-P4", partNo: "DIE-02", partName: "上模板" },
  ];

  assert.deepEqual(buildWorkOrderOptions(rows), [
    { label: "WO202604290006 / M250238-P5", value: "WO202604290006" },
    { label: "WO202604290005 / M250238-P4", value: "WO202604290005" },
  ]);
});

test("buildPartOptionsByWorkOrder returns the selected work order parts using partNo as the value", () => {
  const rows = [
    { orderNo: "WO202604290006", partNo: "DIE-01", partName: "下模板" },
    { orderNo: "WO202604290006", partNo: "UB-07", partName: "上锁块" },
    { orderNo: "WO202604290005", partNo: "DIE-02", partName: "上模板" },
  ];

  assert.deepEqual(buildPartOptionsByWorkOrder(rows, "WO202604290006"), [
    { label: "DIE-01 / 下模板", value: "DIE-01" },
    { label: "UB-07 / 上锁块", value: "UB-07" },
  ]);
});

test("buildPartOptionsByWorkOrder ignores duplicate parts and falls back to partNo when partName is missing", () => {
  const rows = [
    { orderNo: "WO202604290006", partNo: "DIE-01", partName: "" },
    { orderNo: "WO202604290006", partNo: "DIE-01", partName: "下模板" },
    { orderNo: "WO202604290006", partNo: "UB-07", partName: "上锁块" },
  ];

  assert.deepEqual(buildPartOptionsByWorkOrder(rows, "WO202604290006"), [
    { label: "DIE-01", value: "DIE-01" },
    { label: "UB-07 / 上锁块", value: "UB-07" },
  ]);
});
