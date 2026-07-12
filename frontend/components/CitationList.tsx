"use client";

import { useState } from "react";
import type { Citation } from "@/lib/types";

export function CitationList({ citations }: { citations: Citation[] }) {
  const [open, setOpen] = useState(false);

  if (citations.length === 0) return null;

  return (
    <div className="mt-3">
      <button
        onClick={() => setOpen((v) => !v)}
        className="pill bg-paper hover:-translate-y-0.5"
      >
        {open ? "Hide" : "Show"} {citations.length} source{citations.length === 1 ? "" : "s"}
      </button>
      {open && (
        <ol className="mt-2 flex flex-col gap-2">
          {citations.map((c, i) => (
            <li key={c.chunk_id} className="border-2 border-ink bg-paper p-2 text-xs">
              <div className="mb-1 flex items-center justify-between gap-2">
                <span className="font-display font-bold">
                  [{i + 1}] {c.document_title}
                </span>
                <span className="shrink-0 font-display font-bold text-ink/60">
                  {Math.round(c.similarity * 100)}% match
                </span>
              </div>
              <p className="text-ink/70">{c.snippet}…</p>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
