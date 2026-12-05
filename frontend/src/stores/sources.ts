import { defineStore } from "pinia";
import { api } from "@/services/api";
import type { RetrievalMode, Source } from "@/types";

export const useSourcesStore = defineStore("sources", {
  state: () => ({
    notebookId: null as string | null,
    sources: [] as Source[],
    loading: false,
    error: null as string | null,
    mode: "ALL" as RetrievalMode,
    selectedIds: [] as string[],
    search: "",
  }),
  getters: {
    completed: (s): Source[] => s.sources.filter((x) => x.status === "COMPLETED"),
    filtered: (s): Source[] => {
      const q = s.search.trim().toLowerCase();
      if (!q) return s.sources;
      return s.sources.filter((x) => x.filename.toLowerCase().includes(q));
    },
    effectiveSelectedIds(s): string[] {
      const completed = new Set(s.sources.filter((x) => x.status === "COMPLETED").map((x) => x.id));
      return s.selectedIds.filter((id) => completed.has(id));
    },
  },
  actions: {
    async load(notebookId: string) {
      this.notebookId = notebookId; this.loading = true; this.error = null;
      try { this.sources = await api.listSources(notebookId); restoreSelection(notebookId, this); }
      catch (e) { this.error = (e as Error).message; }
      finally { this.loading = false; }
    },
    async refresh() { if (this.notebookId) this.sources = await api.listSources(this.notebookId); },
    async uploadPdfs(files: File[]) {
      if (!this.notebookId) return;
      this.error = null;
      try { await api.uploadPdfs(this.notebookId, files); await this.refresh(); }
      catch (e) { this.error = (e as Error).message; throw e; }
    },
    async addText(title: string, content: string, source_type = "TEXT") {
      if (!this.notebookId) return;
      await api.addTextSource(this.notebookId, title, content, source_type); await this.refresh();
    },
    async addUrl(url: string, title?: string) {
      if (!this.notebookId) return;
      await api.addUrlSource(this.notebookId, url, title); await this.refresh();
    },
    async remove(id: string) {
      await api.deleteSource(id);
      this.sources = this.sources.filter((s) => s.id !== id);
      this.selectedIds = this.selectedIds.filter((x) => x !== id);
      persistSelection(this);
    },
    toggle(id: string) {
      const i = this.selectedIds.indexOf(id);
      if (i >= 0) this.selectedIds.splice(i, 1); else this.selectedIds.push(id);
      persistSelection(this);
    },
    setMode(mode: RetrievalMode) { this.mode = mode; persistSelection(this); },
  },
});

function key(notebookId: string) { return `vb:selection:${notebookId}`; }

function persistSelection(s: { notebookId: string | null; selectedIds: string[]; mode: RetrievalMode }) {
  if (!s.notebookId) return;
  try { localStorage.setItem(key(s.notebookId), JSON.stringify({ selectedIds: s.selectedIds, mode: s.mode })); } catch { /* ignore */ }
}

function restoreSelection(notebookId: string, s: { selectedIds: string[]; mode: RetrievalMode }) {
  try {
    const raw = localStorage.getItem(key(notebookId));
    if (raw) { const d = JSON.parse(raw); s.selectedIds = d.selectedIds ?? []; s.mode = d.mode ?? "ALL"; }
  } catch { /* ignore */ }
}
