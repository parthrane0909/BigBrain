<script setup lang="ts">
import { ref } from "vue";
import { useSourcesStore } from "@/stores/sources";
import { api } from "@/services/api";

const emit = defineEmits<{ (e: "close"): void }>();
const sources = useSourcesStore();

type Tab = "upload" | "web" | "url" | "text" | "note";
const tab = ref<Tab>("upload");

const textTitle = ref("");
const textContent = ref("");
const noteTitle = ref("Untitled note");
const noteContent = ref("");
const url = ref("");
const urlTitle = ref("");
const webQuery = ref("");
const webResults = ref<{ title: string; url: string; description: string }[]>([]);
const webSelected = ref<Set<string>>(new Set());
const busy = ref(false);
const err = ref<string | null>(null);

async function submitText(isNote: boolean) {
  busy.value = true; err.value = null;
  try {
    if (isNote) await sources.addText(noteTitle.value || "Untitled note", noteContent.value, "NOTE");
    else await sources.addText(textTitle.value || "Pasted text", textContent.value, "TEXT");
    close();
  } catch (e) { err.value = (e as Error).message; } finally { busy.value = false; }
}

async function submitUrl() {
  busy.value = true; err.value = null;
  try { await sources.addUrl(url.value, urlTitle.value || undefined); close(); }
  catch (e) { err.value = (e as Error).message; } finally { busy.value = false; }
}

async function runWebSearch() {
  busy.value = true; err.value = null; webResults.value = [];
  try { webResults.value = await api.webSearch(sources.notebookId ?? "", webQuery.value); }
  catch (e) { err.value = (e as Error).message; } finally { busy.value = false; }
}

async function importSelected() {
  busy.value = true; err.value = null;
  try {
    for (const r of webResults.value) if (webSelected.value.has(r.url)) await sources.addUrl(r.url, r.title);
    close();
  } catch (e) { err.value = (e as Error).message; } finally { busy.value = false; }
}

function toggleWeb(u: string) { const s = new Set(webSelected.value); s.has(u) ? s.delete(u) : s.add(u); webSelected.value = s; }
function close() { emit("close"); }
</script>

<template>
  <div class="backdrop" @click.self="close">
    <div class="modal" role="dialog" aria-modal="true" aria-labelledby="add-title">
      <div class="modal__head">
        <h3 id="add-title">Add sources</h3>
        <button class="btn btn--ghost btn--sm" @click="close" aria-label="Close">✕</button>
      </div>

      <nav class="tabs" aria-label="Source type">
        <button class="tab" :class="{ 'tab--on': tab==='upload' }" @click="tab='upload'">Upload</button>
        <button class="tab" :class="{ 'tab--on': tab==='web' }" @click="tab='web'">Web search</button>
        <button class="tab" :class="{ 'tab--on': tab==='url' }" @click="tab='url'">Website URL</button>
        <button class="tab" :class="{ 'tab--on': tab==='text' }" @click="tab='text'">Paste text</button>
        <button class="tab" :class="{ 'tab--on': tab==='note' }" @click="tab='note'">Create note</button>
      </nav>

      <div class="modal__body">
        <!-- Upload -->
        <section v-if="tab==='upload'">
          <p class="muted">Upload one or more PDF files. Each PDF is processed with Docling, chunked, embedded, and added to this notebook.</p>
          <label class="field">
            <span>PDF files</span>
            <input type="file" accept="application/pdf,.pdf" multiple @change="(e)=>{ const f=(e.target as HTMLInputElement).files; if(f?.length) { busy=true; sources.uploadPdfs(Array.from(f)).finally(()=>{busy=false; close();}); } }" />
          </label>
          <p class="muted small">Max size configurable on the server. Only valid PDFs are accepted.</p>
        </section>

        <!-- Web search -->
        <section v-if="tab==='web'">
          <div class="row">
            <input v-model="webQuery" class="grow" placeholder="Search the web…" @keyup.enter="runWebSearch" />
            <button class="btn btn--sm" :disabled="busy" @click="runWebSearch">Search</button>
          </div>
          <p v-if="err" class="error-box" role="alert">{{ err }}</p>
          <ul class="results">
            <li v-for="r in webResults" :key="r.url">
              <label><input type="checkbox" :checked="webSelected.has(r.url)" @change="toggleWeb(r.url)" /> <strong>{{ r.title }}</strong></label>
              <a :href="r.url" target="_blank" rel="noopener">{{ r.url }}</a>
              <p class="muted small">{{ r.description }}</p>
            </li>
          </ul>
          <button v-if="webResults.length" class="btn btn--accent" :disabled="!webSelected.size || busy" @click="importSelected">Import selected</button>
        </section>

        <!-- Website URL -->
        <section v-if="tab==='url'">
          <label class="field"><span>Website URL</span><input v-model="url" placeholder="https://…" /></label>
          <label class="field"><span>Title <em>(optional)</em></span><input v-model="urlTitle" /></label>
          <p v-if="err" class="error-box" role="alert">{{ err }}</p>
          <button class="btn btn--accent" :disabled="busy || !url" @click="submitUrl"><span v-if="busy" class="spinner" /> Add website</button>
        </section>

        <!-- Paste text -->
        <section v-if="tab==='text'">
          <label class="field"><span>Title</span><input v-model="textTitle" placeholder="Pasted text" /></label>
          <label class="field"><span>Content</span><textarea v-model="textContent" rows="8" placeholder="Paste text to add as a source…" /></label>
          <p v-if="err" class="error-box" role="alert">{{ err }}</p>
          <button class="btn btn--accent" :disabled="busy || !textContent.trim()" @click="submitText(false)"><span v-if="busy" class="spinner" /> Add text</button>
        </section>

        <!-- Create note as source -->
        <section v-if="tab==='note'">
          <label class="field"><span>Note title</span><input v-model="noteTitle" /></label>
          <label class="field"><span>Note content</span><textarea v-model="noteContent" rows="8" /></label>
          <p v-if="err" class="error-box" role="alert">{{ err }}</p>
          <button class="btn btn--accent" :disabled="busy || !noteContent.trim()" @click="submitText(true)"><span v-if="busy" class="spinner" /> Create note source</button>
        </section>
      </div>
    </div>
  </div>
</template>

<style scoped>
.backdrop { position: fixed; inset: 0; background: rgba(51,45,39,0.32); display: grid; place-items: center; z-index: 60; padding: 20px; }
.modal { background: var(--surface); border-radius: var(--radius-lg); box-shadow: var(--shadow-lg); width: min(560px, 100%); max-height: 86vh; display: flex; flex-direction: column; border: 1px solid var(--border); }
.modal__head { display: flex; align-items: center; justify-content: space-between; padding: 18px 20px; border-bottom: 1px solid var(--border); }
.modal__head h3 { margin: 0; font-size: 22px; }
.modal__body { padding: 18px 20px; overflow-y: auto; }
.tabs { display: flex; gap: 4px; padding: 8px 14px; border-bottom: 1px solid var(--border); flex-wrap: wrap; }
.tab { padding: 7px 11px; border: none; background: transparent; border-radius: var(--radius-sm); cursor: pointer; font-family: var(--font-ui); font-size: 13px; color: var(--ink-soft); }
.tab--on { background: var(--surface-sunken); color: var(--espresso); }
.field { display: grid; gap: 6px; margin-bottom: 12px; font-size: 13px; color: var(--ink-soft); }
.field input, .field textarea { padding: 9px 11px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); font-family: var(--font-ui); color: var(--ink); }
.field em { color: var(--muted); font-style: normal; }
.row { display: flex; gap: 8px; } .grow { flex: 1; padding: 9px 11px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); }
.results { list-style: none; padding: 0; margin: 14px 0; display: grid; gap: 10px; }
.results li { border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 10px; }
.results a { display: block; font-size: 12px; word-break: break-all; }
.muted { color: var(--muted); } .small { font-size: 12px; }
.error-box { background: rgba(181,83,60,0.1); border: 1px solid rgba(181,83,60,0.3); color: var(--danger); padding: 8px 10px; border-radius: var(--radius-sm); font-size: 12px; }
</style>
