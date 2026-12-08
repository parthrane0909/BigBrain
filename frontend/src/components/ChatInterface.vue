<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { api, streamChat } from "@/services/api";
import { useSourcesStore } from "@/stores/sources";
import type { Citation, Message } from "@/types";
import CitationList from "@/components/CitationList.vue";
import MarkdownContent from "@/components/MarkdownContent.vue";

const props = defineProps<{ notebookId: string }>();
const sources = useSourcesStore();

// ONE continuous conversation per notebook
const messages = ref<Message[]>([]);
const conversationId = ref<string | null>(null);
const input = ref("");
const streaming = ref(false);
const error = ref<string | null>(null);
const savedNotice = ref<string | null>(null);
const scrollEl = ref<HTMLElement | null>(null);

// prompt navigator
const navOpen = ref(true);
const navSearch = ref("");
const activePromptId = ref<string | null>(null);

let abort: AbortController | null = null;

const suggested = computed(() => {
  const base = ["Summarize the key points across my sources.", "What are the main themes?", "What does the evidence say?"];
  if (sources.completed.length) base.unshift(`What can you tell me about "${sources.completed[0].filename}"?`);
  return base.slice(0, 4);
});
const canSend = computed(() => input.value.trim().length > 0 && !streaming.value);

// user prompts only, chronological
const prompts = computed(() => messages.value.filter((m) => m.role === "user"));
const filteredPrompts = computed(() => {
  const q = navSearch.value.trim().toLowerCase();
  if (!q) return prompts.value;
  return prompts.value.filter((p) => p.content.toLowerCase().includes(q));
});

onMounted(loadConversation);
onBeforeUnmount(() => abort?.abort());

async function loadConversation() {
  try {
    const conv = await api.primaryConversation(props.notebookId);
    conversationId.value = conv?.id ?? null;
    if (conv) messages.value = await api.getMessages(conv.id);
    else messages.value = [];
    await nextTick(); rebuildObserver(); scrollDown();
  } catch { /* ignore */ }
}

async function scrollDown() { await nextTick(); if (scrollEl.value) scrollEl.value.scrollTop = scrollEl.value.scrollHeight; }

function jumpTo(id: string) {
  activePromptId.value = id;
  const el = document.getElementById(`message-${id}`);
  if (!el || !scrollEl.value) return;
  el.scrollIntoView({ behavior: "smooth", block: "center" });
  el.classList.add("msg--flash");
  setTimeout(() => el.classList.remove("msg--flash"), 1200);
}

// active prompt detection
let observer: IntersectionObserver | null = null;
function rebuildObserver() {
  observer?.disconnect();
  if (!scrollEl.value) return;
  observer = new IntersectionObserver((entries) => {
    const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio);
    if (visible.length) {
      const id = (visible[0].target as HTMLElement).dataset.msgId;
      // active = nearest user prompt at/above; find user message element
      const userEls = Array.from(scrollEl.value!.querySelectorAll<HTMLElement>('.msg--user[data-msg-id]'));
      const pick = userEls.filter((u) => u.dataset.msgId === id)[0] ?? null;
      if (pick?.dataset.msgId) activePromptId.value = pick.dataset.msgId;
      else {
        // find user prompt whose top is above this element
        const target = visible[0].target as HTMLElement;
        const tTop = target.offsetTop;
        const candidates = userEls.filter((u) => u.offsetTop <= tTop + 4);
        if (candidates.length) activePromptId.value = candidates[candidates.length - 1].dataset.msgId ?? activePromptId.value;
      }
    }
  }, { root: scrollEl.value, threshold: [0, 0.1, 0.5, 1] });
  scrollEl.value.querySelectorAll('[data-msg-id]').forEach((el) => observer!.observe(el));
}
onBeforeUnmount(() => observer?.disconnect());

async function send(question?: string) {
  const q = (question ?? input.value).trim();
  if (!q || streaming.value) return;
  input.value = ""; error.value = null; savedNotice.value = null;

  // optimistic user message with stable temp id
  const tempId = `tmp-${Date.now()}`;
  messages.value.push({ id: tempId, conversation_id: conversationId.value ?? "", role: "user", content: q, created_at: new Date().toISOString(), citations: [] });
  await scrollDown();

  streaming.value = true;
  const asstId = `asst-${Date.now()}`;
  messages.value.push({ id: asstId, conversation_id: conversationId.value ?? "", role: "assistant", content: "", created_at: new Date().toISOString(), citations: [] });
  abort = new AbortController();
  let convId = conversationId.value;

  await streamChat(props.notebookId, {
    question: q,
    conversation_id: convId,           // canonical continuous conversation; never creates a separate chat
    mode: sources.mode,
    selected_source_ids: sources.mode === "SELECTED" ? sources.effectiveSelectedIds : [],
  }, {
    onStart: (d) => { if (d.conversation_id) { convId = d.conversation_id; conversationId.value = d.conversation_id; } },
    onToken: (delta) => { const m = messages.value.find((x) => x.id === asstId); if (m) m.content += delta; scrollDown(); },
    onCitation: (c) => { const m = messages.value.find((x) => x.id === asstId); if (m) m.citations.push(c); },
    onComplete: async () => {
      // reload from backend for stable IDs + ordering + persisted citations; no duplicates
      if (conversationId.value) { try { const fresh = await api.getMessages(conversationId.value); if (fresh.length) messages.value = fresh; } catch { /* keep local */ } }
      await nextTick(); rebuildObserver(); scrollDown();
    },
    onError: (e) => { error.value = e.message; const m = messages.value.find((x) => x.id === asstId); if (m && !m.content) messages.value = messages.value.filter((x) => x.id !== asstId); },
  }, abort.signal);

  streaming.value = false; abort = null; scrollDown();
}

function stop() { abort?.abort(); streaming.value = false; }

async function regenerate() {
  const lastUser = [...messages.value].reverse().find((m) => m.role === "user");
  if (!lastUser) return;
  if (messages.value[messages.value.length - 1]?.role === "assistant") messages.value.pop();
  await send(lastUser.content);
}

async function copy(text: string) { try { await navigator.clipboard.writeText(text); savedNotice.value = "Copied."; setTimeout(()=>savedNotice.value=null,1500); } catch { /* ignore */ } }

async function saveAsNote(m: Message) {
  try {
    const cites = m.citations.map((c) => `- ${c.source_filename}${c.page_number ? ` (p.${c.page_number})` : ""}`).join("\n");
    await api.createNote(props.notebookId, "Saved answer", `${m.content}\n\nSources:\n${cites || "—"}`);
    savedNotice.value = "Saved as note."; setTimeout(()=>savedNotice.value=null,1800);
  } catch (e) { error.value = (e as Error).message; }
}

</script>

<template>
  <div class="chat-shell">
    <!-- Prompt navigator (DeepSeek-style): individual user prompts in THIS notebook -->
    <aside class="prompts" :class="{ 'prompts--closed': !navOpen }" aria-label="Prompt navigator">
      <button class="prompts__toggle" :aria-expanded="navOpen" title="Toggle prompts" @click="navOpen=!navOpen">{{ navOpen ? '‹' : '›' }}</button>
      <div v-if="navOpen" class="prompts__body">
        <h3 class="prompts__title">Prompts</h3>
        <label class="prompts__search">
          <span class="sr-only">Search prompts</span>
          <input v-model="navSearch" type="search" placeholder="Search prompts…" aria-label="Search prompts" />
        </label>
        <p v-if="!prompts.length" class="muted">Your questions will appear here.</p>
        <p v-else-if="!filteredPrompts.length" class="muted">No matching prompts.</p>
        <ul class="prompts__list">
          <li v-for="(p, i) in filteredPrompts" :key="p.id">
            <button class="prompt" :class="{ 'prompt--on': p.id===activePromptId }" @click="jumpTo(p.id)" :title="p.content">
              <span class="prompt__n">{{ i + 1 }}</span>
              <span class="prompt__text">{{ p.content }}</span>
            </button>
          </li>
        </ul>
      </div>
    </aside>

    <div class="chat">
      <div class="chat__bar">
        <h2 class="chat__title">Research assistant</h2>
        <span class="chat__mode" :title="sources.mode==='SELECTED' ? `${sources.effectiveSelectedIds.length} sources selected` : 'Searching all sources'">
          {{ sources.mode==='SELECTED' ? `Selected (${sources.effectiveSelectedIds.length})` : 'All sources' }}
        </span>
      </div>

      <div ref="scrollEl" class="chat__scroll" @scroll.passive="rebuildObserver">
        <div v-if="!messages.length" class="chat__empty">
          <h3>Ask across your sources</h3>
          <p>Answers are grounded in your notebook's sources, with citations. Try a suggested question:</p>
          <div class="suggestions"><button v-for="s in suggested" :key="s" class="suggestion" @click="send(s)">{{ s }}</button></div>
        </div>

        <article
          v-for="m in messages" :key="m.id"
          :id="`message-${m.id}`" :data-msg-id="m.id"
          class="msg" :class="`msg--${m.role}`"
        >
          <div class="msg__role">{{ m.role === 'user' ? 'You' : 'BigBrain' }}</div>
          <div v-if="m.content && m.role==='assistant'" class="msg__body msg__body--md"><MarkdownContent :content="m.content" /></div>
          <div v-else-if="m.content" class="msg__body">{{ m.content }}</div>
          <div v-else-if="m.role==='assistant' && streaming" class="msg__body msg__body--pending"><span class="spinner" /> Thinking…</div>
          <CitationList v-if="m.role==='assistant' && m.citations.length" :citations="m.citations" :notebook-id="notebookId" />
          <div v-if="m.role==='assistant' && m.content && !streaming" class="msg__actions">
            <button class="btn btn--ghost btn--sm" @click="copy(m.content)">Copy</button>
            <button class="btn btn--ghost btn--sm" @click="saveAsNote(m)">Save as note</button>
            <button class="btn btn--ghost btn--sm" @click="regenerate">Regenerate</button>
          </div>
        </article>

        <p v-if="savedNotice" class="notice" role="status">{{ savedNotice }}</p>
        <p v-if="error" class="error-box" role="alert">{{ error }}</p>
      </div>

      <form class="chat__input" @submit.prevent="send()">
        <textarea v-model="input" rows="1" placeholder="Ask a question about your sources…" aria-label="Ask a question" @keydown.enter.exact.prevent="send()" />
        <button v-if="streaming" type="button" class="btn btn--subtle" @click="stop">Stop</button>
        <button type="submit" class="btn btn--primary" :disabled="!canSend"><span v-if="streaming" class="spinner" /> Send</button>
      </form>
    </div>
  </div>
</template>

<style scoped>
.chat-shell { display: flex; height: 100%; min-height: 0; }
.chat { display: flex; flex-direction: column; height: 100%; min-height: 0; flex: 1; }

/* prompt navigator */
.prompts { width: 208px; border-right: 1px solid var(--border); background: var(--surface); display: flex; min-height: 0; position: relative; }
.prompts--closed { width: 30px; }
.prompts__toggle { position: absolute; right: -1px; top: 10px; z-index: 2; border: 1px solid var(--border); background: var(--surface); border-radius: var(--radius-sm); width: 22px; height: 28px; cursor: pointer; color: var(--muted); }
.prompts__body { display: flex; flex-direction: column; gap: 9px; padding: 12px; width: 100%; overflow: hidden; }
.prompts__title { font-family: var(--font-display); font-size: 16px; margin: 0; }
.prompts__search input { width: 100%; padding: 7px 9px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface-2); font-family: var(--font-ui); font-size: 13px; color: var(--ink); }
.prompts__list { list-style: none; margin: 0; padding: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 4px; }
.prompt { width: 100%; text-align: left; border: 1px solid transparent; background: transparent; border-radius: var(--radius-sm); padding: 8px 9px; cursor: pointer; display: flex; gap: 8px; align-items: flex-start; transition: var(--dur); font-family: var(--font-ui); color: var(--ink-soft); letter-spacing: normal; }
.prompt:hover { background: rgba(51,45,39,0.06); }
.prompt--on { background: var(--surface-sunken); border-color: var(--border-strong); }
.prompt__n { font-size: 11px; color: var(--soft-olive); font-weight: 600; min-width: 14px; line-height: 1.45; font-family: var(--font-ui); }
.prompt__text { font-family: var(--font-ui); font-size: 13px; color: var(--espresso); line-height: 1.45; white-space: normal; overflow-wrap: anywhere; word-break: break-word; }
.muted { color: var(--muted); font-size: 12.5px; }
.sr-only { position: absolute; width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);border:0; }

.chat__bar { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 12px 18px; border-bottom: 1px solid var(--border); background: var(--surface); }
.chat__title { font-size: 18px; margin: 0; }
.chat__mode { font-size: 11.5px; padding: 3px 9px; border-radius: 999px; background: var(--surface-sunken); color: var(--ink-soft); }
.chat__scroll { flex: 1; overflow-y: auto; padding: 22px 24px; display: flex; flex-direction: column; gap: 18px; scroll-behavior: smooth; }
.chat__empty { margin: auto; text-align: center; max-width: 460px; color: var(--muted); }
.chat__empty h3 { font-size: 24px; color: var(--espresso); }
.suggestions { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-top: 16px; }
.suggestion { border: 1px solid var(--border-strong); background: var(--surface); border-radius: 999px; padding: 8px 14px; cursor: pointer; font-family: var(--font-ui); font-size: 13px; color: var(--ink-soft); transition: var(--dur); }
.suggestion:hover { transform: translateY(-2px); box-shadow: var(--shadow-sm); border-color: var(--soft-olive); color: var(--espresso); }
.msg { max-width: 78ch; scroll-margin-top: 16px; border-radius: var(--radius); transition: background var(--dur); }
.msg--flash { background: rgba(169,183,160,0.25); }
.msg__role { font-size: 11px; text-transform: uppercase; letter-spacing: 0.07em; color: var(--muted); margin-bottom: 4px; }
.msg__body { white-space: pre-wrap; line-height: 1.62; color: var(--ink); }
.msg__body--md { white-space: normal; }
.msg--user .msg__body { background: var(--surface-sunken); padding: 10px 14px; border-radius: var(--radius); }
.msg--assistant .msg__body { font-size: 15.5px; }
.msg__body--pending { color: var(--muted); display: flex; gap: 8px; align-items: center; }
.msg__actions { display: flex; gap: 6px; margin-top: 8px; }
.notice { color: var(--success); font-size: 13px; }
.error-box { background: rgba(181,83,60,0.1); border: 1px solid rgba(181,83,60,0.3); color: var(--danger); padding: 10px 12px; border-radius: var(--radius-sm); }
.chat__input { display: flex; gap: 10px; padding: 14px 18px; border-top: 1px solid var(--border); background: var(--surface); align-items: flex-end; }
.chat__input textarea { flex: 1; resize: none; max-height: 160px; padding: 11px 13px; border-radius: var(--radius); border: 1px solid var(--border-strong); background: var(--surface-2); font-family: var(--font-ui); font-size: 15px; color: var(--ink); }
@media (max-width: 760px) { .prompts { display: none; } }
@media (prefers-reduced-motion: reduce) { .chat__scroll { scroll-behavior: auto; } }
</style>
