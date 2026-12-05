<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "@/services/api";
import type { Source } from "@/types";

const props = defineProps<{ id: string; sourceId: string }>();
const route = useRoute();
const router = useRouter();
const source = ref<Source | null>(null);
const loading = ref(true);
const error = ref<string | null>(null);
const page = ref(Number(route.query.page) || 1);
const chunks = ref<{ id: string; chunk_index: number; page_number: number | null; content: string }[]>([]);
const search = ref("");

const fileUrl = computed(() => `/api/notebooks/${props.id}/sources/${props.sourceId}/file#page=${page.value}`);
const isPdf = computed(() => source.value?.source_type === "PDF");
const totalPages = computed(() => source.value?.page_count ?? null);

const filteredChunks = computed(() => {
  const q = search.value.trim().toLowerCase();
  if (!q) return chunks.value;
  return chunks.value.filter((c) => c.content.toLowerCase().includes(q));
});

onMounted(async () => {
  try {
    source.value = (await api.listSources(props.id)).find((s) => s.id === props.sourceId) ?? null;
    if (!source.value) { /* fetch direct not available; rely on list */ }
    chunks.value = await (await fetch(`/api/sources/${props.sourceId}/chunks`)).json();
  } catch (e) { error.value = (e as Error).message; }
  finally { loading.value = false; }
});

function prev() { if (page.value > 1) page.value--; }
function next() { page.value++; }
function back() { router.push({ name: "notebook", params: { id: props.id } }); }

async function createNoteFromPassage(text: string) {
  const title = `From ${source.value?.filename ?? "source"}`;
  await api.createNote(props.id, title, text);
}
</script>

<template>
  <main class="reader">
    <header class="reader__bar">
      <button class="btn btn--ghost btn--sm" @click="back">← Notebook</button>
      <h1 class="reader__title">{{ source?.filename ?? "Document" }}</h1>
      <div class="reader__pager" v-if="isPdf">
        <button class="btn btn--sm" :disabled="page<=1" @click="prev" aria-label="Previous page">‹</button>
        <span>Page {{ page }}<span v-if="totalPages"> / {{ totalPages }}</span></span>
        <button class="btn btn--sm" @click="next" aria-label="Next page">›</button>
      </div>
    </header>

    <div v-if="loading" class="muted pad">Loading…</div>
    <div v-else-if="error" class="error-box pad" role="alert">{{ error }}</div>

    <div v-else class="reader__grid">
      <!-- PDF / original -->
      <section class="reader__doc" aria-label="Document">
        <iframe v-if="isPdf" :src="fileUrl" class="reader__frame" title="PDF viewer" />
        <a v-else-if="source?.original_url" :href="source.original_url" target="_blank" rel="noopener" class="reader__external">Open original ↗</a>
        <div v-else class="reader__text"><p>{{ chunks.map(c=>c.content).join('\n\n') }}</p></div>
      </section>

      <!-- extracted text + search + note -->
      <section class="reader__side" aria-label="Extracted passages">
        <h2>Passages</h2>
        <input v-model="search" type="search" placeholder="Search in document…" class="reader__search" />
        <article v-for="c in filteredChunks" :key="c.id" class="passage">
          <div class="passage__meta">chunk {{ c.chunk_index }}<span v-if="c.page_number!=null"> · p.{{ c.page_number }}</span></div>
          <p>{{ c.content }}</p>
          <button class="btn btn--ghost btn--sm" @click="createNoteFromPassage(c.content)">Create note</button>
        </article>
        <p v-if="!filteredChunks.length" class="muted">No matching passages.</p>
      </section>
    </div>
  </main>
</template>

<style scoped>
.reader { display: flex; flex-direction: column; height: 100vh; }
.reader__bar { display: flex; align-items: center; gap: 14px; padding: 12px 18px; border-bottom: 1px solid var(--border); background: var(--surface); }
.reader__title { font-size: 20px; margin: 0; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.reader__pager { display: flex; align-items: center; gap: 10px; color: var(--muted); font-size: 13px; }
.reader__grid { flex: 1; display: grid; grid-template-columns: 1.4fr 1fr; min-height: 0; }
.reader__doc { border-right: 1px solid var(--border); background: var(--surface-sunken); }
.reader__frame { width: 100%; height: 100%; border: none; background: var(--warm-ivory); }
.reader__text { padding: 24px; max-width: 72ch; margin: 0 auto; line-height: 1.7; font-family: var(--font-display); font-size: 18px; white-space: pre-wrap; }
.reader__external { display: block; padding: 24px; }
.reader__side { padding: 18px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; }
.reader__side h2 { font-size: 18px; margin: 0; }
.reader__search { padding: 8px 11px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface); width: 100%; }
.passage { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 11px; }
.passage p { margin: 6px 0 8px; font-size: 14px; line-height: 1.55; white-space: pre-wrap; }
.passage__meta { font-size: 11px; color: var(--muted); }
.muted { color: var(--muted); } .pad { padding: 24px; }
.error-box { background: rgba(181,83,60,0.1); border: 1px solid rgba(181,83,60,0.3); color: var(--danger); border-radius: var(--radius-sm); }
@media (max-width: 760px) { .reader__grid { grid-template-columns: 1fr; grid-template-rows: 1fr 1fr; } .reader__doc { border-right: none; border-bottom: 1px solid var(--border); } }
</style>
