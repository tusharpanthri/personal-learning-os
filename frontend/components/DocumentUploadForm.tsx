"use client";

import { useRef, useState } from "react";
import { pasteDocument, uploadDocument } from "@/lib/api";

export function DocumentUploadForm({ onIngested }: { onIngested: () => void }) {
  const [mode, setMode] = useState<"upload" | "paste">("upload");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    const file = fileInputRef.current?.files?.[0];
    if (!file) {
      setError("Choose a .pdf, .txt, or .md file first.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await uploadDocument(file);
      if (fileInputRef.current) fileInputRef.current.value = "";
      onIngested();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setSubmitting(false);
    }
  }

  async function handlePaste(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim() || !content.trim()) {
      setError("Both a title and some content are required.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await pasteDocument(title.trim(), content);
      setTitle("");
      setContent("");
      onIngested();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="card-brutal p-6">
      <div className="mb-5 flex gap-2">
        <button
          onClick={() => setMode("upload")}
          className={`rounded-full border-2 border-ink px-4 py-1.5 font-display text-sm font-bold uppercase tracking-wide transition-all ${
            mode === "upload" ? "bg-yellow shadow-brutal-sm" : "bg-surface hover:-translate-y-0.5"
          }`}
        >
          Upload file
        </button>
        <button
          onClick={() => setMode("paste")}
          className={`rounded-full border-2 border-ink px-4 py-1.5 font-display text-sm font-bold uppercase tracking-wide transition-all ${
            mode === "paste" ? "bg-yellow shadow-brutal-sm" : "bg-surface hover:-translate-y-0.5"
          }`}
        >
          Paste notes
        </button>
      </div>

      {mode === "upload" ? (
        <form onSubmit={handleUpload} className="flex flex-wrap items-center gap-4">
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt,.md"
            className="text-sm file:mr-3 file:rounded-full file:border-2 file:border-ink file:bg-paper file:px-3 file:py-1.5 file:font-display file:text-xs file:font-bold file:uppercase"
          />
          <button type="submit" disabled={submitting} className="btn-brutal bg-coral">
            {submitting ? "Uploading…" : "Ingest"}
          </button>
        </form>
      ) : (
        <form onSubmit={handlePaste} className="flex flex-col gap-3">
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Title (e.g. Chapter 3 notes)"
            className="input-brutal"
          />
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Paste your notes here…"
            rows={5}
            className="input-brutal resize-none"
          />
          <button type="submit" disabled={submitting} className="btn-brutal self-start bg-coral">
            {submitting ? "Saving…" : "Ingest"}
          </button>
        </form>
      )}

      {error && (
        <p className="mt-4 border-2 border-ink bg-coral px-3 py-2 text-sm font-medium text-ink">{error}</p>
      )}
    </div>
  );
}
