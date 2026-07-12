export type DocumentStatus = "processing" | "ready" | "failed";

export interface DocumentItem {
  id: string;
  title: string;
  source_type: "upload" | "paste";
  original_filename: string | null;
  status: DocumentStatus;
  error_message: string | null;
  chunk_count: number;
  created_at: string;
}

export interface Citation {
  chunk_id: string;
  document_id: string;
  document_title: string;
  chunk_index: number;
  snippet: string;
  similarity: number;
}

export interface ChatMessageItem {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations: Citation[] | null;
  created_at: string;
}

export interface ChatSessionItem {
  id: string;
  title: string;
  created_at: string;
}

export interface QuizQuestion {
  question: string;
  choices: string[];
  correct_index: number;
  explanation: string;
}

export interface SummaryContent {
  summary: string;
  key_points: string[];
}

export interface QuizContent {
  questions: QuizQuestion[];
}

export interface StudyAidItem {
  id: string;
  document_id: string;
  kind: "summary" | "quiz";
  content: SummaryContent | QuizContent | Record<string, unknown>;
  created_at: string;
}

export type QueryStreamEvent =
  | { type: "session"; session_id: string }
  | { type: "citations"; citations: Citation[] }
  | { type: "token"; content: string }
  | { type: "done"; message_id: string }
  | { type: "error"; message: string };
