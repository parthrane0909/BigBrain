<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "@/services/api";
import { useFoldersStore } from "@/stores/folders";
import type { Folder, Notebook } from "@/types";

const props = defineProps<{ id: string }>();
const router = useRouter();
const folders = useFoldersStore();

const folder = ref<Folder | null>(null);
const items = ref<Notebook[]>([]);
const loading = ref(true);
const error = ref<string | null>(null);

const showAdd = ref(false);
const available = ref<Notebook[]>([]);
const selected = ref<Set<string>>(new Set());
const search = ref("");
const allFolders = computed(() => folders.folders);

async function load() {
  loading.value = true; error.value = null;
  try {
    folder.value = (await api.listFolders()).find((f) => f.id === props.id) ?? null;
    const res = await api.queryNotebooks({ folder_id: props.id, page_size: 100 });
    items.value = res.items;
  } catch (e) { error.value = (e as Error).message; }
  finally { loading.value = false; }
}

onMounted(async () => { await folders.load(); await load(); });

async function openAdd() {
  showAdd.value = true; selected.value = new Set();
  const res = await api.queryNotebooks({ page_size: 100 });
  available.value = res.items;
}

const filteredAvailable = computed(() => {
  const q = search.value.trim().toLowerCase();
  return available.value.filter((n) => n.name.toLowerCase().includes(q) || (n.description ?? "").toLowerCase().includes(q));
});

function toggle(id: string) { const s = new Set(selected.value); s.has(id) ? s.delete(id) : s.add(id); selected.value = s; }

async function confirmAdd() {
  for (const id of selected.value) {
    // moving from another folder removes duplication automatically; notebook already in this folder is a no-op
    if (items.value.some((n) => n.id === id)) continue;
    await api.moveNotebookFolder(id, props.id);
  }
  showAdd.value = false; await load(); await folders.load();
}

async function removeNotebook(nb: Notebook) { await api.moveNotebookFolder(nb.id, null); await load(); await folders.load(); }

function folderNameOf(nb: Notebook, excludeCurrent: boolean) {
  if (nb.folder_id === props.id) return "in this folder";
  return nb.folder_name ?? "No folder";
}

function fmt(d: string) { return new Date(d).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }); }
</script>

<template>
  <main class="folder-page">
    <header class="folder-head">
      <button class="btn btn--ghost btn--sm" @click="router.push({ name: 'library' })">← My Library</button>
      <h1 class="folder-title">{{ folder?.name ?? "Folder" }}</h1>
      <span class="folder-count">{{ items.length }} notebook{{ items.length===1?'':'s' }}</span>
    </header>

    <div v-if="loading" class="state">Loading…</div>
    <div v-else-if="error" class="state state--error" role="alert">{{ error }}</div>

    <template v-else>
      <div class="toolbar"><button class="btn btn--primary" @click="openAdd">+ Add Notebook</button></div>

      <div v-if="!items.length" class="state">
        <p>This folder is empty.</p>
        <button class="btn btn--accent" @click="openAdd">Add Notebook</button>
      </div>

      <table v-else class="table">
        <thead><tr><th>Notebook</th><th>Documents</th><th>Created</th><th>Last Modified</th><th class="c-actions">Actions</th></tr></thead>
        <tbody>
          <tr v-for="nb in items" :key="nb.id" class="row" @click="router.push({ name: 'notebook', params: { id: nb.id } })">
            <td><div class="nb-name">{{ nb.name }}</div><div v-if="nb.description" class="nb-desc">{{ nb.description }}</div></td>
            <td>{{ nb.source_count }}</td>
            <td>{{ fmt(nb.created_at) }}</td>
            <td>{{ fmt(nb.updated_at) }}</td>
            <td class="c-actions" @click.stop><button class="btn btn--ghost btn--sm" @click="removeNotebook(nb)">Remove from folder</button></td>
          </tr>
        </tbody>
      </table>
    </template>

    <!-- Add Notebook modal -->
    <div v-if="showAdd" class="backdrop" @click.self="showAdd=false">
      <div class="modal" role="dialog" aria-modal="true" aria-labelledby="add-nb">
        <h3 id="add-nb">Add notebooks to {{ folder?.name }}</h3>
        <input v-model="search" type="search" class="modal__search" placeholder="Search notebooks…" aria-label="Search notebooks" />
        <ul class="modal__list">
          <li v-for="nb in filteredAvailable" :key="nb.id">
            <label class="pick" :class="{ 'pick--on': selected.has(nb.id), 'pick--in': nb.folder_id===id }">
              <input type="checkbox" :checked="selected.has(nb.id)" @change="toggle(nb.id)" />
              <span class="pick__name">{{ nb.name }}</span>
              <span class="pick__meta">{{ nb.folder_id===id ? 'in this folder' : (nb.folder_name ? `in ${nb.folder_name}` : 'No folder') }}</span>
            </label>
          </li>
          <li v-if="!filteredAvailable.length" class="muted">No notebooks.</li>
        </ul>
        <div class="modal__actions">
          <button class="btn btn--ghost" @click="showAdd=false">Cancel</button>
          <button class="btn btn--primary" :disabled="!selected.size" @click="confirmAdd">Add ({{ selected.size }})</button>
        </div>
      </div>
    </div>
  </main>
</template>

<style scoped>
.folder-page { max-width: 1100px; margin: 0 auto; padding: 30px 28px 60px; }
.folder-head { display: flex; align-items: center; gap: 14px; margin-bottom: 18px; }
.folder-title { font-size: 28px; margin: 0; } .folder-count { color: var(--muted); font-size: 14px; }
.toolbar { margin-bottom: 14px; }
.table { width: 100%; border-collapse: collapse; font-size: 14px; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); overflow: hidden; }
.table th { text-align: left; padding: 12px 14px; border-bottom: 1px solid var(--border-strong); font-size: 11px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); background: var(--surface-2); }
.table td { padding: 13px 14px; border-bottom: 1px solid var(--border); }
.row { cursor: pointer; } .row:hover { background: rgba(51,45,39,0.04); }
.nb-name { font-family: var(--font-display); font-size: 17px; color: var(--espresso); } .nb-desc { color: var(--muted); font-size: 12.5px; }
.c-actions { text-align: right; }
.state { padding: 40px; text-align: center; color: var(--muted); display: grid; gap: 12px; justify-items: center; } .state--error { color: var(--danger); }
.backdrop { position: fixed; inset: 0; background: rgba(51,45,39,0.32); display: grid; place-items: center; z-index: 70; padding: 20px; }
.modal { background: var(--surface); border-radius: var(--radius-lg); box-shadow: var(--shadow-lg); padding: 22px; width: min(480px,100%); max-height: 82vh; display: flex; flex-direction: column; gap: 12px; }
.modal h3 { margin: 0; font-size: 20px; }
.modal__search { padding: 9px 11px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); }
.modal__list { list-style: none; margin: 0; padding: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 5px; }
.pick { display: flex; align-items: center; gap: 10px; padding: 9px 11px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--surface-2); cursor: pointer; }
.pick--on { border-color: var(--soft-olive); background: rgba(133,141,104,0.1); } .pick--in { opacity: .7; }
.pick__name { flex: 1; } .pick__meta { font-size: 11px; color: var(--muted); }
.modal__actions { display: flex; justify-content: flex-end; gap: 8px; } .muted { color: var(--muted); padding: 8px; }
</style>
