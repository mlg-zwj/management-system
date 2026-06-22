"use client";

import { Wrench } from "lucide-react";

import { conversationToolbarRegistry } from "@/modules/platform/conversation/toolbarRegistry";

export function registerPlaceholderConversationToolbarTools() {
  conversationToolbarRegistry.register(
    {
      id: "placeholder.role-tool",
      label: "占位按钮",
      title: "工具占位，功能待接入",
      icon: Wrench,
      order: 1000,
      roleKeys: ["purchase_user"],
      disabled: true,
    },
    { replace: true },
  );
}
