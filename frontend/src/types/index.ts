export type SourceType = "PDF" | "TEXT" | "NOTE" | "URL";
export type SourceStatus = "UPLOADED" | "PROCESSING" | "COMPLETED" | "FAILED";
export type RetrievalMode = "ALL" | "SELECTED";

export interface Notebook {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
  last_accessed_at: string | null;
  source_count: number;
  note_count: number;
  is_favorite: boolean;
  folder_id: string | null;
  folder_name: string | null;
}

export interface Source {
  id: string;
  notebook_id: string;
  filename: string;
  source_type: SourceType;
  original_url: string | null;
  file_size: number | null;
  page_count: number | null;
  status: SourceStatus;
  processing_error: string | null;
  created_at: string;
  updated_at: string;
  chunk_count: number;
}

export interface Citation {
  source_id: string;
  source_filename: string;
  chunk_id: string;
  page_number: number | null;
  cited_text: string;
  original_source_location: string | null;
  relevance?: number | null;
}

export type MessageRole = "user" | "assistant" | "system";

export interface Message {
  id: string;
  conversation_id: string;
  role: MessageRole;
  content: string;
  created_at: string;
  citations: Citation[];
}

export interface Conversation {
  id: string;
  notebook_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface Note {
  id: string;
  notebook_id: string;
  title: string;
  content: string;
  created_at: string;
  updated_at: string;
}

export interface ChatRequest {
  question: string;
  conversation_id?: string | null;
  mode: RetrievalMode;
  selected_source_ids: string[];
  top_k?: number | null;
}

export interface Folder {
  id: string;
  name: string;
  created_at: string;
  updated_at: string;
  notebook_count: number;
}
