<script setup lang="ts">
// Slow-moving organic gradient shapes — REQUIREMENTS §14.4. CSS only. Behind content.
</script>

<template>
  <div class="organic-bg" aria-hidden="true">
    <span class="blob blob-a" />
    <span class="blob blob-b" />
    <span class="blob blob-c" />
  </div>
</template>

<style scoped>
.organic-bg {
  position: fixed;
  inset: 0;
  z-index: -1;
  overflow: hidden;
  pointer-events: none;
}

.blob {
  position: absolute;
  display: block;
  border-radius: 50%;
  filter: blur(90px);
  opacity: 0.16;
  will-change: transform;
}

.blob-a {
  width: 46vmax; height: 46vmax;
  left: -12vmax; top: -10vmax;
  background: radial-gradient(circle at 30% 30%, var(--muted-sage), rgba(169,183,160,0) 70%);
  animation: drift-a 26s var(--ease) infinite;
}
.blob-b {
  width: 42vmax; height: 42vmax;
  right: -10vmax; bottom: -12vmax;
  background: radial-gradient(circle at 60% 60%, var(--dusty-terracotta), rgba(197,140,117,0) 70%);
  opacity: 0.13;
  animation: drift-b 28s var(--ease) infinite;
}
.blob-c {
  width: 34vmax; height: 34vmax;
  left: 35vw; top: 40vh;
  background: radial-gradient(circle at 50% 50%, var(--muted-gold), rgba(196,166,106,0) 70%);
  opacity: 0.12;
  animation: drift-c 24s var(--ease) infinite;
}

@keyframes drift-a {
  0%, 100% { transform: translate3d(0,0,0) scale(1); }
  50% { transform: translate3d(28vmax, 18vmax, 0) scale(1.14); }
}
@keyframes drift-b {
  0%, 100% { transform: translate3d(0,0,0) scale(1.05); }
  50% { transform: translate3d(-24vmax, -20vmax, 0) scale(1); }
}
@keyframes drift-c {
  0%, 100% { transform: translate3d(0,0,0) scale(1); }
  50% { transform: translate3d(-14vmax, -12vmax, 0) scale(1.15); }
}

@media (prefers-reduced-motion: reduce) {
  .blob { animation: none; }
}
</style>
