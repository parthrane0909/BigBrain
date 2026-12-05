import { defineStore } from "pinia";
import { api } from "@/services/api";
import type { Folder } from "@/types";

export const useFoldersStore = defineStore("folders", {
  state: () => ({ folders: [] as Folder[], loading: false, error: null as string | null }),
  actions: {
    async load() {
      this.loading = true; this.error = null;
      try { this.folders = await api.listFolders(); }
      catch (e) { this.error = (e as Error).message; }
      finally { this.loading = false; }
    },
    async create(name: string) { const f = await api.createFolder(name); await this.load(); return f; },
    async rename(id: string, name: string) { await api.renameFolder(id, name); await this.load(); },
    async remove(id: string) { await api.deleteFolder(id); await this.load(); },
  },
});
