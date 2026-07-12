"use client";

import { useState } from "react";
import type { QuizContent } from "@/lib/types";

export function QuizCard({ content }: { content: QuizContent }) {
  const [selected, setSelected] = useState<Record<number, number>>({});

  function choose(questionIndex: number, choiceIndex: number) {
    setSelected((prev) => ({ ...prev, [questionIndex]: choiceIndex }));
  }

  return (
    <div className="card-brutal p-5">
      <h3 className="pill mb-4 bg-coral">Quiz</h3>
      <div className="flex flex-col gap-6">
        {content.questions?.map((q, qi) => {
          const picked = selected[qi];
          const answered = picked !== undefined;
          return (
            <div key={qi}>
              <p className="mb-2 font-display text-sm font-bold">
                {qi + 1}. {q.question}
              </p>
              <div className="flex flex-col gap-2">
                {q.choices.map((choice, ci) => {
                  const isCorrect = ci === q.correct_index;
                  const isPicked = picked === ci;
                  let style = "border-ink bg-surface";
                  if (answered && isCorrect) style = "border-ink bg-yellow";
                  else if (answered && isPicked && !isCorrect) style = "border-ink bg-coral";

                  return (
                    <button
                      key={ci}
                      onClick={() => choose(qi, ci)}
                      disabled={answered}
                      className={`rounded border-2 px-3 py-2 text-left text-sm font-medium transition-all disabled:cursor-default ${
                        !answered ? "hover:-translate-y-0.5 hover:shadow-brutal-sm" : ""
                      } ${style}`}
                    >
                      {choice}
                    </button>
                  );
                })}
              </div>
              {answered && (
                <p className="mt-2 border-l-4 border-ink pl-3 text-xs text-ink/70">{q.explanation}</p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
