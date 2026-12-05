<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import type { Folder } from "@/types";

const props = defineProps<{ folders: Folder[]; currentFolderId: string | null; title?: string }>();
const emit = defineEmits<{ (e: "cancel"): void; (e: "confirm", folderId: string | null): void }>();

const selected = ref<string | null>(props.currentFolderId);
const search = ref("");

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase();
  if (!q) return props.folders;
  return props.folders.filter((f) => f.name.toLowerCase().includes(q));
});

onMounted(() => { selected.value = props.currentFolderId; });
</script>

<template>
  <div class="backdrop" @click.self="emit('cancel')">
    <div class="picker" role="dialog" aria-modal="true" :aria-label="title ?? 'Choose folder'">
      <h3>{{ title ?? 'Choose folder' }}</h3>
      <input v-model="search" class="picker__search" type="search" placeholder="Search folders…" aria-label="Search folders" />
      <ul class="picker__list">
        <li v-for="f in filtered" :key="f.id">
          <button class="opt" :class="{ 'opt--on': selected===f.id }" @click="selected=f.id">
            <span>{{ f.name }}</span>
            <span v-if="f.id===currentFolderId" class="tag">current</span>
            <span v-else-if="f.notebook_count" class="count">{{ f.notebook_count }}</span>
          </button>
        </li>
        <li v-if="!filtered.length" class="muted">No folders. Create one first.</li>
      </ul>
      <div class="picker__actions">
        <button class="btn btn--ghost btn--sm" @click="emit('cancel')">Cancel</button>
        <button class="btn btn--primary btn--sm" @click="emit('confirm', selected)">Confirm</button>
      </div>
      <button class="picker__remove" :disabled="!currentFolderId" @click="emit('confirm', null)">Remove from folder</button>
    </div>
  </div>
</template>

<style scoped>
.backdrop { position: fixed; inset: 0; background: rgba(51,45,39,0.32); display: grid; place-items: center; z-index: 70; padding: 20px; }
.picker { background: var(--surface); border-radius: var(--radius-lg); box-shadow: var(--shadow-lg); padding: 22px; width: min(420px,100%); max-height: 80vh; display: flex; flex-direction: column; gap: 12px; border: 1px solid var(--border); }
.picker h3 { margin: 0; font-size: 20px; }
.picker__search { padding: 9px 11px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); }
.picker__list { list-style: none; margin: 0; padding: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 5px; }
.opt { width: 100%; text-align: left; padding: 10px 12px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--surface-2); cursor: pointer; font-family: var(--font-ui); display: flex; align-items: center; justify-content: space-between; transition: var(--dur); }
.opt:hover { border-color: var(--border-strong); }
.opt--on { border-color: var(--soft-olive); background: rgba(133,141,104,0.1); }
.tag { font-size: 11px; color: var(--soft-olive); } .count { font-size: 11px; color: var(--muted); }
.picker__actions { display: flex; justify-content: flex-end; gap: 8px; }
.picker__remove { border: none; background: transparent; color: var(--danger); cursor: pointer; font-size: 13px; padding: 4px; align-self: flex-start; }
.picker__remove:disabled { opacity: 0.4; cursor: not-allowed; }
.muted { color: var(--muted); font-size: 13px; padding: 8px; }
</style>
