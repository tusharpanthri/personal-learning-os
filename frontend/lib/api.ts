import type {
  ChatMessageItem,
  ChatSessionItem,
  DocumentItem,
  QueryStreamEvent,
  StudyAidItem,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      // response had no JSON body
    }
    throw new ApiError(detail, res.status);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export function listDocuments(): Promise<DocumentItem[]> {
  return fetch(`${API_BASE}/documents`, { cache: "no-store" }).then((r) => handle(r));
}

export function getDocument(id: string): Promise<DocumentItem> {
  return fetch(`${API_BASE}/documents/${id}`, { cache: "no-store" }).then((r) => handle(r));
}

export function uploadDocument(file: File): Promise<DocumentItem> {
  const form = new FormData();
  form.append("file", file);
  return fetch(`${API_BASE}/documents/upload`, { method: "POST", body: form }).then((r) => handle(r));
}

export function pasteDocument(title: string, content: string): Promise<DocumentItem> {
  return fetch(`${API_BASE}/documents/paste`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, content }),
  }).then((r) => handle(r));
}

export function deleteDocument(id: string): Promise<void> {
  return fetch(`${API_BASE}/documents/${id}`, { method: "DELETE" }).then((r) => handle(r));
}

export function listSessions(): Promise<ChatSessionItem[]> {
  return fetch(`${API_BASE}/sessions`, { cache: "no-store" }).then((r) => handle(r));
}

export function getSessionMessages(sessionId: string): Promise<ChatMessageItem[]> {
  return fetch(`${API_BASE}/sessions/${sessionId}/messages`, { cache: "no-store" }).then((r) => handle(r));
}

export function listStudyAids(documentId: string): Promise<StudyAidItem[]> {
  return fetch(`${API_BASE}/study-aids/${documentId}`, { cache: "no-store" }).then((r) => handle(r));
}

export function createStudyAids(
  documentId: string,
  kinds: string[],
  quizQuestionCount: number,
): Promise<StudyAidItem[]> {
  return fetch(`${API_BASE}/study-aids`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ document_id: documentId, kinds, quiz_question_count: quizQuestionCount }),
  }).then((r) => handle(r));
}

/**
 * Streams /query as newline-delimited JSON. Each parsed line is handed to onEvent
 * as soon as it arrives, so the UI can render tokens as they're generated.
 */
export async function streamQuery(
  payload: { session_id: string | null; question: string; document_ids?: string[] | null },
  onEvent: (event: QueryStreamEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${API_BASE}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });

  if (!res.ok || !res.body) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      // response had no JSON body
    }
    throw new ApiError(detail, res.status);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let newlineIndex: number;
    while ((newlineIndex = buffer.indexOf("\n")) !== -1) {
      const line = buffer.slice(0, newlineIndex).trim();
      buffer = buffer.slice(newlineIndex + 1);
      if (line) onEvent(JSON.parse(line) as QueryStreamEvent);
    }
  }
  if (buffer.trim()) {
    onEvent(JSON.parse(buffer.trim()) as QueryStreamEvent);
  }
}
