"use client";

import { deleteDocument } from "@/lib/api";
import type { DocumentItem } from "@/lib/types";
import { EmptyState } from "@/components/ui/States";

const STATUS_STYLES: Record<DocumentItem["status"], string> = {
  processing: "bg-yellow text-ink",
  ready: "bg-ink text-paper",
  failed: "bg-coral text-ink",
};

export function DocumentList({
  documents,
  onChanged,
}: {
  documents: DocumentItem[];
  onChanged: () => void;
}) {
  if (documents.length === 0) {
    return (
      <EmptyState
        title="No documents yet"
        description="Upload a file or paste notes above to start building your knowledge base."
      />
    );
  }

  async function handleDelete(id: string) {
    if (!confirm("Delete this document and all its chunks?")) return;
    await deleteDocument(id);
    onChanged();
  }

  return (
    <ul className="flex flex-col gap-4">
      {documents.map((doc) => (
        <li key={doc.id} className="card-brutal flex items-center justify-between gap-4 p-4">
          <div className="min-w-0">
            <p className="truncate font-display font-bold">{doc.title}</p>
            <p className="mt-1 text-xs font-medium uppercase tracking-wide text-ink/60">
              {doc.source_type === "upload" ? "Uploaded file" : "Pasted notes"} · {doc.chunk_count} chunk
              {doc.chunk_count === 1 ? "" : "s"} · {new Date(doc.created_at).toLocaleString()}
            </p>
            {doc.status === "failed" && doc.error_message && (
              <p className="mt-2 border-2 border-ink bg-coral px-2 py-1 text-xs font-medium text-ink">
                {doc.error_message}
              </p>
            )}
          </div>
          <div className="flex shrink-0 items-center gap-3">
            <span className={`pill ${STATUS_STYLES[doc.status]}`}>{doc.status}</span>
            <button
              onClick={() => handleDelete(doc.id)}
              className="rounded-full border-2 border-ink bg-surface px-3 py-1 font-display text-xs font-bold uppercase tracking-wide transition-all hover:-translate-y-0.5 hover:bg-coral"
            >
              Delete
            </button>
          </div>
        </li>
      ))}
    </ul>
  );
}
