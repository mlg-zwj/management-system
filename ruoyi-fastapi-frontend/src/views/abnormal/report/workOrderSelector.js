function cleanText(value) {
  return String(value ?? "").trim();
}

export function buildWorkOrderOptions(rows = []) {
  const seen = new Set();
  const options = [];

  for (const row of rows) {
    const status = Number(row?.status ?? -1);
    const rescheduleStatus = Number(row?.rescheduleRequestStatus ?? row?.reschedule_request_status ?? 0);
    if ([3, 4].includes(status) || rescheduleStatus > 0) {
      continue;
    }
    const orderNo = cleanText(row?.orderNo ?? row?.order_no);
    if (!orderNo || seen.has(orderNo)) {
      continue;
    }
    seen.add(orderNo);
    const moldNo = cleanText(row?.moldNo ?? row?.mold_no);
    const workOrderId = row?.id ?? row?.workOrderId ?? row?.work_order_id;
    options.push({
      label: moldNo ? `${orderNo} / ${moldNo}` : orderNo,
      value: orderNo,
      workOrderId,
    });
  }

  return options;
}

export function buildPartOptionsByWorkOrder(rows = [], selectedWorkOrder = "") {
  const workOrderNo = cleanText(selectedWorkOrder);
  if (!workOrderNo) {
    return [];
  }

  const seen = new Set();
  const options = [];

  for (const row of rows) {
    const orderNo = cleanText(row?.orderNo ?? row?.order_no);
    if (orderNo !== workOrderNo) {
      continue;
    }

    const partNo = cleanText(row?.partNo ?? row?.part_no ?? row?.partId ?? row?.part_id);
    if (!partNo || seen.has(partNo)) {
      continue;
    }
    seen.add(partNo);

    const partName = cleanText(row?.partName ?? row?.part_name);
    options.push({
      label: partName ? `${partNo} / ${partName}` : partNo,
      value: partNo,
    });
  }

  return options;
}
