export type WorkOrderGenerationIntentMode = "preview" | "direct";

export function workOrderGenerationIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  if (/(待排产|已排产|预排产|正式排产|排产计划|排程|机台|设备|工序|工时|甘特|产能)/.test(text)) {
    return false;
  }
  return (
    /(可下达|可下|能下|候选).{0,12}(生产)?工单|工单.{0,12}(可下达|可下|能下|候选)/.test(text) ||
    /(生成|创建|新增|开|发|下达).{0,12}(生产)?工单|工单.{0,12}(生成|下达|创建|批量|全选)/.test(text)
  );
}

export function workOrderGenerationIntentMode(content: string): WorkOrderGenerationIntentMode | null {
  if (!workOrderGenerationIntent(content)) {
    return null;
  }
  const text = content.trim();
  if (
    /(直接|自动|全部|全量|立刻|马上|帮我|给我).{0,8}(下|生成|创建|下达).{0,8}(生产)?工单|工单.{0,8}(直接|自动|全部|全量|马上|立刻).{0,8}(下达|生成|创建)/.test(
      text,
    )
  ) {
    return "direct";
  }
  return "preview";
}
