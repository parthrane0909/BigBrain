<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { api } from "@/services/api";
import type { Note } from "@/types";

const props = defineProps<{ notebookId: string }>();
const notes = ref<Note[]>([]);
const loading = ref(true);
const search = ref("");
const active = ref<Note | null>(null);
const titleDraft = ref("");
const contentDraft = ref("");
let saveTimer: number | undefined;
const saving = ref(false);

onMounted(load);
watch(() => props.notebookId, load);

async function load() {
  loading.value = true;
  try { notes.value = await api.listNotes(props.notebookId); } catch { notes.value = []; }
  finally { loading.value = false; }
}

async function runSearch() { try { notes.value = await api.listNotes(props.notebookId, search.value); } catch { /* ignore */ } }

async function createNote() {
  const n = await api.createNote(props.notebookId, "Untitled note", "");
  notes.value.unshift(n); select(n);
}

function select(n: Note) { active.value = n; titleDraft.value = n.title; contentDraft.value = n.content; }

function scheduleSave() {
  if (!active.value) return;
  saving.value = true;
  window.clearTimeout(saveTimer);
  saveTimer = window.setTimeout(save, 600);
}

async function save() {
  if (!active.value) return;
  try {
    const updated = await api.updateNote(active.value.id, { title: titleDraft.value || "Untitled note", content: contentDraft.value });
    const i = notes.value.findIndex((n) => n.id === updated.id);
    if (i >= 0) notes.value[i] = updated;
    active.value = updated;
  } catch { /* ignore */ } finally { saving.value = false; }
}

async function remove(id: string) {
  if (!window.confirm("Delete this note?")) return;
  await api.deleteNote(id);
  notes.value = notes.value.filter((n) => n.id !== id);
  if (active.value?.id === id) active.value = null;
}

function back() { active.value = null; }
</script>

<template>
  <div class="notes">
    <div class="notes__head">
      <h3 class="notes__title">Notes</h3>
      <button class="btn btn--accent btn--sm" @click="createNote">+ New</button>
    </div>

    <!-- editor -->
    <div v-if="active" class="editor">
      <div class="editor__bar">
        <button class="btn btn--ghost btn--sm" @click="back">← Notes</button>
        <span class="editor__status">{{ saving ? "Saving…" : "Saved" }}</span>
        <button class="btn btn--ghost btn--sm btn--danger" @click="remove(active.id)">Delete</button>
      </div>
      <input v-model="titleDraft" class="editor__title" aria-label="Note title" @input="scheduleSave" />
      <textarea v-model="contentDraft" class="editor__body" aria-label="Note content" placeholder="Write your note…" @input="scheduleSave" />
      <p class="hint">Notes are stored separately and are not added to RAG sources.</p>
    </div>

    <!-- list -->
    <template v-else>
      <input v-model="search" class="notes__search" type="search" placeholder="Search notes…" @input="runSearch" />
      <p v-if="loading" class="muted">Loading…</p>
      <p v-else-if="!notes.length" class="muted empty">No notes yet. Create a note or save an AI answer.</p>
      <ul class="notes__list">
        <li v-for="n in notes" :key="n.id">
          <button class="note" @click="select(n)">
            <span class="note__title">{{ n.title }}</span>
            <span class="note__preview">{{ n.content.slice(0, 90) }}</span>
          </button>
        </li>
      </ul>
    </template>
  </div>
</template>

<style scoped>
.notes { display: flex; flex-direction: column; gap: 10px; padding: 14px; overflow-y: auto; height: 100%; }
.notes__head { display: flex; align-items: center; justify-content: space-between; }
.notes__title { font-family: var(--font-display); font-size: 20px; margin: 0; }
.notes__search { padding: 8px 11px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); width: 100%; }
.notes__list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.note { width: 100%; text-align: left; background: var(--surface-2); border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 10px; cursor: pointer; display: flex; flex-direction: column; gap: 3px; transition: var(--dur); }
.note:hover { transform: translateY(-1px); border-color: var(--border-strong); }
.note__title { font-family: var(--font-display); font-size: 16px; color: var(--espresso); }
.note__preview { font-size: 12px; color: var(--muted); max-height: 34px; overflow: hidden; }
.editor { display: flex; flex-direction: column; gap: 8px; height: 100%; }
.editor__bar { display: flex; align-items: center; gap: 8px; justify-content: space-between; }
.editor__status { font-size: 11px; color: var(--muted); }
.editor__title { font-family: var(--font-display); font-size: 19px; padding: 8px 10px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); }
.editor__body { flex: 1; min-height: 200px; resize: none; padding: 10px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); font-family: var(--font-ui); line-height: 1.55; }
.hint { font-size: 11px; color: var(--muted); }
.muted { color: var(--muted); } .empty { font-size: 13px; }
</style>
