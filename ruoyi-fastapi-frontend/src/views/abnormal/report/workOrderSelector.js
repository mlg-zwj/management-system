function cleanText(value) {
  return String(value ?? "").trim();
}

export function buildWorkOrderOptions(rows = []) {
  const seen = new Set();
  const options = [];

  for (const row of rows) {
    const orderNo = cleanText(row?.orderNo ?? row?.order_no);
    if (!orderNo || seen.has(orderNo)) {
      continue;
    }
    seen.add(orderNo);
    const moldNo = cleanText(row?.moldNo ?? row?.mold_no);
    options.push({
      label: moldNo ? `${orderNo} / ${moldNo}` : orderNo,
      value: orderNo,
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
