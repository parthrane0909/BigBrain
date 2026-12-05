import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/services/api", () => ({
  api: {
    listConversations: vi.fn().mockResolvedValue([]),
    getMessages: vi.fn().mockResolvedValue([]),
    clearConversation: vi.fn(),
    createNote: vi.fn().mockResolvedValue({}),
  },
  streamChat: vi.fn(),
}));

import { api, streamChat } from "@/services/api";
import { useSourcesStore } from "@/stores/sources";
import ChatInterface from "@/components/ChatInterface.vue";

beforeEach(() => { setActivePinia(createPinia()); vi.clearAllMocks(); (api.listConversations as any).mockResolvedValue([]); });

describe("ChatInterface", () => {
  it("renders chat + suggested questions", async () => {
    const w = mount(ChatInterface, { props: { notebookId: "n1" }, global: { plugins: [] } });
    await flushPromises();
    expect(w.text()).toContain("Research assistant");
    expect(w.text()).toContain("Ask across your sources");
    expect(w.find("textarea").exists()).toBe(true);
  });

  it("submits a question and streams tokens + citations", async () => {
    (streamChat as any).mockImplementation(async (_n: string, _req: unknown, h: any) => {
      h.onStart?.({ conversation_id: "c1" });
      h.onToken?.("Hello ");
      h.onToken?.("world");
      h.onCitation?.({ source_id: "s1", source_filename: "a.pdf", chunk_id: "k1", page_number: 2, cited_text: "x" });
      h.onComplete?.({ message_id: "m1", conversation_id: "c1", citations: [{ source_id: "s1", source_filename: "a.pdf", chunk_id: "k1", page_number: 2, cited_text: "x" }] });
    });
    const store = useSourcesStore(); store.sources = [];
    const w = mount(ChatInterface, { props: { notebookId: "n1" }, global: { plugins: [] } });
    await flushPromises();
    await w.find("textarea").setValue("What is X?");
    await w.find("form").trigger("submit");
    await flushPromises();
    expect(streamChat).toHaveBeenCalled();
    const req = (streamChat as any).mock.calls[0][1];
    expect(req.question).toBe("What is X?");
    expect(w.text()).toContain("Hello world");
    // citation rendered
    expect(w.text()).toContain("a.pdf");
    expect(w.text()).toContain("p.2");
  });

  it("passes selected sources in SELECTED mode", async () => {
    (streamChat as any).mockImplementation(async (_n: string, _r: unknown, h: any) => { h.onComplete?.({ message_id: "m", conversation_id: "c", citations: [] }); });
    const store = useSourcesStore(); store.mode = "SELECTED";
    store.sources = [{ id: "s1", status: "COMPLETED" } as never];
    store.selectedIds = ["s1"];
    const w = mount(ChatInterface, { props: { notebookId: "n1" }, global: { plugins: [] } });
    await flushPromises();
    await w.find("textarea").setValue("q");
    await w.find("form").trigger("submit");
    await flushPromises();
    const req = (streamChat as any).mock.calls[0][1];
    expect(req.mode).toBe("SELECTED");
    expect(req.selected_source_ids).toEqual(["s1"]);
  });

  it("shows error state on stream error", async () => {
    (streamChat as any).mockImplementation(async (_n: string, _r: unknown, h: any) => { h.onError?.({ code: "llm_not_configured", message: "Set GROQ_API_KEY" }); });
    const w = mount(ChatInterface, { props: { notebookId: "n1" }, global: { plugins: [] } });
    await flushPromises();
    await w.find("textarea").setValue("q");
    await w.find("form").trigger("submit");
    await flushPromises();
    expect(w.find("[role=alert]").text()).toContain("GROQ_API_KEY");
  });

  it("save answer as note", async () => {
    (streamChat as any).mockImplementation(async (_n: string, _r: unknown, h: any) => { h.onToken?.("answer"); h.onComplete?.({ message_id: "m", conversation_id: "c", citations: [] }); });
    const w = mount(ChatInterface, { props: { notebookId: "n1" }, global: { plugins: [] } });
    await flushPromises();
    await w.find("textarea").setValue("q"); await w.find("form").trigger("submit"); await flushPromises();
    const saveBtn = w.findAll("button").find((b) => b.text().includes("Save as note"));
    await saveBtn?.trigger("click"); await flushPromises();
    expect(api.createNote).toHaveBeenCalled();
  });
});
