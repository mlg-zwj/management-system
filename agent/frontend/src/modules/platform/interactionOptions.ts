import type { InteractionOption } from "@/components/AiRichMessage";
import type {
  EntrustScopeItem,
  ManagementEntrustOrderRow,
  ManagementEntrustProjectRow,
  ManagementEquipmentRow,
  ManagementMoldRow,
  ManagementPartRow,
  ManagementWorkOrderRow,
  ProcurementPurchaseOrder,
} from "@/lib/api";

type ProcurementOrderGroupSnapshot = {
  projectLabel?: string;
  moldNo?: string;
  supplierName?: string;
  details: Array<{ partNo?: string }>;
};

type ProcurementOrderDisplayLabel = (row: ProcurementPurchaseOrder) => string;
type ProcurementOrderGroupsFromOrder = (row: ProcurementPurchaseOrder) => ProcurementOrderGroupSnapshot[];

function getString(value: unknown): string | null {
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  return null;
}

export function uniqueInteractionOptions(options: InteractionOption[]) {
  const seen = new Set<string>();
  return options.filter((option) => {
    const value = getString(option.value);
    if (!value) {
      return false;
    }
    const key = value.trim().toUpperCase();
    if (seen.has(key)) {
      return false;
    }
    seen.add(key);
    return true;
  });
}

export function workOrderInteractionOptions(rows: ManagementWorkOrderRow[]) {
  return uniqueInteractionOptions(
    rows
      .filter((row) => row.orderNo)
      .map((row) => ({
        label: row.orderNo,
        value: row.orderNo,
      })),
  );
}

export function schedulingOrderInteractionOptions(orders: string[]) {
  return uniqueInteractionOptions(
    orders
      .filter(Boolean)
      .map((orderNo) => ({
        label: orderNo,
        value: orderNo,
      })),
  );
}

export function moldInteractionOptions(rows: ManagementMoldRow[]) {
  return uniqueInteractionOptions(
    rows
      .filter((row) => row.moldNo)
      .map((row) => ({
        label: row.moldNo,
        value: row.moldNo,
      })),
  );
}

export function entrustProjectInteractionOptions(rows: ManagementEntrustProjectRow[]) {
  return uniqueInteractionOptions(
    rows
      .filter((row) => row.projectNo)
      .map((row) => ({
        label: [row.projectNo, row.projectName].filter(Boolean).join(" / "),
        value: row.projectNo,
      })),
  );
}

export function entrustOrderInteractionOptions(rows: ManagementEntrustOrderRow[]) {
  return uniqueInteractionOptions(
    rows
      .filter((row) => row.orderNo)
      .map((row) => ({
        label: [row.orderNo, row.supplierName, row.projectNo].filter(Boolean).join(" / "),
        value: row.orderNo,
      })),
  );
}

export function procurementOrderInteractionOptions(
  rows: ProcurementPurchaseOrder[],
  displayLabel: ProcurementOrderDisplayLabel,
) {
  return uniqueInteractionOptions(
    rows
      .filter((row) => row.orderNo || row.requestNo || row.externalOrderId)
      .map((row) => {
        const value = row.orderNo || row.externalOrderId || row.requestNo || row.id;
        return {
          label: [displayLabel(row), row.status].filter(Boolean).join(" / "),
          value,
        };
      }),
  );
}

export function procurementOrderLinkedValues(
  rows: ProcurementPurchaseOrder[],
  groupsFromOrder: ProcurementOrderGroupsFromOrder,
) {
  const linked: Record<string, Record<string, unknown>> = {};
  rows.forEach((row) => {
    const value = row.orderNo || row.externalOrderId || row.requestNo || row.id;
    if (!value) {
      return;
    }
    const groups = groupsFromOrder(row);
    const firstGroup = groups[0];
    const firstDetail = firstGroup?.details[0];
    linked[value] = {
      purchaseOrderNo: value,
      relatedDocNo: value,
      relatedDocType: "purchase_order",
      ...(row.requestNo ? { requestNo: row.requestNo } : {}),
      ...(firstGroup?.projectLabel && firstGroup.projectLabel !== "-" ? { projectNo: firstGroup.projectLabel } : {}),
      ...(firstGroup?.moldNo ? { moldNo: firstGroup.moldNo } : {}),
      ...(firstDetail?.partNo ? { partNo: firstDetail.partNo, objectType: "part", objectNo: firstDetail.partNo } : {}),
      ...(firstGroup?.supplierName ? { affectedResource: firstGroup.supplierName } : {}),
    };
  });
  return linked;
}

export function entrustOrderLinkedValues(rows: ManagementEntrustOrderRow[]) {
  const linked: Record<string, Record<string, string>> = {};
  rows.forEach((row) => {
    if (!row.orderNo) {
      return;
    }
    linked[row.orderNo] = {
      ...(row.projectNo ? { projectNo: row.projectNo } : {}),
      ...(row.moldNo ? { moldNo: row.moldNo } : {}),
      ...(row.partNo ? { partNo: row.partNo } : {}),
      ...(row.supplierName ? { affectedResource: row.supplierName } : {}),
    };
  });
  return linked;
}

export function normalizeEntrustProjectKey(value: string | null | undefined) {
  return String(value ?? "").trim().toUpperCase();
}

export function entrustOrderScopeItems(order: ManagementEntrustOrderRow): EntrustScopeItem[] {
  if (order.scopeItems?.length) {
    return order.scopeItems.filter((item) => item.moldNo || item.partNo);
  }
  if (order.moldNo || order.partNo) {
    return [{ moldNo: order.moldNo, partNo: order.partNo, partName: order.partName }];
  }
  return [];
}

export function mergeEntrustScopeItems(...groups: EntrustScopeItem[][]): EntrustScopeItem[] {
  const seen = new Set<string>();
  const merged: EntrustScopeItem[] = [];
  groups.flat().forEach((item) => {
    const key = `${item.moldNo}|${item.partNo}`.toUpperCase();
    if (!key || key === "|" || seen.has(key)) {
      return;
    }
    seen.add(key);
    merged.push(item);
  });
  return merged;
}

export function entrustScopeMoldOptionsFromItems(items: EntrustScopeItem[]): InteractionOption[] {
  return uniqueInteractionOptions(
    items
      .filter((item) => item.moldNo)
      .map((item) => ({ label: item.moldNo, value: item.moldNo })),
  );
}

export function entrustScopePartOptionsFromItems(items: EntrustScopeItem[], moldNo?: string | null): InteractionOption[] {
  const normalizedMold = moldNo?.trim().toUpperCase();
  const scoped = normalizedMold
    ? items.filter((item) => !item.moldNo || item.moldNo.toUpperCase() === normalizedMold)
    : items;
  return uniqueInteractionOptions(
    scoped
      .filter((item) => item.partNo)
      .map((item) => ({
        label: [item.partNo, item.partName].filter(Boolean).join(" / "),
        value: item.partNo,
      })),
  );
}

export function buildEntrustProjectScopeMap(
  projects: ManagementEntrustProjectRow[],
  orders: ManagementEntrustOrderRow[],
  projectPartsMap: Record<string, EntrustScopeItem[]>,
): Record<string, EntrustScopeItem[]> {
  const map: Record<string, EntrustScopeItem[]> = {};
  projects.forEach((project) => {
    const key = normalizeEntrustProjectKey(project.projectNo);
    if (key) {
      map[key] = [];
    }
  });
  orders.forEach((order) => {
    const key = normalizeEntrustProjectKey(order.projectNo);
    if (!key) {
      return;
    }
    map[key] = mergeEntrustScopeItems(map[key] ?? [], entrustOrderScopeItems(order));
  });
  Object.entries(projectPartsMap).forEach(([projectNo, items]) => {
    const key = normalizeEntrustProjectKey(projectNo);
    if (!key || !items.length) {
      return;
    }
    map[key] = map[key]?.length ? mergeEntrustScopeItems(map[key], items) : mergeEntrustScopeItems(items);
  });
  return map;
}

export function entrustProjectLinkedValues(
  projects: ManagementEntrustProjectRow[],
  orders: ManagementEntrustOrderRow[],
  scopesByProject: Record<string, EntrustScopeItem[]>,
) {
  const linked: Record<string, Record<string, string>> = {};
  projects.forEach((project) => {
    if (!project.projectNo) {
      return;
    }
    const key = normalizeEntrustProjectKey(project.projectNo);
    const projectOrders = orders.filter((row) => normalizeEntrustProjectKey(row.projectNo) === key);
    const scope = scopesByProject[key] ?? [];
    const patch: Record<string, string> = {};
    if (projectOrders.length === 1) {
      patch.relatedDocNo = projectOrders[0].orderNo;
      if (projectOrders[0].supplierName) {
        patch.affectedResource = projectOrders[0].supplierName;
      }
    }
    if (scope.length === 1) {
      if (scope[0].moldNo) {
        patch.moldNo = scope[0].moldNo;
      }
      if (scope[0].partNo) {
        patch.partNo = scope[0].partNo;
      }
    }
    if (Object.keys(patch).length) {
      linked[project.projectNo] = patch;
    }
  });
  return linked;
}

export function entrustMoldLinkedValues(
  scopesByProject: Record<string, EntrustScopeItem[]>,
  projects: ManagementEntrustProjectRow[],
) {
  const linked: Record<string, Record<string, string>> = {};
  const moldProjects = new Map<string, { moldNo: string; projectNos: string[]; items: EntrustScopeItem[] }>();
  Object.entries(scopesByProject).forEach(([projectKey, items]) => {
    const project = projects.find((row) => normalizeEntrustProjectKey(row.projectNo) === projectKey);
    if (!project?.projectNo) {
      return;
    }
    items.forEach((item) => {
      if (!item.moldNo) {
        return;
      }
      const moldKey = item.moldNo.toUpperCase();
      const existing = moldProjects.get(moldKey) ?? { moldNo: item.moldNo, projectNos: [], items: [] };
      if (!existing.projectNos.includes(project.projectNo)) {
        existing.projectNos.push(project.projectNo);
      }
      existing.items.push(item);
      moldProjects.set(moldKey, existing);
    });
  });
  moldProjects.forEach((entry) => {
    const patch: Record<string, string> = {};
    if (entry.projectNos.length === 1) {
      patch.projectNo = entry.projectNos[0];
    }
    const partsForMold = entry.items.filter((item) => item.partNo);
    if (partsForMold.length === 1) {
      patch.partNo = partsForMold[0].partNo;
    }
    if (Object.keys(patch).length) {
      linked[entry.moldNo] = patch;
    }
  });
  return linked;
}

export function entrustOrderOptionGroupsByProject(
  rows: ManagementEntrustOrderRow[],
  currentValue: unknown,
) {
  const groups: Record<string, InteractionOption[]> = {
    "": selectInteractionOptions(entrustOrderInteractionOptions(rows), currentValue, "请选择委外单"),
  };
  const projectNos = uniqueInteractionOptions(
    rows
      .filter((row) => row.projectNo)
      .map((row) => ({ label: row.projectNo, value: row.projectNo })),
  );
  projectNos.forEach((project) => {
    const projectNo = getString(project.value);
    if (!projectNo) {
      return;
    }
    const scoped = rows.filter((row) => normalizeEntrustProjectKey(row.projectNo) === normalizeEntrustProjectKey(projectNo));
    groups[projectNo] = selectInteractionOptions(entrustOrderInteractionOptions(scoped), currentValue, "请选择委外单");
  });
  return groups;
}

export function entrustMoldOptionGroups(
  orders: ManagementEntrustOrderRow[],
  scopesByProject: Record<string, EntrustScopeItem[]>,
  projects: ManagementEntrustProjectRow[],
  currentValue: unknown,
) {
  const groups: Record<string, InteractionOption[]> = {};
  const allItems = mergeEntrustScopeItems(...Object.values(scopesByProject));
  groups[""] = selectInteractionOptions(
    entrustScopeMoldOptionsFromItems(allItems).map((option) => {
      const moldNo = getString(option.value);
      if (!moldNo) {
        return option;
      }
      const relatedProjects = projects.filter((project) => {
        const scope = scopesByProject[normalizeEntrustProjectKey(project.projectNo)] ?? [];
        return scope.some((item) => item.moldNo.toUpperCase() === moldNo.toUpperCase());
      });
      return {
        label:
          relatedProjects.length === 1
            ? [moldNo, relatedProjects[0].projectNo].filter(Boolean).join(" / ")
            : moldNo,
        value: moldNo,
      };
    }),
    currentValue,
    "请选择模具",
  );
  projects.forEach((project) => {
    if (!project.projectNo) {
      return;
    }
    const scope = scopesByProject[normalizeEntrustProjectKey(project.projectNo)] ?? [];
    groups[project.projectNo] = selectInteractionOptions(entrustScopeMoldOptionsFromItems(scope), currentValue, "请选择模具");
  });
  orders.forEach((row) => {
    if (!row.orderNo) {
      return;
    }
    groups[row.orderNo] = selectInteractionOptions(entrustScopeMoldOptionsFromItems(entrustOrderScopeItems(row)), currentValue, "请选择模具");
  });
  return groups;
}

export function entrustPartOptionGroups(
  orders: ManagementEntrustOrderRow[],
  scopesByProject: Record<string, EntrustScopeItem[]>,
  projects: ManagementEntrustProjectRow[],
  currentValue: unknown,
  currentMoldNo?: string | null,
) {
  const groups: Record<string, InteractionOption[]> = {};
  const allItems = mergeEntrustScopeItems(...Object.values(scopesByProject));
  groups[""] = selectInteractionOptions(entrustScopePartOptionsFromItems(allItems, currentMoldNo), currentValue, "请选择零件");
  projects.forEach((project) => {
    if (!project.projectNo) {
      return;
    }
    const scope = scopesByProject[normalizeEntrustProjectKey(project.projectNo)] ?? [];
    groups[project.projectNo] = selectInteractionOptions(entrustScopePartOptionsFromItems(scope, currentMoldNo), currentValue, "请选择零件");
  });
  orders.forEach((row) => {
    if (!row.orderNo) {
      return;
    }
    groups[row.orderNo] = selectInteractionOptions(entrustScopePartOptionsFromItems(entrustOrderScopeItems(row), currentMoldNo), currentValue, "请选择零件");
  });
  return groups;
}

export function applyEntrustScopeDefaults(
  values: Record<string, unknown>,
  orders: ManagementEntrustOrderRow[],
  scopesByProject: Record<string, EntrustScopeItem[]>,
) {
  const projectKey = normalizeEntrustProjectKey(getString(values.projectNo));
  const projectOrders = projectKey
    ? orders.filter((row) => normalizeEntrustProjectKey(row.projectNo) === projectKey)
    : [];
  if (!getString(values.relatedDocNo) && projectOrders.length === 1) {
    values.relatedDocNo = projectOrders[0].orderNo;
    if (!getString(values.affectedResource) && projectOrders[0].supplierName) {
      values.affectedResource = projectOrders[0].supplierName;
    }
  }
  const orderNo = getString(values.relatedDocNo);
  const matchedOrder = orderNo ? orders.find((row) => row.orderNo === orderNo) : undefined;
  const scope = projectKey ? scopesByProject[projectKey] ?? [] : [];
  const activeScope = matchedOrder ? entrustOrderScopeItems(matchedOrder) : scope;
  if (!getString(values.moldNo) && activeScope.length === 1 && activeScope[0].moldNo) {
    values.moldNo = activeScope[0].moldNo;
  }
  const moldNo = getString(values.moldNo);
  const partCandidates = moldNo
    ? activeScope.filter((item) => !item.moldNo || item.moldNo.toUpperCase() === moldNo.toUpperCase())
    : activeScope;
  if (!getString(values.partNo) && partCandidates.length === 1 && partCandidates[0].partNo) {
    values.partNo = partCandidates[0].partNo;
  }
  return values;
}

export function partInteractionOptions(workOrderRows: ManagementWorkOrderRow[], fallbackPartRows: ManagementPartRow[]) {
  const workOrderPartOptions = workOrderRows
    .filter((row) => row.partNo)
    .map((row) => ({
      label: [row.partNo, row.partName].filter(Boolean).join(" / "),
      value: row.partNo,
    }));
  if (workOrderPartOptions.length > 0) {
    return uniqueInteractionOptions(workOrderPartOptions);
  }
  return uniqueInteractionOptions(
    fallbackPartRows
      .filter((row) => row.partNo)
      .map((row) => ({
        label: [row.partNo, row.partName].filter(Boolean).join(" / "),
        value: row.partNo,
      })),
  );
}

export function equipmentInteractionOptions(rows: ManagementEquipmentRow[]) {
  return uniqueInteractionOptions(
    rows
      .filter((row) => row.equipmentCode)
      .map((row) => ({
        label: [row.equipmentCode, row.equipmentName].filter(Boolean).join(" / "),
        value: row.equipmentCode,
      })),
  );
}

export function selectInteractionOptions(
  options: InteractionOption[],
  currentValue: unknown,
  placeholder: string,
) {
  const current = getString(currentValue);
  const normalizedCurrent = current?.trim().toUpperCase();
  const hasCurrent =
    normalizedCurrent &&
    options.some((option) => getString(option.value)?.trim().toUpperCase() === normalizedCurrent);
  return [
    { label: placeholder, value: "" },
    ...uniqueInteractionOptions([
      ...(current && !hasCurrent ? [{ label: current, value: current }] : []),
      ...options,
    ]),
  ];
}

export function singleSelectInteractionOptions(currentValue: unknown, placeholder: string, label?: string | null) {
  const value = getString(currentValue);
  return [
    { label: placeholder, value: "" },
    ...(value ? [{ label: label || value, value }] : []),
  ];
}

export function workOrderLinkedValues(rows: ManagementWorkOrderRow[]) {
  const linked: Record<string, Record<string, unknown>> = {};
  rows.forEach((row) => {
    if (!row.orderNo) {
      return;
    }
    linked[row.orderNo] = {
      ...(row.moldNo ? { moldNo: row.moldNo } : {}),
      ...(row.partNo ? { partNo: row.partNo } : {}),
    };
  });
  return linked;
}

export function moldOptionGroupsByWorkOrder(
  rows: ManagementWorkOrderRow[],
  fallbackOptions: InteractionOption[],
  currentValue: unknown,
) {
  const groups: Record<string, InteractionOption[]> = {
    "": selectInteractionOptions(fallbackOptions, currentValue, "请选择模具"),
  };
  rows.forEach((row) => {
    if (!row.orderNo) {
      return;
    }
    groups[row.orderNo] = singleSelectInteractionOptions(row.moldNo, "请选择模具");
  });
  return groups;
}

export function partOptionGroupsByWorkOrder(
  rows: ManagementWorkOrderRow[],
  fallbackOptions: InteractionOption[],
  currentValue: unknown,
) {
  const groups: Record<string, InteractionOption[]> = {
    "": selectInteractionOptions(fallbackOptions, currentValue, "请选择零件"),
  };
  rows.forEach((row) => {
    if (!row.orderNo) {
      return;
    }
    groups[row.orderNo] = singleSelectInteractionOptions(
      row.partNo,
      "请选择零件",
      [row.partNo, row.partName].filter(Boolean).join(" / "),
    );
  });
  return groups;
}
