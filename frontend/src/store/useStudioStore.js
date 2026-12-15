import { create } from "zustand";

export const useStudioStore = create((set) => ({
  sidebarCollapsed: false,
  searchOpen: false,
  helpOpen: false,
  recentRequestIds: [],
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
  setSearchOpen: (open) => set({ searchOpen: open }),
  setHelpOpen: (open) => set({ helpOpen: open }),
  addRecentRequestId: (id) =>
    set((s) => ({
      recentRequestIds: [id, ...s.recentRequestIds.filter((x) => x !== id)].slice(0, 10)
    }))
}));
