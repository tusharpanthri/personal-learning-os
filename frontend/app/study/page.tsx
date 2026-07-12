"use client";

import { useEffect, useState } from "react";
import { createStudyAids, listDocuments, listStudyAids } from "@/lib/api";
import type { DocumentItem, QuizContent, StudyAidItem, SummaryContent } from "@/lib/types";
import { SummaryCard } from "@/components/SummaryCard";
import { QuizCard } from "@/components/QuizCard";
import { EmptyState, ErrorState, Spinner } from "@/components/ui/States";

export default function StudyPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [documentId, setDocumentId] = useState<string>("");
  const [aids, setAids] = useState<StudyAidItem[] | null>(null);
  const [wantSummary, setWantSummary] = useState(true);
  const [wantQuiz, setWantQuiz] = useState(true);
  const [quizCount, setQuizCount] = useState(5);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listDocuments()
      .then((docs) => {
        const ready = docs.filter((d) => d.status === "ready");
        setDocuments(ready);
        if (ready.length > 0) setDocumentId(ready[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load documents"));
  }, []);

  useEffect(() => {
    if (!documentId) return;
    setAids(null);
    listStudyAids(documentId)
      .then(setAids)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load study aids"));
  }, [documentId]);

  async function handleGenerate() {
    if (!documentId) return;
    const kinds = [wantSummary && "summary", wantQuiz && "quiz"].filter(Boolean) as string[];
    if (kinds.length === 0) {
      setError("Select at least one type of study aid to generate.");
      return;
    }
    setGenerating(true);
    setError(null);
    try {
      const created = await createStudyAids(documentId, kinds, quizCount);
      setAids((prev) => [...created, ...(prev ?? [])]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed");
    } finally {
      setGenerating(false);
    }
  }

  const summary = aids?.find((a) => a.kind === "summary");
  const quiz = aids?.find((a) => a.kind === "quiz");

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="font-display text-4xl font-bold uppercase tracking-tight">Study Aids</h1>
        <p className="mt-2 max-w-2xl text-sm text-ink/70">
          Generate a summary and quiz from any ingested document.
        </p>
      </div>

      {error && <ErrorState message={error} />}

      {documents.length === 0 ? (
        <EmptyState
          title="No ready documents"
          description="Ingest and wait for a document to finish processing in the Library first."
        />
      ) : (
        <>
          <div className="card-brutal flex flex-wrap items-end gap-5 p-5">
            <label className="flex flex-col gap-1 text-xs font-bold uppercase tracking-wide">
              Document
              <select
                value={documentId}
                onChange={(e) => setDocumentId(e.target.value)}
                className="input-brutal font-sans text-sm font-normal normal-case"
              >
                {documents.map((doc) => (
                  <option key={doc.id} value={doc.id}>
                    {doc.title}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex items-center gap-2 text-sm font-bold uppercase tracking-wide">
              <input
                type="checkbox"
                checked={wantSummary}
                onChange={(e) => setWantSummary(e.target.checked)}
                className="h-4 w-4 accent-coral"
              />
              Summary
            </label>

            <label className="flex items-center gap-2 text-sm font-bold uppercase tracking-wide">
              <input
                type="checkbox"
                checked={wantQuiz}
                onChange={(e) => setWantQuiz(e.target.checked)}
                className="h-4 w-4 accent-coral"
              />
              Quiz
            </label>

            {wantQuiz && (
              <label className="flex flex-col gap-1 text-xs font-bold uppercase tracking-wide">
                Questions
                <input
                  type="number"
                  min={1}
                  max={15}
                  value={quizCount}
                  onChange={(e) => setQuizCount(Number(e.target.value))}
                  className="input-brutal w-20 font-sans text-sm font-normal"
                />
              </label>
            )}

            <button onClick={handleGenerate} disabled={generating} className="btn-brutal bg-coral">
              {generating ? "Generating…" : "Generate"}
            </button>
          </div>

          {generating && <Spinner label="Generating study aids — this calls the LLM and can take a few seconds…" />}

          {aids === null && !generating ? (
            <Spinner label="Loading study aids…" />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {summary && <SummaryCard content={summary.content as SummaryContent} />}
              {quiz && <QuizCard content={quiz.content as QuizContent} />}
              {!summary && !quiz && !generating && (
                <EmptyState
                  title="No study aids yet"
                  description="Choose a type above and click Generate."
                />
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
