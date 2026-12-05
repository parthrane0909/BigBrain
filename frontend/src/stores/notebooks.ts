import { defineStore } from "pinia";
import { api } from "@/services/api";
import type { Notebook } from "@/types";

export const useNotebooksStore = defineStore("notebooks", {
  state: () => ({
    notebooks: [] as Notebook[],
    loading: false,
    error: null as string | null,
  }),
  getters: {
    recentlyModified: (s): Notebook[] => [...s.notebooks].sort((a, b) => b.updated_at.localeCompare(a.updated_at)),
    recentlyAccessed: (s): Notebook[] => [...s.notebooks].sort((a, b) => (b.last_accessed_at ?? "").localeCompare(a.last_accessed_at ?? "")),
    search: (s) => (q: string) => {
      const needle = q.trim().toLowerCase();
      if (!needle) return s.notebooks;
      return s.notebooks.filter((n) => n.name.toLowerCase().includes(needle) || (n.description ?? "").toLowerCase().includes(needle));
    },
  },
  actions: {
    async fetchAll() {
      this.loading = true; this.error = null;
      try { this.notebooks = await api.listNotebooks(); }
      catch (e) { this.error = (e as Error).message; }
      finally { this.loading = false; }
    },
    async create(name: string, description?: string) {
      const nb = await api.createNotebook(name, description);
      this.notebooks.unshift(nb);
      return nb;
    },
    async rename(id: string, name: string) {
      const nb = await api.updateNotebook(id, { name });
      const i = this.notebooks.findIndex((n) => n.id === id);
      if (i >= 0) this.notebooks[i] = nb;
      return nb;
    },
    async remove(id: string) {
      await api.deleteNotebook(id);
      this.notebooks = this.notebooks.filter((n) => n.id !== id);
    },
  },
});
