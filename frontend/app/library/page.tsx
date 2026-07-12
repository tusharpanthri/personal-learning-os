"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { listDocuments } from "@/lib/api";
import type { DocumentItem } from "@/lib/types";
import { DocumentUploadForm } from "@/components/DocumentUploadForm";
import { DocumentList } from "@/components/DocumentList";
import { ErrorState, Spinner } from "@/components/ui/States";

export default function LibraryPage() {
  const [documents, setDocuments] = useState<DocumentItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const refresh = useCallback(async () => {
    try {
      const docs = await listDocuments();
      setDocuments(docs);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents");
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // Poll while any document is still being ingested, so status flips to
  // ready/failed without the user manually refreshing.
  useEffect(() => {
    const hasProcessing = documents?.some((d) => d.status === "processing") ?? false;
    if (hasProcessing && !pollRef.current) {
      pollRef.current = setInterval(refresh, 2500);
    }
    if (!hasProcessing && pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
      pollRef.current = null;
    };
  }, [documents, refresh]);

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="font-display text-4xl font-bold uppercase tracking-tight">Document Library</h1>
        <p className="mt-2 max-w-2xl text-sm text-ink/70">
          Ingest notes, PDFs, or articles. Once a document is "ready", you can ask questions about it
          in Chat or generate study aids.
        </p>
      </div>

      <DocumentUploadForm onIngested={refresh} />

      {error && <ErrorState message={error} onRetry={refresh} />}
      {!error && documents === null && <Spinner label="Loading documents…" />}
      {!error && documents !== null && <DocumentList documents={documents} onChanged={refresh} />}
    </div>
  );
}
