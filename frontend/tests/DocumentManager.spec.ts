import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/services/api", () => ({
  api: {
    listSources: vi.fn(),
    uploadPdfs: vi.fn(),
    deleteSource: vi.fn(),
    addTextSource: vi.fn(),
    addUrlSource: vi.fn(),
    webSearch: vi.fn(),
    sourceFileUrl: vi.fn(() => "/api/sources/x/file"),
  },
  streamChat: vi.fn(),
}));

import { useSourcesStore } from "@/stores/sources";
import DocumentManager from "@/components/DocumentManager.vue";

const router = createRouter({ history: createMemoryHistory(), routes: [{ path: "/", component: { template: "<div/>" } }, { path: "/notebooks/:id/source/:sourceId", name: "reader", component: { template: "<div/>" } }] });

const sampleSource = {
  id: "s1", notebook_id: "n1", filename: "paper.pdf", source_type: "PDF", original_url: null,
  file_size: 2048, page_count: 5, status: "COMPLETED", processing_error: null,
  created_at: "2026-01-01T00:00:00Z", updated_at: "2026-01-01T00:00:00Z", chunk_count: 7,
};

beforeEach(() => { setActivePinia(createPinia()); vi.clearAllMocks(); });

describe("DocumentManager", () => {
  it("lists sources with status, size, pages, chunks", async () => {
    const store = useSourcesStore();
    store.notebookId = "n1"; store.sources = [sampleSource as never];
    const w = mount(DocumentManager, { global: { plugins: [router] } });
    await flushPromises();
    expect(w.text()).toContain("paper.pdf");
    expect(w.text()).toContain("COMPLETED");
    expect(w.text()).toContain("2.0 KB");
    expect(w.text()).toContain("5 pp");
    expect(w.text()).toContain("7 chunks");
  });

  it("shows processing states", async () => {
    const store = useSourcesStore();
    store.sources = [{ ...sampleSource, status: "PROCESSING" } as never];
    const w = mount(DocumentManager, { global: { plugins: [router] } });
    await flushPromises();
    expect(w.text()).toContain("PROCESSING");
  });

  it("shows failed state + error", async () => {
    const store = useSourcesStore();
    store.sources = [{ ...sampleSource, status: "FAILED", processing_error: "bad pdf" } as never];
    const w = mount(DocumentManager, { global: { plugins: [router] } });
    await flushPromises();
    expect(w.text()).toContain("FAILED");
    expect(w.text()).toContain("bad pdf");
  });

  it("source selection toggles and affects retrieval mode", async () => {
    const store = useSourcesStore();
    store.sources = [sampleSource as never];
    const w = mount(DocumentManager, { global: { plugins: [router] } });
    await flushPromises();
    const checkbox = w.find('input[type="checkbox"]');
    await checkbox.setValue(true);
    expect(store.selectedIds).toContain("s1");
    expect(store.effectiveSelectedIds).toContain("s1");
  });

  it("retrieval mode switch", async () => {
    const store = useSourcesStore();
    const w = mount(DocumentManager, { global: { plugins: [router] } });
    await flushPromises();
    const segs = w.findAll(".seg");
    await segs[1].trigger("click");
    expect(store.mode).toBe("SELECTED");
  });
});
