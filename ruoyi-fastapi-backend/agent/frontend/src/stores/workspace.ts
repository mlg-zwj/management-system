"use client";

/**
 * 工作区面板共享文件和状态的轻量级状态存储。
 */

import { create } from "zustand";

type WorkspaceState = {
  multifunctionOpen: boolean;
  setMultifunctionOpen: (open: boolean) => void;
  toggleMultifunction: () => void;
};

export const useWorkspaceStore = create<WorkspaceState>((set) => ({
  multifunctionOpen: false,
  setMultifunctionOpen: (open) => set({ multifunctionOpen: open }),
  toggleMultifunction: () => set((state) => ({ multifunctionOpen: !state.multifunctionOpen })),
}));
