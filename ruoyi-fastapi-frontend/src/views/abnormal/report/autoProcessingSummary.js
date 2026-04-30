function cleanText(value) {
  return String(value ?? "").trim();
}

function includesAny(text, patterns) {
  return patterns.some((pattern) => text.includes(pattern));
}

function parseGeneratedOrderNos(resolution = "") {
  const text = cleanText(resolution);
  if (!text) {
    return [];
  }
  const matched = text.match(/新工单号[:：]\s*([A-Za-z0-9,\-\s]+)/);
  if (!matched || !matched[1]) {
    return [];
  }
  return matched[1]
    .split(",")
    .map((item) => cleanText(item))
    .filter(Boolean);
}

export function classifyAutoFailureReason(resolution = "") {
  const text = cleanText(resolution);
  if (!text) {
    return { code: "other", label: "待人工判断", nextStep: "请进入工单管理确认后续处理" };
  }
  if (includesAny(text, ["NC", "程序", "缺失NC", "missing_program"])) {
    return { code: "nc", label: "NC不足", nextStep: "请进入NC或程序模块补齐后，再到工单管理继续处理" };
  }
  if (includesAny(text, ["物料", "库存", "缺料", "齐套"])) {
    return { code: "material", label: "物料不足", nextStep: "请进入采购或仓储模块补齐物料后，再到工单管理继续处理" };
  }
  if (includesAny(text, ["未找到工单", "工单不存在"])) {
    return { code: "work_order", label: "工单异常", nextStep: "请进入工单管理核对原工单后继续处理" };
  }
  return { code: "other", label: "其他原因", nextStep: "请进入工单管理确认后续处理" };
}

export function buildAutoProcessingSummary(row = {}) {
  const handleType = cleanText(row.handleType ?? row.handle_type);
  if (handleType !== "work_order_reschedule") {
    return null;
  }

  const handler = cleanText(row.handler);
  const resolution = cleanText(row.resolution);
  const status = cleanText(row.status) || "open";
  const isAutoHandled = handler === "系统自动处理" || includesAny(resolution, ["自动触发工单重排", "自动下达失败", "自动进入工单重排处理中"]);

  if (!isAutoHandled) {
    return {
      mode: "manual",
      tone: "info",
      label: "手工处理",
      summary: resolution || "当前未识别到自动处理记录",
      nextStep: "请在异常页或工单管理页继续人工处理",
    };
  }

  if (includesAny(resolution, ["自动下达失败"])) {
    const failure = classifyAutoFailureReason(resolution);
    return {
      mode: "failed",
      tone: "danger",
      label: `自动失败 / ${failure.label}`,
      summary: resolution,
      nextStep: failure.nextStep,
      failureCode: failure.code,
      failureLabel: failure.label,
    };
  }

  if (includesAny(resolution, ["已自动触发工单重排"])) {
    return {
      mode: "success",
      tone: "success",
      label: "自动下达成功",
      summary: resolution,
      nextStep: "请进入工单管理查看重排后的新工单",
    };
  }

  if (status === "processing") {
    return {
      mode: "processing",
      tone: "warning",
      label: "自动处理中",
      summary: resolution || "系统已认领该异常，正在自动处理",
      nextStep: "请稍后刷新，或进入工单管理查看处理结果",
    };
  }

  return {
    mode: "manual",
    tone: "info",
    label: "手工处理",
    summary: resolution || "当前未识别到自动处理记录",
    nextStep: "请在异常页或工单管理页继续人工处理",
  };
}

export function buildAutoFlowNodes(row = {}) {
  const summary = buildAutoProcessingSummary(row);
  if (!summary) {
    return [];
  }

  const pendingNode = { key: "pending", label: "待工单系统接手", state: "success" };
  const processingNode = {
    key: "processing",
    label: "工单系统处理中",
    state: ["processing", "success", "failed"].includes(summary.mode) ? "success" : "wait",
  };
  const successNode = {
    key: "success",
    label: "已生成重排工单",
    state: summary.mode === "success" ? "process" : "wait",
  };
  const failedNode = {
    key: "failed",
    label: "自动处理失败",
    state: summary.mode === "failed" ? "process" : "wait",
  };

  if (summary.mode === "processing") {
    processingNode.state = "process";
  }

  if (summary.mode === "manual") {
    pendingNode.state = "process";
    processingNode.state = "wait";
  }

  return [pendingNode, processingNode, successNode, failedNode];
}

export function buildWorkOrderRouteTarget(row = {}) {
  const resolution = cleanText(row.resolution);
  const generatedOrderNos = parseGeneratedOrderNos(resolution);
  const targetOrderNo = generatedOrderNos[0] || cleanText(row.workId ?? row.work_id);
  if (!targetOrderNo) {
    return null;
  }
  const sourceId = cleanText(row.id);
  return {
    path: "/production/workOrder",
    query: {
      orderNo: targetOrderNo,
      sourceType: "exception",
      sourceId,
      t: String(Date.now()),
    },
  };
}
