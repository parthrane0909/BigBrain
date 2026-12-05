<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { api } from "@/services/api";
import { useNotebooksStore } from "@/stores/notebooks";
import { useFoldersStore } from "@/stores/folders";
import type { Notebook } from "@/types";

const router = useRouter();
const notebooks = useNotebooksStore();
const folders = useFoldersStore();

type View = "all" | "favorites" | "unfiled" | string; // string => folder id
const view = ref<View>("all");
const search = ref("");
const sortBy = ref<"updated_at" | "created_at" | "name" | "source_count">("updated_at");
const sortOrder = ref<"asc" | "desc">("desc");
const page = ref(1);
const pageSize = ref(10);
const total = ref(0);
const totalPages = ref(1);
const items = ref<Notebook[]>([]);
const loading = ref(false);
const error = ref<string | null>(null);
const stats = ref({ total_notebooks: 0, total_documents: 0, total_favorites: 0, total_folders: 0 });

const showCreate = ref(false);
const newName = ref(""); const newDesc = ref(""); const creating = ref(false); const createError = ref<string | null>(null);
const showFolderCreate = ref(false); const folderName = ref("");

async function loadStats() { try { stats.value = await api.libraryStats(); } catch { /* ignore */ } }

async function reload() {
  loading.value = true; error.value = null;
  try {
    const params: Record<string, string | number | boolean | undefined> = {
      search: search.value, sort_by: sortBy.value, sort_order: sortOrder.value, page: page.value, page_size: pageSize.value,
    };
    if (view.value === "favorites") params.favorites_only = true;
    else if (view.value !== "all") params.folder_id = view.value;
    const res = await api.queryNotebooks(params);
    items.value = res.items; total.value = res.total; totalPages.value = res.total_pages;
    // never stuck on invalid page
    if (page.value > totalPages.value) { page.value = totalPages.value; await reload(); return; }
  } catch (e) { error.value = (e as Error).message; }
  finally { loading.value = false; }
}

onMounted(async () => { await folders.load(); await reload(); await loadStats(); });

// reset pagination on filter changes
watch([search, view, sortBy, sortOrder, pageSize], () => { page.value = 1; reload(); });
watch(page, reload);

function open(nb: Notebook) { router.push({ name: "notebook", params: { id: nb.id } }); }

async function toggleFav(nb: Notebook) {
  await api.toggleFavorite(nb.id); await reload(); await loadStats();
}

async function rename(nb: Notebook) {
  const name = window.prompt("Rename notebook", nb.name);
  if (name && name.trim() && name.trim() !== nb.name) { await api.updateNotebook(nb.id, { name: name.trim() }); await reload(); }
}

async function remove(nb: Notebook) {
  if (window.confirm(`Delete notebook "${nb.name}"? This removes its sources, notes and conversations. This cannot be undone.`)) {
    await api.deleteNotebook(nb.id); await reload(); await loadStats(); await folders.load();
  }
}

async function move(nb: Notebook, folderId: string | null) {
  await api.moveNotebookFolder(nb.id, folderId); await reload(); await folders.load();
}

async function createNotebook() {
  const name = newName.value.trim(); if (!name) { createError.value = "Notebook name is required."; return; }
  creating.value = true; createError.value = null;
  try { await api.createNotebook(name, newDesc.value.trim() || undefined); newName.value=""; newDesc.value=""; showCreate.value=false; await reload(); await loadStats(); }
  catch (e) { createError.value = (e as Error).message; } finally { creating.value = false; }
}

const folderSubmitting = ref(false);
const folderError = ref<string | null>(null);

async function submitFolder() {
  if (folderSubmitting.value) return;          // guard against Enter+blur double submit
  const name = folderName.value.trim();
  if (!name) { cancelFolder(); return; }       // empty/whitespace -> cancel
  folderSubmitting.value = true; folderError.value = null;
  try {
    await folders.create(name);               // duplicate/invalid handled by backend; error surfaced
    folderName.value = ""; showFolderCreate.value = false;
    await loadStats();
  } catch (e) {
    folderError.value = (e as Error).message; // keep input open on failure
  } finally { folderSubmitting.value = false; }
}

function cancelFolder() { showFolderCreate.value = false; folderName.value = ""; folderError.value = null; }

async function renameFolder(id: string) { const n = window.prompt("Rename folder"); if (n?.trim()) { await folders.rename(id, n.trim()); await reload(); } }
async function deleteFolder(id: string) {
  if (window.confirm("Delete folder? Notebooks inside will move to Unfiled (not deleted).")) { await folders.remove(id); if (view.value===id) view.value="all"; await reload(); await loadStats(); }
}

function toggleSort(field: typeof sortBy.value) {
  if (sortBy.value === field) sortOrder.value = sortOrder.value === "asc" ? "desc" : "asc";
  else { sortBy.value = field; sortOrder.value = field === "name" ? "asc" : "desc"; }
}
function sortIcon(field: string) { return sortBy.value !== field ? "↕" : sortOrder.value === "asc" ? "▲" : "▼"; }
function fmt(d: string) { return new Date(d).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }); }

const statCards = computed(() => [
  { key: "total_notebooks", label: "Total Notebooks", value: stats.value.total_notebooks, view: "all" as const, icon: "📓" },
  { key: "total_documents", label: "Total Documents", value: stats.value.total_documents, view: "all" as const, icon: "📄" },
  { key: "total_favorites", label: "Favorites", value: stats.value.total_favorites, view: "favorites" as const, icon: "★" },
  { key: "total_folders", label: "Folders", value: stats.value.total_folders, view: "all" as const, icon: "🗂" },
]);
</script>

<template>
  <main class="dash">
    <!-- Left sidebar -->
    <aside class="sidebar" aria-label="Library navigation">
      <div class="brand"><span class="brand__mark" aria-hidden="true">BigB</span><span class="brand__name">BigBrain</span></div>
      <nav class="nav">
        <button class="nav__item" :class="{ 'nav__item--on': view==='all' }" @click="view='all'">All Notebooks</button>
        <button class="nav__item" :class="{ 'nav__item--on': view==='favorites' }" @click="view='favorites'">★ Favorites</button>
        <div class="nav__group">
          <div class="nav__head">
            <span>Folders</span>
            <button class="nav__add" title="New folder" @click="showFolderCreate=true; folderName=''; folderError=null">+</button>
          </div>
          <div v-for="f in folders.folders.filter(x => x.name.toLowerCase()!=='unfiled')" :key="f.id" class="folder-row">
            <button class="nav__item nav__item--sub" :class="{ 'nav__item--on': view===f.id }" @click="router.push({ name: 'folder', params: { id: f.id } })">{{ f.name }} <span class="nav__count">{{ f.notebook_count }}</span></button>
            <button class="nav__mini" title="Rename folder" @click="renameFolder(f.id)">✎</button>
            <button class="nav__mini" title="Delete folder" @click="deleteFolder(f.id)">🗑</button>
          </div>
          <input
            v-if="showFolderCreate"
            ref="folderInput"
            v-model="folderName"
            class="folder-input"
            placeholder="Folder name"
            aria-label="Folder name"
            maxlength="255"
            @keydown.enter.prevent="submitFolder"
            @keydown.escape.prevent="cancelFolder"
            @blur="submitFolder"
          />
          <p v-if="folderError" class="folder-error" role="alert">{{ folderError }}</p>
          <p v-if="folders.error" class="folder-error" role="alert">{{ folders.error }}</p>
        </div>
      </nav>
    </aside>

    <!-- Main -->
    <section class="main">
      <header v-if="view==='all'" class="hero">
        <div class="hero__text">
          <h1>Your knowledge, connected and understood.</h1>
          <p>Organize notebooks, add sources, and research with grounded AI — your personal knowledge workspace.</p>
          <div class="hero__actions">
            <button class="btn btn--primary" @click="showCreate=true">+ Create a notebook</button>
          </div>
        </div>
        <div class="hero__aside" aria-hidden="true">
          <span class="glyph">BigB</span>
        </div>
      </header>

      <!-- hero on main All Notebooks landing only -->
      <!-- Stat cards (real values) -->
      <div class="stats">
        <button v-for="c in statCards" :key="c.key" class="stat" @click="view=c.view">
          <span class="stat__icon" aria-hidden="true">{{ c.icon }}</span>
          <span class="stat__value">{{ c.value }}</span>
          <span class="stat__label">{{ c.label }}</span>
        </button>
      </div>

      <!-- toolbar -->
      <div class="toolbar">
        <div class="toolbar__left">
          <label class="search">
            <span class="sr-only">Search notebooks</span>
            <input v-model="search" type="search" placeholder="Search notebooks…" aria-label="Search notebooks" />
          </label>
        </div>
        <div class="toolbar__right">
          <button class="btn btn--primary btn--sm" @click="showCreate=true">+ Create Notebook</button>
        </div>
      </div>

      <!-- table -->
      <div class="table-wrap">
        <div v-if="loading" class="state">Loading…</div>
        <div v-else-if="error" class="state state--error" role="alert">{{ error }}</div>
        <div v-else-if="!items.length" class="state">
          <p>{{ search ? `No notebooks match “${search}”.` : 'No notebooks here yet.' }}</p>
          <button v-if="!search" class="btn btn--accent" @click="showCreate=true">Create your first notebook</button>
        </div>

        <table v-else class="table">
          <thead>
            <tr>
              <th class="c-fav" aria-label="Favorite"></th>
              <th><button class="th" @click="toggleSort('name')">Notebook <span>{{ sortIcon('name') }}</span></button></th>
              <th class="c-folder">Folder</th>
              <th class="c-num"><button class="th" @click="toggleSort('source_count')">Documents <span>{{ sortIcon('source_count') }}</span></button></th>
              <th class="c-date"><button class="th" @click="toggleSort('created_at')">Created <span>{{ sortIcon('created_at') }}</span></button></th>
              <th class="c-date"><button class="th" @click="toggleSort('updated_at')">Last Modified <span>{{ sortIcon('updated_at') }}</span></button></th>
              <th class="c-actions">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="nb in items" :key="nb.id" class="row" @click="open(nb)">
              <td class="c-fav" @click.stop>
                <button class="star" :class="{ 'star--on': nb.is_favorite }" :title="nb.is_favorite ? 'Unfavorite' : 'Favorite'" @click="toggleFav(nb)">{{ nb.is_favorite ? '★' : '☆' }}</button>
              </td>
              <td>
                <div class="nb-name">{{ nb.name }}</div>
                <div v-if="nb.description" class="nb-desc">{{ nb.description }}</div>
              </td>
              <td class="c-folder"><span class="folder-badge">{{ nb.folder_name ?? "—" }}</span></td>
              <td class="c-num">{{ nb.source_count }}</td>
              <td class="c-date">{{ fmt(nb.created_at) }}</td>
              <td class="c-date">{{ fmt(nb.updated_at) }}</td>
              <td class="c-actions" @click.stop>
                <div class="action-group">
                  <button class="act act--open" @click="open(nb)">Open</button>
                  <button class="act act--rename" @click="rename(nb)">Rename</button>
                  <button class="act act--delete" @click="remove(nb)">Delete</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- pagination -->
      <div v-if="total" class="pager">
        <span class="pager__info">{{ total }} notebook{{ total===1?'':'s' }} · page {{ page }} of {{ totalPages }}</span>
        <div class="pager__controls">
          <select v-model.number="pageSize" aria-label="Page size">
            <option :value="10">10 / page</option><option :value="20">20 / page</option><option :value="50">50 / page</option>
          </select>
          <button class="btn btn--sm" :disabled="page<=1" @click="page--">‹ Prev</button>
          <button class="btn btn--sm" :disabled="page>=totalPages" @click="page++">Next ›</button>
        </div>
      </div>
    </section>

    <!-- Create dialog -->
    <div v-if="showCreate" class="modal-backdrop" @click.self="showCreate=false">
      <div class="modal" role="dialog" aria-modal="true" aria-labelledby="create-title">
        <h3 id="create-title">Create notebook</h3>
        <label class="field"><span>Name</span><input v-model="newName" type="text" placeholder="e.g. Machine Learning" autofocus @keyup.enter="createNotebook" /></label>
        <label class="field"><span>Description <em>(optional)</em></span><textarea v-model="newDesc" rows="3" /></label>
        <p v-if="createError" class="state state--error" role="alert">{{ createError }}</p>
        <div class="modal__actions">
          <button class="btn btn--ghost" @click="showCreate=false">Cancel</button>
          <button class="btn btn--primary" :disabled="creating" @click="createNotebook"><span v-if="creating" class="spinner" /> Create</button>
        </div>
      </div>
    </div>
  </main>
</template>

<style scoped>
.dash { display: grid; grid-template-columns: 248px 1fr; min-height: 100vh; }
.sidebar { border-right: 1px solid var(--border); background: var(--surface); padding: 22px 16px; display: flex; flex-direction: column; gap: 18px; }
.brand { display: flex; align-items: center; gap: 10px; }
.brand__mark { width: 38px; height: 38px; border-radius: 10px; background: var(--espresso); color: var(--warm-ivory); display: grid; place-items: center; font-family: var(--font-display); font-weight: 700; }
.brand__name { font-family: var(--font-display); font-size: 19px; font-weight: 600; color: var(--espresso); }
.nav { display: flex; flex-direction: column; gap: 4px; }
.nav__item { text-align: left; padding: 9px 12px; border: none; background: transparent; border-radius: var(--radius-sm); cursor: pointer; font-family: var(--font-ui); font-size: 14px; color: var(--ink-soft); transition: var(--dur); display: flex; align-items: center; justify-content: space-between; gap: 6px; }
.nav__item:hover { background: rgba(51,45,39,0.06); }
.nav__item--on { background: var(--surface-sunken); color: var(--espresso); font-weight: 600; }
.nav__item--sub { padding-left: 22px; font-size: 13.5px; }
.nav__group { margin-top: 8px; }
.nav__head { display: flex; align-items: center; justify-content: space-between; padding: 6px 12px; font-size: 11px; text-transform: uppercase; letter-spacing: 0.07em; color: var(--muted); }
.nav__add { border: none; background: transparent; cursor: pointer; color: var(--muted); font-size: 16px; }
.nav__count { font-size: 11px; color: var(--muted); }
.nav__mini { border: none; background: transparent; cursor: pointer; color: var(--muted); padding: 2px; }
.folder-row { display: flex; align-items: center; }
.folder-row .nav__item { flex: 1; }
.folder-input { margin: 6px 12px; padding: 7px 9px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); width: calc(100% - 24px); }
.folder-error { color: var(--danger); font-size: 12px; padding: 4px 12px; }

.main { padding: 30px 34px 60px; min-width: 0; }
.hero { display: flex; justify-content: space-between; gap: 24px; align-items: center; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 30px 32px; box-shadow: var(--shadow-sm); margin-bottom: 22px; }
.hero h1 { font-size: 34px; margin: 0 0 10px; }
.hero p { color: var(--muted); margin: 0 0 16px; max-width: 46ch; }
.hero__actions { display: flex; gap: 10px; flex-wrap: wrap; }
.hero__aside .glyph { width: 92px; height: 92px; border-radius: 24px; background: var(--soft-sand); color: var(--soft-olive); display: grid; place-items: center; font-family: var(--font-display); font-size: 34px; font-weight: 700; }

.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 22px; }
.stat { text-align: left; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 16px 18px; cursor: pointer; transition: var(--dur); display: flex; flex-direction: column; gap: 2px; }
.stat:hover { transform: translateY(-2px); box-shadow: var(--shadow); }
.stat__icon { font-size: 16px; color: var(--soft-olive); }
.stat__value { font-family: var(--font-display); font-size: 28px; font-weight: 600; color: var(--espresso); }
.stat__label { font-size: 12px; color: var(--muted); }

.toolbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; flex-wrap: wrap; }
.search input { width: min(320px, 70vw); padding: 10px 14px; border-radius: var(--radius); border: 1px solid var(--border-strong); background: var(--surface); font-family: var(--font-ui); }

.table-wrap { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); overflow: hidden; box-shadow: var(--shadow-sm); }
.table { width: 100%; border-collapse: collapse; font-size: 14px; }
.table th { text-align: left; padding: 12px 14px; border-bottom: 1px solid var(--border-strong); font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); background: var(--surface-2); }
.th { border: none; background: transparent; cursor: pointer; font: inherit; color: inherit; display: inline-flex; gap: 5px; align-items: center; padding: 0; }
.table td { padding: 13px 14px; border-bottom: 1px solid var(--border); vertical-align: middle; }
.row { cursor: pointer; transition: background var(--dur); }
.row:hover { background: rgba(51,45,39,0.04); }
.row:last-child td { border-bottom: none; }
.nb-name { font-family: var(--font-display); font-size: 17px; color: var(--espresso); }
.nb-desc { color: var(--muted); font-size: 12.5px; margin-top: 2px; max-width: 42ch; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.c-num { text-align: center; } .c-fav { width: 42px; text-align: center; } .c-folder { min-width: 140px; } .c-date { white-space: nowrap; color: var(--muted); } .c-actions { white-space: nowrap; text-align: right; width: 320px; padding-right: 16px; }
.action-group { display: inline-flex; align-items: center; gap: 6px; justify-content: flex-end; padding-right: 4px; }
.act { height: 30px; display: inline-flex; align-items: center; padding: 0 12px; border-radius: var(--radius-sm); font-family: var(--font-ui); font-size: 13px; font-weight: 500; cursor: pointer; border: 1px solid var(--border-strong); background: var(--surface); color: var(--espresso); transition: var(--dur); }
.act:hover { transform: translateY(-1px); box-shadow: var(--shadow-sm); }
.act--delete { color: var(--danger); border-color: rgba(181,83,60,0.4); }
.star { border: none; background: transparent; cursor: pointer; font-size: 18px; color: var(--muted); transition: transform var(--dur); }
.star:hover { transform: scale(1.2); } .star--on { color: var(--muted-gold); }
.folder-badge { display: inline-block; font-size: 12.5px; color: var(--ink-soft); background: var(--surface-sunken); padding: 3px 9px; border-radius: 999px; }

.state { padding: 40px; text-align: center; color: var(--muted); display: grid; gap: 12px; justify-items: center; }
.state--error { color: var(--danger); }

.pager { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 16px; flex-wrap: wrap; }
.pager__info { color: var(--muted); font-size: 13px; }
.pager__controls { display: flex; gap: 8px; align-items: center; }
.pager__controls select { padding: 6px 8px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); }

.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); border: 0; }
.modal-backdrop { position: fixed; inset: 0; background: rgba(51,45,39,0.32); display: grid; place-items: center; z-index: 50; padding: 20px; }
.modal { background: var(--surface); border-radius: var(--radius-lg); box-shadow: var(--shadow-lg); padding: 26px; width: min(440px,100%); border: 1px solid var(--border); }
.modal__actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 18px; }
.field { display: grid; gap: 6px; margin-top: 14px; font-size: 13px; color: var(--ink-soft); }
.field input, .field textarea { padding: 10px 12px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); font-family: var(--font-ui); }
.field em { color: var(--muted); font-style: normal; }

@media (max-width: 1000px) { .stats { grid-template-columns: repeat(2,1fr); } }
@media (max-width: 820px) {
  .dash { grid-template-columns: 1fr; }
  .sidebar { border-right: none; border-bottom: 1px solid var(--border); }
  .main { padding: 22px 18px 50px; }
  .hero h1 { font-size: 27px; }
  .c-date, .c-folder { display: none; }
}
@media (max-width: 560px) {
  .c-actions { display: none; }
  .hero__aside { display: none; }
}
</style>
