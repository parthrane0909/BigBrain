<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import { applyLinkSafety, renderMarkdown } from "@/services/markdown";

const props = defineProps<{ content: string }>();

const root = ref<HTMLElement | null>(null);

// Recompute accumulated HTML each token; marked handles incomplete constructs gracefully,
// final completed response renders cleanly. Sanitization applied on every render.
const html = computed(() => renderMarkdown(props.content || ""));

async function harden() { await nextTick(); if (root.value) applyLinkSafety(root.value); }
onMounted(harden);
watch(html, harden);
</script>

<template>
  <div ref="root" class="md" v-html="html" />
</template>

<style scoped>
.md { line-height: 1.62; color: var(--ink); white-space: normal; }
.md :deep(p) { margin: 0 0 0.75em; }
.md :deep(p:last-child) { margin-bottom: 0; }
.md :deep(h1), .md :deep(h2), .md :deep(h3), .md :deep(h4) { font-family: var(--font-display); color: var(--espresso); margin: 0.8em 0 0.4em; line-height: 1.2; }
.md :deep(h1) { font-size: 1.5em; }
.md :deep(h1:first-child), .md :deep(h2:first-child), .md :deep(h3:first-child) { margin-top: 0; }
.md :deep(h2) { font-size: 1.3em; }
.md :deep(h3) { font-size: 1.12em; }
.md :deep(h4) { font-size: 1em; }
.md :deep(ul), .md :deep(ol) { margin: 0 0 0.75em; padding-left: 1.4em; }
.md :deep(li) { margin: 0.15em 0; }
.md :deep(li p) { margin: 0.15em 0; }
.md :deep(ul ul), .md :deep(ol ol), .md :deep(ul ol), .md :deep(ol ul) { margin: 0.15em 0 0.15em 0; }
.md :deep(blockquote) { margin: 0.6em 0; padding: 0.2em 0.9em; border-left: 3px solid var(--muted-sage); color: var(--ink-soft); background: rgba(169,183,160,0.08); border-radius: 0 var(--radius-sm) var(--radius-sm) 0; }
.md :deep(code) { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.88em; background: var(--surface-sunken); padding: 0.1em 0.35em; border-radius: 5px; }
.md :deep(pre) { margin: 0.6em 0; padding: 12px 14px; background: var(--surface-sunken); border: 1px solid var(--border); border-radius: var(--radius-sm); overflow-x: auto; }
.md :deep(pre code) { background: transparent; padding: 0; border-radius: 0; }
.md :deep(a) { color: var(--soft-olive); text-decoration: underline; text-underline-offset: 2px; }
.md :deep(a:hover) { color: var(--espresso); }
.md :deep(strong) { color: var(--espresso); font-weight: 600; }
.md :deep(hr) { border: none; border-top: 1px solid var(--border); margin: 0.9em 0; }
.md :deep(img) { max-width: 100%; }

/* tables */
.md :deep(.table-scroll) { overflow-x: auto; margin: 0.6em 0; border-radius: var(--radius-sm); border: 1px solid var(--border); }
.md :deep(table) { border-collapse: collapse; width: 100%; font-size: 13.5px; }
.md :deep(th), .md :deep(td) { padding: 8px 12px; text-align: left; border-bottom: 1px solid var(--border); border-right: 1px solid var(--border); vertical-align: top; }
.md :deep(th:last-child), .md :deep(td:last-child) { border-right: none; }
.md :deep(tbody tr:last-child td) { border-bottom: none; }
.md :deep(th) { background: var(--surface-sunken); color: var(--espresso); font-weight: 600; }
.md :deep(td) { color: var(--ink); }

/* citations */
.md :deep(.cite-ref) { display: inline-block; font-size: 0.82em; font-weight: 600; color: var(--soft-olive); background: rgba(133,141,104,0.12); border: 1px solid rgba(133,141,104,0.3); border-radius: 999px; padding: 0 6px; margin: 0 1px; line-height: 1.5; }
</style>
