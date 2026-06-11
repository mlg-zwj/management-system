"use client";

/**
 * 会话对话页和事件检查页使用的二级导航。
 */

import Link from "next/link";
import { Bug, GitBranch, Layers } from "lucide-react";
import { withEmbeddedErpParams } from "@/lib/auth";
import { term } from "@/lib/localization";
import { useLocalSettings } from "@/lib/useLocalSettings";

export function SessionNav({ sessionId }: { sessionId: string }) {
  const settings = useLocalSettings();
  const items = [
    { href: `/session/${sessionId}`, label: settings.language === "en-US" ? "Timeline" : "时间线", icon: GitBranch },
    { href: `/session/${sessionId}/state`, label: term(settings, "status"), icon: Layers },
    { href: `/session/${sessionId}/debug`, label: "Debug", icon: Bug },
  ];

  return (
    <div className="subnav">
      {items.map((item) => {
        const Icon = item.icon;
        return (
          <Link href={withEmbeddedErpParams(item.href)} key={item.href}>
            <Icon size={14} />
            <span>{item.label}</span>
          </Link>
        );
      })}
    </div>
  );
}
