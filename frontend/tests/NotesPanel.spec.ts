import { mount, flushPromises } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/services/api", () => ({
  api: {
    listNotes: vi.fn().mockResolvedValue([]),
    createNote: vi.fn(),
    updateNote: vi.fn(),
    deleteNote: vi.fn(),
  },
}));

import { api } from "@/services/api";
import NotesPanel from "@/components/NotesPanel.vue";

beforeEach(() => vi.clearAllMocks());

describe("NotesPanel", () => {
  it("renders + empty", async () => {
    (api.listNotes as any).mockResolvedValue([]);
    const w = mount(NotesPanel, { props: { notebookId: "n1" } });
    await flushPromises();
    expect(w.text()).toContain("Notes");
    expect(w.text()).toContain("No notes yet");
  });

  it("creates a note", async () => {
    (api.listNotes as any).mockResolvedValue([]);
    (api.createNote as any).mockResolvedValue({ id: "x", notebook_id: "n1", title: "Untitled note", content: "", created_at: "x", updated_at: "x" });
    const w = mount(NotesPanel, { props: { notebookId: "n1" } });
    await flushPromises();
    const btn = w.findAll("button").find((b) => b.text().includes("New"));
    await btn?.trigger("click"); await flushPromises();
    expect(api.createNote).toHaveBeenCalledWith("n1", "Untitled note", "");
  });

  it("lists notes", async () => {
    (api.listNotes as any).mockResolvedValue([{ id: "x", notebook_id: "n1", title: "My note", content: "hello", created_at: "x", updated_at: "x" }]);
    const w = mount(NotesPanel, { props: { notebookId: "n1" } });
    await flushPromises();
    expect(w.text()).toContain("My note");
  });
});
