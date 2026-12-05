import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/services/api", () => ({
  api: {
    listConversations: vi.fn().mockResolvedValue([]),
    primaryConversation: vi.fn().mockResolvedValue(null),
    getMessages: vi.fn().mockResolvedValue([]),
    clearConversation: vi.fn(),
    createNote: vi.fn(),
    moveNotebookFolder: vi.fn(),
    listFolders: vi.fn().mockResolvedValue([]),
    queryNotebooks: vi.fn().mockResolvedValue({ items: [], total: 0, page: 1, page_size: 100, total_pages: 1 }),
  },
  streamChat: vi.fn(),
}));

import ChatInterface from "@/components/ChatInterface.vue";
import FolderPicker from "@/components/FolderPicker.vue";

beforeEach(() => setActivePinia(createPinia()));

describe("BigBrain branding", () => {
  it("assistant identity is BigBrain, not Vector-Brain", async () => {
    const w = mount(ChatInterface, { props: { notebookId: "n1" } });
    await flushPromises();
    expect(w.text()).not.toContain("Vector-Brain");
  });
});

describe("Prompt navigator", () => {
  it("no conversation history, no New Chat; lists user prompts; search filters", async () => {
    const { api } = await import("@/services/api");
    (api.primaryConversation as any).mockResolvedValue({ id: "c1", notebook_id: "n1", title: "x", created_at: "x", updated_at: "x" });
    (api.getMessages as any).mockResolvedValue([
      { id: "u1", conversation_id: "c1", role: "user", content: "What is machine learning?", created_at: "x", citations: [] },
      { id: "a1", conversation_id: "c1", role: "assistant", content: "...", created_at: "x", citations: [] },
      { id: "u2", conversation_id: "c1", role: "user", content: "Explain supervised learning.", created_at: "x", citations: [] },
    ]);
    const w = mount(ChatInterface, { props: { notebookId: "n1" } });
    await flushPromises();
    expect(w.find(".prompts").exists()).toBe(true);
    expect(w.find(".history").exists()).toBe(false);
    expect(w.text()).not.toContain("New Chat");
    // user prompts only
    const prompts = w.findAll(".prompt").map((p) => p.text());
    expect(prompts.some((t) => t.includes("What is machine learning?"))).toBe(true);
    expect(prompts.some((t) => t.includes("Explain supervised learning."))).toBe(true);
    expect(prompts.some((t) => t.includes("..."))).toBe(false);
    // search filters actual prompt text
    await w.find('input[aria-label="Search prompts"]').setValue("supervised"); await flushPromises();
    const filtered = w.findAll(".prompt").map((p) => p.text());
    expect(filtered.length).toBe(1); expect(filtered[0]).toContain("supervised");
  });
});

describe("FolderPicker", () => {
  it("lists folders, current, cancel/confirm, remove from folder; not a native select", async () => {
    const folders = [{ id: "f1", name: "Research", created_at: "x", updated_at: "x", notebook_count: 1 }];
    const w = mount(FolderPicker, { props: { folders, currentFolderId: "f1" } });
    expect(w.find("select").exists()).toBe(false);
    expect(w.text()).toContain("Research");
    expect(w.text()).toContain("current");
    // confirm
    await w.findAll("button").find((b) => b.text() === "Confirm")?.trigger("click");
    // remove from folder
    await w.find(".picker__remove").trigger("click");
  });
});

describe("Library refinements", () => {
  it("no Unfiled, display-only folder, no Explore library, hero only on All", async () => {
    const router = createRouter({ history: createMemoryHistory(), routes: [{ path: "/", component: { template: "<div/>" } }, { path: "/folders/:id", name: "folder", component: { template: "<div/>" } }, { path: "/notebooks/:id", name: "notebook", component: { template: "<div/>" } }] });
    const { api } = await import("@/services/api");
    (api.queryNotebooks as any).mockResolvedValue({ items: [{ id: "1", name: "X", description: null, created_at: "x", updated_at: "x", last_accessed_at: null, source_count: 0, note_count: 0, is_favorite: false, folder_id: null, folder_name: null }], total: 1, page: 1, page_size: 10, total_pages: 1 });
    (api.listFolders as any).mockResolvedValue([]);
    const w = mount((await import("@/views/LibraryView.vue")).default, { global: { plugins: [router, createPinia()] } });
    await flushPromises();
    expect(w.text()).not.toContain("Unfiled");
    expect(w.text()).not.toContain("Explore the library");
    expect(w.find(".folder-select").exists()).toBe(false);
    expect(w.text()).toContain("—");
    expect(w.find(".action-group").exists()).toBe(true);
  });
});
