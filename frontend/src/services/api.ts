// Typed fetch API client. No secrets in frontend; talks to backend /api.
import type {
  ChatRequest, Citation, Conversation, Message, Note, Notebook, Source,
} from "@/types";

const BASE = import.meta.env.VITE_API_BASE ?? "";

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(BASE + path, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch (e) {
    throw new ApiError(0, "network_error", `Could not reach server: ${(e as Error).message}`);
  }
  if (resp.status === 204) return undefined as T;
  const text = await resp.text();
  let data: unknown = null;
  if (text) {
    try { data = JSON.parse(text); } catch { data = { raw: text }; }
  }
  if (!resp.ok) {
    const err = (data as { error?: { code?: string; message?: string } })?.error;
    throw new ApiError(resp.status, err?.code ?? "http_error", err?.message ?? `Request failed (${resp.status})`);
  }
  return data as T;
}

export const api = {
  // notebooks
  listNotebooks: () => request<Notebook[]>("/api/notebooks"),
  getNotebook: (id: string) => request<Notebook>(`/api/notebooks/${id}`),
  createNotebook: (name: string, description?: string) =>
    request<Notebook>("/api/notebooks", { method: "POST", body: JSON.stringify({ name, description }) }),
  updateNotebook: (id: string, patch: Partial<Pick<Notebook, "name" | "description">>) =>
    request<Notebook>(`/api/notebooks/${id}`, { method: "PATCH", body: JSON.stringify(patch) }),
  deleteNotebook: (id: string) => request<void>(`/api/notebooks/${id}`, { method: "DELETE" }),

  // sources
  listSources: (notebookId: string) => request<Source[]>(`/api/notebooks/${notebookId}/sources`),
  uploadPdfs: async (notebookId: string, files: File[]): Promise<Source[]> => {
    const form = new FormData();
    for (const f of files) form.append("files", f, f.name);
    let resp: Response;
    try {
      resp = await fetch(`${BASE}/api/notebooks/${notebookId}/sources/upload`, { method: "POST", body: form });
    } catch (e) {
      throw new ApiError(0, "network_error", `Upload failed: ${(e as Error).message}`);
    }
    const text = await resp.text();
    let data: unknown = null;
    if (text) { try { data = JSON.parse(text); } catch { data = null; } }
    if (!resp.ok) {
      const err = (data as { error?: { code?: string; message?: string } })?.error;
      throw new ApiError(resp.status, err?.code ?? "upload_failed", err?.message ?? "Upload failed");
    }
    return data as Source[];
  },
  addTextSource: (notebookId: string, title: string, content: string, source_type = "TEXT") =>
    request<Source>(`/api/notebooks/${notebookId}/sources/text`, { method: "POST", body: JSON.stringify({ title, content, source_type }) }),
  addUrlSource: (notebookId: string, url: string, title?: string) =>
    request<Source>(`/api/notebooks/${notebookId}/sources/url`, { method: "POST", body: JSON.stringify({ url, title }) }),
  webSearch: (notebookId: string, query: string) =>
    request<{ title: string; url: string; description: string }[]>(`/api/notebooks/${notebookId}/sources/search`, { method: "POST", body: JSON.stringify({ query }) }),
  deleteSource: (sourceId: string) => request<void>(`/api/sources/${sourceId}`, { method: "DELETE" }),
  sourceFileUrl: (sourceId: string, page?: number) => `${BASE}/api/sources/${sourceId}/file${page ? `#page=${page}` : ""}`,

  queryNotebooks: (params: Record<string, string | number | boolean | undefined>) => {
    const q = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "" && v !== null) q.set(k, String(v));
    return request<{ items: Notebook[]; total: number; page: number; page_size: number; total_pages: number }>(`/api/notebooks/query?${q.toString()}`);
  },
  libraryStats: () => request<{ total_notebooks: number; total_documents: number; total_favorites: number; total_folders: number }>("/api/notebooks/stats"),
  toggleFavorite: (id: string) => request<Notebook>(`/api/notebooks/${id}/favorite`, { method: "POST" }),
  moveNotebookFolder: (id: string, folderId: string | null) => request<Notebook>(`/api/notebooks/${id}`, { method: "PATCH", body: JSON.stringify({ folder_id: folderId }) }),

  // folders
  listFolders: () => request<import("@/types").Folder[]>("/api/folders"),
  createFolder: (name: string) => request<import("@/types").Folder>("/api/folders", { method: "POST", body: JSON.stringify({ name }) }),
  renameFolder: (id: string, name: string) => request<import("@/types").Folder>(`/api/folders/${id}`, { method: "PATCH", body: JSON.stringify({ name }) }),
  deleteFolder: (id: string) => request<void>(`/api/folders/${id}`, { method: "DELETE" }),

  // conversations
  listConversations: (notebookId: string, q?: string) => request<Conversation[]>(`/api/notebooks/${notebookId}/conversations${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  primaryConversation: (notebookId: string) => request<Conversation | null>(`/api/notebooks/${notebookId}/conversation`),
  getMessages: (conversationId: string) => request<Message[]>(`/api/conversations/${conversationId}/messages`),
  clearConversation: (notebookId: string, conversationId: string) =>
    request<void>(`/api/notebooks/${notebookId}/conversations/${conversationId}`, { method: "DELETE" }),

  // notes
  listNotes: (notebookId: string, q?: string) =>
    request<Note[]>(`/api/notebooks/${notebookId}/notes${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  createNote: (notebookId: string, title: string, content: string) =>
    request<Note>(`/api/notebooks/${notebookId}/notes`, { method: "POST", body: JSON.stringify({ title, content }) }),
  updateNote: (noteId: string, patch: Partial<Pick<Note, "title" | "content">>) =>
    request<Note>(`/api/notes/${noteId}`, { method: "PATCH", body: JSON.stringify(patch) }),
  deleteNote: (noteId: string) => request<void>(`/api/notes/${noteId}`, { method: "DELETE" }),
};

// SSE chat streaming. Calls handlers; resolves when stream completes. No fake streaming.
export interface ChatHandlers {
  onStart?: (d: { conversation_id: string }) => void;
  onToken?: (delta: string) => void;
  onCitation?: (c: Citation) => void;
  onComplete?: (d: { message_id: string; conversation_id: string; citations: Citation[]; metrics?: Record<string, number | null> }) => void;
  onError?: (e: { code: string; message: string }) => void;
}

export async function streamChat(
  notebookId: string,
  req: ChatRequest,
  handlers: ChatHandlers,
  signal?: AbortSignal,
): Promise<void> {
  let resp: Response;
  try {
    resp = await fetch(`${BASE}/api/notebooks/${notebookId}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify(req),
      signal,
    });
  } catch (e) {
    handlers.onError?.({ code: "network_error", message: `Could not reach server: ${(e as Error).message}` });
    return;
  }

  if (!resp.ok || !resp.body) {
    let message = `Chat request failed (${resp.status})`;
    try {
      const data = await resp.json();
      message = (data as { error?: { message?: string } })?.error?.message ?? message;
    } catch { /* ignore */ }
    handlers.onError?.({ code: "http_error", message });
    return;
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let idx: number;
      while ((idx = buffer.indexOf("\n\n")) !== -1) {
        const rawEvent = buffer.slice(0, idx);
        buffer = buffer.slice(idx + 2);
        dispatchSse(rawEvent, handlers);
      }
    }
    if (buffer.trim()) dispatchSse(buffer, handlers);
  } catch (e) {
    if ((e as Error).name !== "AbortError") {
      handlers.onError?.({ code: "stream_error", message: (e as Error).message });
    }
  }
}

function dispatchSse(rawEvent: string, handlers: ChatHandlers): void {
  let event = "message";
  const dataLines: string[] = [];
  for (const line of rawEvent.split("\n")) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trimStart());
  }
  if (dataLines.length === 0) return;
  let data: Record<string, unknown>;
  try { data = JSON.parse(dataLines.join("\n")); } catch { return; }

  switch (event) {
    case "start": handlers.onStart?.(data as { conversation_id: string }); break;
    case "token": handlers.onToken?.((data as { delta: string }).delta ?? ""); break;
    case "citation": handlers.onCitation?.(data as unknown as Citation); break;
    case "complete": handlers.onComplete?.(data as { message_id: string; conversation_id: string; citations: Citation[]; metrics?: Record<string, number | null> }); break;
    case "error": handlers.onError?.(data as { code: string; message: string }); break;
  }
}
