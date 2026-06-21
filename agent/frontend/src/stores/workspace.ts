"use client";

/**
 * 工作区面板共享文件和状态的轻量级状态存储。
 */

import { create } from "zustand";

export type WorkspaceSuggestionAction = {
  id?: string | null;
  label?: string | null;
  title?: string | null;
  description?: string | null;
  actionType?: string | null;
  prompt?: string | null;
  routePath?: string | null;
  routeQuery?: Record<string, unknown> | null;
  messageId?: string | null;
  notificationId?: number | null;
  riskLevel?: string | null;
};

type WorkspaceState = {
  multifunctionOpen: boolean;
  suggestedActions: WorkspaceSuggestionAction[];
  suggestedActionHandler?: (action: WorkspaceSuggestionAction) => void;
  setMultifunctionOpen: (open: boolean) => void;
  setSuggestedActions: (
    actions: WorkspaceSuggestionAction[],
    handler?: (action: WorkspaceSuggestionAction) => void,
  ) => void;
  clearSuggestedActions: () => void;
  toggleMultifunction: () => void;
};

export const useWorkspaceStore = create<WorkspaceState>((set) => ({
  multifunctionOpen: false,
  suggestedActions: [],
  setMultifunctionOpen: (open) => set({ multifunctionOpen: open }),
  setSuggestedActions: (actions, handler) =>
    set({ suggestedActions: actions, suggestedActionHandler: handler }),
  clearSuggestedActions: () => set({ suggestedActions: [], suggestedActionHandler: undefined }),
  toggleMultifunction: () => set((state) => ({ multifunctionOpen: !state.multifunctionOpen })),
}));
