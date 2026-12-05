import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/services/api", () => ({
  api: {
    listNotebooks: vi.fn(),
    listFolders: vi.fn().mockResolvedValue([]),
    queryNotebooks: vi.fn(),
    libraryStats: vi.fn().mockResolvedValue({ total_notebooks: 0, total_documents: 0, total_favorites: 0, total_folders: 0 }),
    createNotebook: vi.fn(),
    updateNotebook: vi.fn(),
    deleteNotebook: vi.fn(),
    toggleFavorite: vi.fn(),
    moveNotebookFolder: vi.fn(),
    createFolder: vi.fn(),
    renameFolder: vi.fn(),
    deleteFolder: vi.fn(),
  },
  streamChat: vi.fn(),
}));

import { api } from "@/services/api";
import LibraryView from "@/views/LibraryView.vue";

function router() {
  return createRouter({ history: createMemoryHistory(), routes: [{ path: "/", component: { template: "<div/>" } }, { path: "/notebooks/:id", name: "notebook", component: { template: "<div/>" } }] });
}

const paged = (items: unknown[]) => ({ items, total: items.length, page: 1, page_size: 10, total_pages: 1 });

beforeEach(() => {
  setActivePinia(createPinia()); vi.clearAllMocks();
  (api.listFolders as any).mockResolvedValue([]);
  (api.libraryStats as any).mockResolvedValue({ total_notebooks: 0, total_documents: 0, total_favorites: 0, total_folders: 0 });
  (api.queryNotebooks as any).mockResolvedValue(paged([]));
});

describe("LibraryView dashboard", () => {
  it("renders hero + library + real stat cards", async () => {
    (api.libraryStats as any).mockResolvedValue({ total_notebooks: 3, total_documents: 7, total_favorites: 1, total_folders: 2 });
    const w = mount(LibraryView, { global: { plugins: [router()] } });
    await flushPromises();
    expect(w.text()).toContain("Your knowledge, connected and understood.");
    expect(w.text()).toContain("BigBrain");
    expect(w.text()).toContain("All Notebooks");
    expect(w.text()).toContain("Total Documents");
    // real values
    expect(w.text()).toContain("7");
  });

  it("shows table-based library, no duplicate sections", async () => {
    (api.queryNotebooks as any).mockResolvedValue(paged([
      { id: "1", name: "Machine Learning", description: "ml", created_at: "2026-01-01T00:00:00Z", updated_at: "2026-01-02T00:00:00Z", last_accessed_at: null, source_count: 3, note_count: 0, is_favorite: false, folder_id: null, folder_name: null },
    ]));
    const w = mount(LibraryView, { global: { plugins: [router()] } });
    await flushPromises();
    expect(w.find("table").exists()).toBe(true);
    expect(w.text()).toContain("Machine Learning");
    expect(w.text()).toContain("Documents");
    // occurs once in the table (not repeated across Recent + Modified + All)
    const occurrences = (w.text().match(/Machine Learning/g) || []).length;
    expect(occurrences).toBe(1);
  });

  it("creates a notebook", async () => {
    (api.createNotebook as any).mockResolvedValue({ id: "9", name: "GATE" });
    const w = mount(LibraryView, { global: { plugins: [router()] } });
    await flushPromises();
    await w.find(".btn--primary").trigger("click");
    await w.find('input[type="text"]').setValue("GATE");
    const createBtn = w.findAll("button").find((b) => b.text().trim() === "Create");
    await createBtn?.trigger("click"); await flushPromises();
    expect(api.createNotebook).toHaveBeenCalledWith("GATE", undefined);
  });

  it("search updates table", async () => {
    const w = mount(LibraryView, { global: { plugins: [router()] } });
    await flushPromises();
    await w.find('input[type="search"]').setValue("alp"); await flushPromises();
    expect(api.queryNotebooks).toHaveBeenCalledWith(expect.objectContaining({ search: "alp" }));
  });

  it("sorting toggles + passes sort params", async () => {
    (api.queryNotebooks as any).mockResolvedValue(paged([{ id: "1", name: "X", description: null, created_at: "x", updated_at: "x", last_accessed_at: null, source_count: 0, note_count: 0, is_favorite: false, folder_id: null, folder_name: null }]));
    const w = mount(LibraryView, { global: { plugins: [router()] } });
    await flushPromises();
    const nameTh = w.find("table").findAll("button").find((b) => b.text().includes("Notebook"));
    await nameTh?.trigger("click"); await flushPromises();
    expect(api.queryNotebooks).toHaveBeenCalledWith(expect.objectContaining({ sort_by: "name" }));
  });

  it("favorite toggle persists", async () => {
    (api.queryNotebooks as any).mockResolvedValue(paged([{ id: "1", name: "X", description: null, created_at: "x", updated_at: "x", last_accessed_at: null, source_count: 0, note_count: 0, is_favorite: false, folder_id: null, folder_name: null }]));
    const w = mount(LibraryView, { global: { plugins: [router()] } });
    await flushPromises();
    await w.find(".star").trigger("click"); await flushPromises();
    expect(api.toggleFavorite).toHaveBeenCalledWith("1");
  });

  it("folder creation", async () => {
    const w = mount(LibraryView, { global: { plugins: [router()] } });
    await flushPromises();
    await w.find(".nav__add").trigger("click");
    const input = w.find('input[aria-label="Folder name"]');
    await input.setValue("Research");
    await input.trigger("keydown.enter"); await flushPromises();
    expect(api.createFolder).toHaveBeenCalledWith("Research");
    // no separate Add button
    expect(w.findAll("button").some((b) => b.text().trim() === "Add")).toBe(false);
  });

  it("pagination controls", async () => {
    (api.queryNotebooks as any).mockResolvedValue({ items: [], total: 25, page: 1, page_size: 10, total_pages: 3 });
    const w = mount(LibraryView, { global: { plugins: [router()] } });
    await flushPromises();
    expect(w.text()).toContain("page 1 of 3");
    const next = w.findAll("button").find((b) => b.text().includes("Next"));
    await next?.trigger("click"); await flushPromises();
    expect(api.queryNotebooks).toHaveBeenCalledWith(expect.objectContaining({ page: 2 }));
  });

  it("empty state", async () => {
    const w = mount(LibraryView, { global: { plugins: [router()] } });
    await flushPromises();
    expect(w.text()).toContain("No notebooks here yet.");
  });

  it("error state", async () => {
    (api.queryNotebooks as any).mockRejectedValue(new Error("boom"));
    const w = mount(LibraryView, { global: { plugins: [router()] } });
    await flushPromises();
    expect(w.find("[role=alert]").exists()).toBe(true);
  });
});
