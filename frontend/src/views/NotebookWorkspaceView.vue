<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "@/services/api";
import { useNotebooksStore } from "@/stores/notebooks";
import { useSourcesStore } from "@/stores/sources";
import type { Notebook } from "@/types";
import DocumentManager from "@/components/DocumentManager.vue";
import ChatInterface from "@/components/ChatInterface.vue";
import NotesPanel from "@/components/NotesPanel.vue";
import FolderPicker from "@/components/FolderPicker.vue";
import { useFoldersStore } from "@/stores/folders";
import StudioPanel from "@/components/StudioPanel.vue";

const props = defineProps<{ id: string }>();
const router = useRouter();
const notebooks = useNotebooksStore();
const folders = useFoldersStore();
const sources = useSourcesStore();

const notebook = ref<Notebook | null>(null);
const loading = ref(true);
const error = ref<string | null>(null);
const showStudio = ref(false);
const tab = ref<"sources" | "chat" | "notes">("chat");
const editingTitle = ref(false);
const titleDraft = ref("");

onMounted(async () => {
  await folders.load();
  try {
    notebook.value = await api.getNotebook(props.id);
    await sources.load(props.id);
  } catch (e) { error.value = (e as Error).message; }
  finally { loading.value = false; }
});

async function rename() {
  if (!notebook.value) return;
  const name = titleDraft.value.trim();
  editingTitle.value = false;
  if (!name || name === notebook.value.name) return;
  notebook.value = await api.updateNotebook(props.id, { name });
  notebooks.rename(props.id, name).catch(() => {});
}

function startEdit() { titleDraft.value = notebook.value?.name ?? ""; editingTitle.value = true; }

const showFolderPicker = ref(false);
async function assignFolder(folderId: string | null) {
  showFolderPicker.value = false;
  if (!notebook.value) return;
  const updated = await api.moveNotebookFolder(notebook.value.id, folderId);
  notebook.value = updated;
  await folders.load();
  notebooks.fetchAll().catch(() => {});
}
</script>

<template>
  <main class="workspace">
    <header class="ws-topbar">
      <button class="btn btn--ghost btn--sm" @click="router.push({ name: 'library' })">← My Library</button>
      <div class="ws-title">
        <h1 v-if="!editingTitle" class="ws-title__text" @dblclick="startEdit">{{ notebook?.name ?? "…" }}</h1>
        <input v-else v-model="titleDraft" class="ws-title__input" aria-label="Notebook title" @keyup.enter="rename" @blur="rename" />
        <p v-if="notebook?.description" class="ws-title__desc">{{ notebook.description }}</p>
      </div>
      <button class="btn btn--ghost btn--sm" @click="startEdit">Rename</button>
    </header>

    <!-- folder assignment -->
    <div class="folder-bar">
      <span class="folder-bar__label">Folder: <strong>{{ notebook?.folder_name ?? "No folder" }}</strong></span>
      <button class="btn btn--sm" @click="showFolderPicker=true">{{ notebook?.folder_id ? "Move to folder" : "Add to folder" }}</button>
      <button v-if="notebook?.folder_name" class="btn btn--ghost btn--sm" @click="router.push({ name: 'folder', params: { id: notebook?.folder_id } })">Open folder</button>
    </div>

    <FolderPicker
      v-if="showFolderPicker"
      :folders="folders.folders"
      :current-folder-id="notebook?.folder_id ?? null"
      title="Add to folder"
      @cancel="showFolderPicker=false"
      @confirm="assignFolder"
    />

    <!-- Mobile tabs -->
    <nav class="mobile-tabs" aria-label="Panels">
      <button class="btn btn--sm" :class="{ 'btn--subtle': tab==='sources' }" @click="tab='sources'">Sources</button>
      <button class="btn btn--sm" :class="{ 'btn--subtle': tab==='chat' }" @click="tab='chat'">Chat</button>
      <button class="btn btn--sm" :class="{ 'btn--subtle': tab==='notes' }" @click="tab='notes'">Notes</button>
    </nav>

    <div v-if="loading" class="loading">Loading notebook…</div>
    <div v-else-if="error" class="error-box" role="alert">{{ error }}</div>

    <div v-else class="ws-grid" :class="{ 'ws-grid--studio': showStudio }">
      <section class="panel panel--sources" :class="{ 'panel--active': tab==='sources' }" aria-label="Sources">
        <DocumentManager />
      </section>

      <section class="panel panel--center" :class="{ 'panel--active': tab==='chat' }" aria-label="Research assistant">
        <ChatInterface :notebook-id="id" />
      </section>

      <aside class="panel panel--studio" :class="{ 'panel--active': tab==='notes' }" aria-label="Notes and studio">
        <div class="studio-toggle">
          <button class="btn btn--sm" :class="{ 'btn--subtle': !showStudio }" @click="showStudio = false">Notes</button>
          <button class="btn btn--sm" :class="{ 'btn--subtle': showStudio }" @click="showStudio = true">Studio</button>
        </div>
        <NotesPanel v-if="!showStudio" :notebook-id="id" />
        <StudioPanel v-else />
      </aside>
    </div>
  </main>
</template>

<style scoped>
.workspace { display: flex; flex-direction: column; height: 100vh; padding: 0; }
.ws-topbar { display: flex; align-items: center; gap: 14px; padding: 12px 18px; border-bottom: 1px solid var(--border); background: var(--surface); }
.ws-title { flex: 1; min-width: 0; }
.ws-title__text { font-size: 22px; margin: 0; cursor: text; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ws-title__input { font-family: var(--font-display); font-size: 22px; padding: 4px 8px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); width: 100%; max-width: 420px; }
.ws-title__desc { margin: 2px 0 0; color: var(--muted); font-size: 13px; }
.mobile-tabs { display: none; }
.folder-bar { display: flex; align-items: center; gap: 12px; padding: 8px 18px; border-bottom: 1px solid var(--border); background: var(--surface-2); font-size: 13px; }
.folder-bar__label { color: var(--muted); }
.ws-grid { flex: 1; display: grid; grid-template-columns: var(--sources-w) 1fr var(--studio-w); min-height: 0; }
.panel { min-height: 0; overflow: hidden; display: flex; flex-direction: column; }
.panel--sources { border-right: 1px solid var(--border); background: var(--surface); }
.panel--center { background: transparent; }
.panel--studio { border-left: 1px solid var(--border); background: var(--surface); }
.studio-toggle { display: flex; gap: 6px; padding: 10px; border-bottom: 1px solid var(--border); }
.loading, .error-box { margin: 24px; padding: 16px; border-radius: var(--radius); }
.loading { color: var(--muted); }
.error-box { background: rgba(181,83,60,0.1); border: 1px solid rgba(181,83,60,0.3); color: var(--danger); }

@media (max-width: 1080px) { .ws-grid { grid-template-columns: 260px 1fr; } .panel--studio { display: none; } .panel--studio.panel--active { display: flex; } }

@media (max-width: 760px) {
  .mobile-tabs { display: flex; gap: 6px; padding: 8px 12px; border-bottom: 1px solid var(--border); background: var(--surface); }
  .ws-grid { grid-template-columns: 1fr; }
  .panel { display: none; }
  .panel--active { display: flex; }
  .panel--sources, .panel--studio { border: none; }
}
</style>
