<script setup lang="ts">
import OrganicBackground from "@/components/OrganicBackground.vue";
</script>

<template>
  <OrganicBackground />
  <router-view v-slot="{ Component }">
    <transition name="fade" mode="out-in">
      <component :is="Component" />
    </transition>
  </router-view>
</template>

<style>
.fade-enter-active, .fade-leave-active { transition: opacity 160ms var(--ease); }
.fade-enter-from, .fade-leave-to { opacity: 0; }
@media (prefers-reduced-motion: reduce) { .fade-enter-active, .fade-leave-active { transition-duration: 1ms; } }
</style>
