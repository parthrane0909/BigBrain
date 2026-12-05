<script setup lang="ts">
// Studio — extensible; unavailable features clearly marked. No fake working features.
const tools = [
  { name: "Document summary", available: false },
  { name: "Study guide", available: false },
  { name: "Flashcards", available: false },
  { name: "Quiz / MCQ", available: false },
  { name: "FAQ", available: false },
  { name: "Mind map", available: false },
  { name: "Research report", available: false },
  { name: "Presentation outline", available: false },
  { name: "Audio overview", available: false },
];
</script>

<template>
  <div class="studio">
    <h3 class="studio__title">Studio</h3>
    <p class="muted">Grounded study tools reuse the notebook's retrieval. Not available in this release.</p>
    <ul class="tools">
      <li v-for="t in tools" :key="t.name" class="tool">
        <span>{{ t.name }}</span>
        <span class="badge">Coming soon</span>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.studio { padding: 14px; overflow-y: auto; height: 100%; }
.studio__title { font-family: var(--font-display); font-size: 20px; margin: 0 0 6px; }
.muted { color: var(--muted); font-size: 13px; }
.tools { list-style: none; margin: 14px 0 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.tool { display: flex; align-items: center; justify-content: space-between; padding: 10px 12px; background: var(--surface-2); border: 1px solid var(--border); border-radius: var(--radius-sm); color: var(--muted); }
.badge { font-size: 10px; text-transform: uppercase; letter-spacing: 0.05em; background: var(--surface-sunken); padding: 2px 7px; border-radius: 999px; }
</style>
