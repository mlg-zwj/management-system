"use client";

/**
 * 用于展示后端会话状态的小型视觉徽标。
 */

export function StatusPill({ status }: { status: string | null | undefined }) {
  const value = status || "unknown";
  return (
    <span className="pill" data-status={value}>
      {value}
    </span>
  );
}
