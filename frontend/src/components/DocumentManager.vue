<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useSourcesStore } from "@/stores/sources";
import AddSourcesDialog from "@/components/AddSourcesDialog.vue";

const sources = useSourcesStore();
const router = useRouter();
const showAdd = ref(false);
const uploading = ref(false);
const fileInput = ref<HTMLInputElement | null>(null);
const dragOver = ref(false);
const localError = ref<string | null>(null);

async function onFiles(ev: Event) {
  const input = ev.target as HTMLInputElement;
  if (input.files?.length) await doUpload(Array.from(input.files));
  input.value = "";
}
async function onDrop(ev: DragEvent) {
  dragOver.value = false;
  const files = Array.from(ev.dataTransfer?.files ?? []).filter((f) => f.name.toLowerCase().endsWith(".pdf"));
  if (files.length) await doUpload(files);
}
async function doUpload(files: File[]) {
  uploading.value = true; localError.value = null;
  try { await sources.uploadPdfs(files); }
  catch (e) { localError.value = (e as Error).message; }
  finally { uploading.value = false; }
}

function statusClass(s: string) { return `status status--${s.toLowerCase()}`; }
function fmtSize(n: number | null) { if (n == null) return "—"; if (n < 1024) return `${n} B`; if (n < 1048576) return `${(n/1024).toFixed(1)} KB`; return `${(n/1048576).toFixed(1)} MB`; }
function fmtDate(d: string) { return new Date(d).toLocaleDateString(undefined, { month: "short", day: "numeric" }); }

async function remove(id: string, name: string) {
  if (window.confirm(`Remove source "${name}"? This deletes its indexed content.`)) await sources.remove(id);
}
function openSource(id: string) { router.push({ name: "reader", params: { id: sources.notebookId, sourceId: id } }); }
</script>

<template>
  <div class="dm">
    <div class="dm__head">
      <h3 class="dm__title">Sources</h3>
      <button class="btn btn--accent btn--sm" @click="showAdd = true">+ Add sources</button>
    </div>

    <!-- retrieval mode -->
    <div class="dm__mode" role="group" aria-label="Source selection mode">
      <button class="seg" :class="{ 'seg--on': sources.mode==='ALL' }" @click="sources.setMode('ALL')">All sources</button>
      <button class="seg" :class="{ 'seg--on': sources.mode==='SELECTED' }" @click="sources.setMode('SELECTED')">Selected</button>
    </div>
    <p v-if="sources.mode==='SELECTED'" class="dm__hint">
      {{ sources.effectiveSelectedIds.length }} selected · only these sources are used for chat.
    </p>

    <input v-model="sources.search" type="search" class="dm__search" placeholder="Search sources…" aria-label="Search sources" />

    <!-- quick upload -->
    <div
      class="dropzone"
      :class="{ 'dropzone--over': dragOver }"
      @click="fileInput?.click()"
      @dragover.prevent="dragOver = true"
      @dragleave.prevent="dragOver = false"
      @drop.prevent="onDrop"
    >
      <span v-if="uploading" class="spinner" />
      <span>{{ uploading ? "Processing…" : "Drop PDFs or click to upload" }}</span>
      <input ref="fileInput" type="file" accept="application/pdf,.pdf" multiple hidden @change="onFiles" />
    </div>
    <p v-if="localError || sources.error" class="error-box" role="alert">{{ localError || sources.error }}</p>

    <!-- source list -->
    <div class="dm__list">
      <p v-if="sources.loading" class="muted">Loading sources…</p>
      <p v-else-if="!sources.filtered.length" class="muted empty">No sources yet. Add a PDF, paste text, or add a note.</p>

      <article v-for="s in sources.filtered" :key="s.id" class="src" :class="{ 'src--selected': sources.selectedIds.includes(s.id) }">
        <div class="src__row">
          <label v-if="s.status==='COMPLETED'" class="check" :title="'Use in chat'">
            <input type="checkbox" :checked="sources.selectedIds.includes(s.id)" @change="sources.toggle(s.id)" :aria-label="`Select ${s.filename}`" />
          </label>
          <span v-else class="check check--off" aria-hidden="true" />
          <button class="src__name" @click="openSource(s.id)" :title="s.filename">{{ s.filename }}</button>
        </div>
        <div class="src__meta">
          <span class="src__type">{{ s.source_type }}</span>
          <span :class="statusClass(s.status)">{{ s.status }}</span>
        </div>
        <div class="src__meta src__meta--sub">
          <span>{{ fmtDate(s.created_at) }}</span><span aria-hidden="true">·</span><span>{{ fmtSize(s.file_size) }}</span>
          <span v-if="s.page_count != null" aria-hidden="true">·</span><span v-if="s.page_count != null">{{ s.page_count }} pp</span>
          <span aria-hidden="true">·</span><span>{{ s.chunk_count }} chunks</span>
        </div>
        <p v-if="s.processing_error" class="error-box" role="alert">{{ s.processing_error }}</p>
        <div class="src__actions">
          <button class="btn btn--ghost btn--sm" @click="openSource(s.id)">Open</button>
          <button class="btn btn--ghost btn--sm btn--danger" @click="remove(s.id, s.filename)">Remove</button>
        </div>
      </article>
    </div>

    <AddSourcesDialog v-if="showAdd" @close="showAdd = false" />
  </div>
</template>

<style scoped>
.dm { display: flex; flex-direction: column; gap: 10px; padding: 14px; overflow-y: auto; height: 100%; }
.dm__head { display: flex; align-items: center; justify-content: space-between; }
.dm__title { font-family: var(--font-display); font-size: 20px; margin: 0; }
.dm__mode { display: flex; gap: 4px; background: var(--surface-sunken); padding: 3px; border-radius: var(--radius); }
.seg { flex: 1; padding: 7px; border: none; background: transparent; border-radius: var(--radius-sm); cursor: pointer; font-family: var(--font-ui); font-size: 12.5px; color: var(--ink-soft); transition: var(--dur); }
.seg--on { background: var(--surface); color: var(--espresso); box-shadow: var(--shadow-sm); }
.dm__hint { font-size: 12px; color: var(--muted); margin: 0; }
.dm__search { padding: 8px 11px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); font-family: var(--font-ui); width: 100%; }
.dropzone { border: 1.5px dashed var(--border-strong); border-radius: var(--radius); padding: 16px; text-align: center; cursor: pointer; color: var(--muted); font-size: 13px; background: var(--surface-2); transition: var(--dur); display: flex; align-items: center; justify-content: center; gap: 8px; }
.dropzone:hover, .dropzone--over { border-color: var(--soft-olive); background: rgba(133,141,104,0.08); color: var(--espresso); }
.dm__list { display: flex; flex-direction: column; gap: 10px; }
.src { background: var(--surface-2); border: 1px solid var(--border); border-radius: var(--radius); padding: 11px; transition: border-color var(--dur); }
.src--selected { border-color: var(--soft-olive); box-shadow: 0 0 0 1px rgba(133,141,104,0.3); }
.src__row { display: flex; align-items: center; gap: 8px; }
.src__name { background: none; border: none; padding: 0; text-align: left; font-family: var(--font-display); font-size: 16px; color: var(--espresso); cursor: pointer; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.src__name:hover { text-decoration: underline; }
.src__meta { display: flex; gap: 7px; align-items: center; font-size: 11.5px; color: var(--muted); margin-top: 5px; flex-wrap: wrap; }
.src__meta--sub { margin-top: 3px; }
.src__type { text-transform: uppercase; letter-spacing: 0.05em; font-size: 10px; }
.src__actions { display: flex; gap: 6px; margin-top: 8px; }
.check { display: inline-flex; } .check--off { width: 16px; }
.status { padding: 1px 7px; border-radius: 999px; font-size: 10px; font-weight: 600; letter-spacing: 0.03em; }
.status--completed { background: rgba(111,138,100,0.18); color: var(--success); }
.status--processing, .status--uploaded { background: rgba(196,166,106,0.22); color: #8a6d2f; }
.status--failed { background: rgba(181,83,60,0.16); color: var(--danger); }
.muted { color: var(--muted); } .empty { font-size: 13px; padding: 8px 4px; }
.error-box { background: rgba(181,83,60,0.1); border: 1px solid rgba(181,83,60,0.3); color: var(--danger); padding: 8px 10px; border-radius: var(--radius-sm); font-size: 12px; }
</style>
