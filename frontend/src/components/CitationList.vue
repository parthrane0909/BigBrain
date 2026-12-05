<script setup lang="ts">
import { useRouter } from "vue-router";
import type { Citation } from "@/types";

const props = defineProps<{ citations: Citation[]; notebookId: string }>();
const router = useRouter();

function open(c: Citation) {
  router.push({ name: "reader", params: { id: props.notebookId, sourceId: c.source_id }, query: c.page_number ? { page: String(c.page_number) } : {} });
}
</script>

<template>
  <div class="cites">
    <div class="cites__title">Sources</div>
    <ol class="cites__list">
      <li v-for="(c, i) in citations" :key="c.chunk_id">
        <button class="cite" @click="open(c)" :title="c.cited_text">
          <span class="cite__n">S{{ i + 1 }}</span>
          <span class="cite__name">{{ c.source_filename }}</span>
          <span v-if="c.page_number != null" class="cite__page">p.{{ c.page_number }}</span>
        </button>
      </li>
    </ol>
  </div>
</template>

<style scoped>
.cites { margin-top: 10px; border-top: 1px dashed var(--border); padding-top: 8px; }
.cites__title { font-size: 11px; text-transform: uppercase; letter-spacing: 0.07em; color: var(--muted); margin-bottom: 6px; }
.cites__list { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 6px; }
.cite { display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--border-strong); background: var(--surface); border-radius: 999px; padding: 4px 10px; cursor: pointer; font-family: var(--font-ui); font-size: 12px; color: var(--ink-soft); transition: var(--dur); }
.cite:hover { transform: translateY(-2px); box-shadow: var(--shadow-sm); border-color: var(--soft-olive); color: var(--espresso); }
.cite__n { font-weight: 700; color: var(--soft-olive); }
.cite__page { color: var(--muted); }
</style>
