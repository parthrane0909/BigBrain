import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/services/api", () => ({ api: { listNotebooks: vi.fn().mockResolvedValue([]) }, streamChat: vi.fn() }));

import LibraryView from "@/views/LibraryView.vue";
import { createRouter, createMemoryHistory } from "vue-router";

beforeEach(() => setActivePinia(createPinia()));

describe("responsive", () => {
  it("renders without crashing at small viewport", async () => {
    window.innerWidth = 360;
    const router = createRouter({ history: createMemoryHistory(), routes: [{ path: "/", component: { template: "<div/>" } }] });
    const w = mount(LibraryView, { global: { plugins: [router] } });
    await flushPromises();
    expect(w.exists()).toBe(true);
    expect(w.find("h1").exists()).toBe(true);
  });
});
