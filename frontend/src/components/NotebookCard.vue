<script setup lang="ts">
import type { Notebook } from "@/types";

defineProps<{ nb: Notebook }>();
const emit = defineEmits<{
  (e: "open", nb: Notebook): void;
  (e: "rename", nb: Notebook): void;
  (e: "remove", nb: Notebook): void;
}>();

function fmt(d: string) { return new Date(d).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }); }
</script>

<template>
  <article class="card" @click="emit('open', nb)">
    <div class="card__body">
      <h4 class="card__title">{{ nb.name }}</h4>
      <p v-if="nb.description" class="card__desc">{{ nb.description }}</p>
    </div>
    <div class="card__meta">
      <span>{{ nb.source_count }} source{{ nb.source_count === 1 ? "" : "s" }}</span>
      <span aria-hidden="true">·</span>
      <span>created {{ fmt(nb.created_at) }}</span>
    </div>
    <div class="card__meta card__meta--sub">updated {{ fmt(nb.updated_at) }}</div>
    <div class="card__actions" @click.stop>
      <button class="btn btn--ghost btn--sm" @click="emit('open', nb)">Open</button>
      <button class="btn btn--ghost btn--sm" @click="emit('rename', nb)">Rename</button>
      <button class="btn btn--ghost btn--sm btn--danger" @click="emit('remove', nb)">Delete</button>
    </div>
  </article>
</template>

<style scoped>
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 18px;
  box-shadow: var(--shadow-sm);
  cursor: pointer;
  display: flex; flex-direction: column; gap: 10px;
  transition: transform var(--dur) var(--ease), box-shadow var(--dur) var(--ease), border-color var(--dur) var(--ease);
  position: relative;
}
.card::before { content: ""; position: absolute; left: 0; top: 14px; bottom: 14px; width: 3px; border-radius: 3px; background: var(--muted-sage); opacity: 0.7; }
.card:hover { transform: translateY(-2px); box-shadow: var(--shadow); border-color: var(--border-strong); }
.card__title { font-size: 21px; margin: 0; }
.card__desc { color: var(--ink-soft); font-size: 14px; margin: 6px 0 0; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.card__meta { display: flex; gap: 8px; color: var(--muted); font-size: 12.5px; }
.card__meta--sub { margin-top: -4px; }
.card__actions { display: flex; gap: 6px; margin-top: 4px; opacity: 0.85; }
@media (prefers-reduced-motion: reduce) { .card { transition-duration: 1ms; } .card:hover { transform: none; } }
</style>
