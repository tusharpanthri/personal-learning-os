"use client";

import { useEffect, useRef, useState } from "react";
import { listDocuments, streamQuery } from "@/lib/api";
import type { DocumentItem } from "@/lib/types";
import { ChatMessageBubble, type DisplayMessage } from "@/components/ChatMessageBubble";
import { EmptyState, ErrorState } from "@/components/ui/States";

export default function ChatPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [scopeIds, setScopeIds] = useState<string[]>([]);
  const [scopeOpen, setScopeOpen] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<DisplayMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [sending, setSending] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    listDocuments()
      .then((docs) => setDocuments(docs.filter((d) => d.status === "ready")))
      .catch((err) => setLoadError(err instanceof Error ? err.message : "Failed to load documents"));
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  function toggleScope(id: string) {
    setScopeIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || sending) return;

    const userMsg: DisplayMessage = { id: crypto.randomUUID(), role: "user", content: trimmed };
    const assistantId = crypto.randomUUID();
    const assistantMsg: DisplayMessage = { id: assistantId, role: "assistant", content: "", streaming: true };
    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setQuestion("");
    setSending(true);

    try {
      await streamQuery(
        { session_id: sessionId, question: trimmed, document_ids: scopeIds.length ? scopeIds : null },
        (event) => {
          if (event.type === "session") {
            setSessionId(event.session_id);
          } else if (event.type === "citations") {
            setMessages((prev) =>
              prev.map((m) => (m.id === assistantId ? { ...m, citations: event.citations } : m)),
            );
          } else if (event.type === "token") {
            setMessages((prev) =>
              prev.map((m) => (m.id === assistantId ? { ...m, content: m.content + event.content } : m)),
            );
          } else if (event.type === "done") {
            setMessages((prev) => prev.map((m) => (m.id === assistantId ? { ...m, streaming: false } : m)));
          } else if (event.type === "error") {
            setMessages((prev) =>
              prev.map((m) => (m.id === assistantId ? { ...m, streaming: false, error: event.message } : m)),
            );
          }
        },
      );
    } catch (err) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId
            ? { ...m, streaming: false, error: err instanceof Error ? err.message : "Request failed" }
            : m,
        ),
      );
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="flex h-[calc(100vh-10rem)] flex-col gap-4">
      <div>
        <h1 className="font-display text-4xl font-bold uppercase tracking-tight">Chat</h1>
        <p className="mt-2 max-w-2xl text-sm text-ink/70">
          Ask questions grounded in your ingested documents. Every answer cites the source chunks it used.
        </p>
      </div>

      {loadError && <ErrorState message={loadError} />}

      {documents.length > 0 && (
        <div className="card-brutal p-4 text-sm">
          <button onClick={() => setScopeOpen((v) => !v)} className="pill bg-paper hover:-translate-y-0.5">
            Scope: {scopeIds.length ? `${scopeIds.length} selected` : "all documents"}
          </button>
          {scopeOpen && (
            <div className="mt-3 flex flex-wrap gap-2">
              {documents.map((doc) => (
                <label
                  key={doc.id}
                  className={`cursor-pointer rounded-full border-2 border-ink px-3 py-1 text-xs font-bold uppercase tracking-wide transition-all ${
                    scopeIds.includes(doc.id) ? "bg-yellow shadow-brutal-sm" : "bg-surface hover:-translate-y-0.5"
                  }`}
                >
                  <input
                    type="checkbox"
                    className="hidden"
                    checked={scopeIds.includes(doc.id)}
                    onChange={() => toggleScope(doc.id)}
                  />
                  {doc.title}
                </label>
              ))}
            </div>
          )}
        </div>
      )}

      <div ref={scrollRef} className="card-brutal flex-1 space-y-4 overflow-y-auto p-4">
        {messages.length === 0 ? (
          <EmptyState
            title="No messages yet"
            description={
              documents.length === 0
                ? "Ingest a document in the Library first, then come back to ask about it."
                : "Ask a question about your ingested documents to get started."
            }
          />
        ) : (
          messages.map((m) => <ChatMessageBubble key={m.id} message={m} />)
        )}
      </div>

      <form onSubmit={handleSubmit} className="flex gap-3">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a question about your documents…"
          disabled={sending}
          className="input-brutal flex-1 disabled:opacity-50"
        />
        <button type="submit" disabled={sending || !question.trim()} className="btn-brutal bg-coral">
          {sending ? "Thinking…" : "Send"}
        </button>
      </form>
    </div>
  );
}
