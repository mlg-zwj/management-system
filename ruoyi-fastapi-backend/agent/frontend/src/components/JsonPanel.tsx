"use client";

/**
 * 用于调试工作流和事件载荷的只读 JSON 查看器。
 */

export function JsonPanel({ value }: { value: unknown }) {
  return <pre className="json-panel">{JSON.stringify(value, null, 2)}</pre>;
}
