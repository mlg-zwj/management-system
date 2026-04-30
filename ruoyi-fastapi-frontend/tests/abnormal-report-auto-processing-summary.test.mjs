import test from "node:test";
import assert from "node:assert/strict";

import {
  buildAutoFlowNodes,
  buildAutoProcessingSummary,
  buildWorkOrderRouteTarget,
  classifyAutoFailureReason,
} from "../src/views/abnormal/report/autoProcessingSummary.js";

test("classifyAutoFailureReason maps NC related failures", () => {
  const result = classifyAutoFailureReason("已自动进入工单重排处理中，但自动下达失败：缺失NC程序");

  assert.equal(result.code, "nc");
  assert.equal(result.label, "NC不足");
});

test("buildAutoProcessingSummary marks successful auto reschedule records", () => {
  const result = buildAutoProcessingSummary({
    handleType: "work_order_reschedule",
    handler: "系统自动处理",
    status: "processing",
    resolution: "已自动触发工单重排，原工单 WO202604300001 已进入重排；新工单 2 张，涉及零件 2 个，跳过零件 0 个，待人工确认关闭",
  });

  assert.equal(result.mode, "success");
  assert.equal(result.label, "自动下达成功");
});

test("buildAutoFlowNodes marks failure branch as current node", () => {
  const result = buildAutoFlowNodes({
    handleType: "work_order_reschedule",
    handler: "系统自动处理",
    status: "processing",
    resolution: "已自动进入工单重排处理中，但自动下达失败：物料库存不足",
  });

  assert.deepEqual(
    result.map((item) => ({ key: item.key, state: item.state })),
    [
      { key: "pending", state: "success" },
      { key: "processing", state: "success" },
      { key: "success", state: "wait" },
      { key: "failed", state: "process" },
    ],
  );
});

test("buildWorkOrderRouteTarget prefers generated work order number from resolution", () => {
  const result = buildWorkOrderRouteTarget({
    id: 12,
    workId: "WO202604300001",
    resolution:
      "已自动触发工单重排，原工单 WO202604300001 已进入重排；新工单 1 张，涉及零件 1 个，跳过零件 0 个，待人工确认关闭；新工单号：WO202604300002",
  });

  assert.equal(result.query.orderNo, "WO202604300002");
});
