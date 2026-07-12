"use client";

import { CitationList } from "@/components/CitationList";
import type { Citation } from "@/lib/types";

export interface DisplayMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  streaming?: boolean;
  error?: string;
}

export function ChatMessageBubble({ message }: { message: DisplayMessage }) {
  const isUser = message.role === "user";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[75%] rounded border-2 border-ink px-4 py-3 text-sm shadow-brutal-sm ${
          isUser ? "bg-yellow text-ink" : "bg-surface text-ink"
        }`}
      >
        <p className="whitespace-pre-wrap">
          {message.content}
          {message.streaming && <span className="ml-0.5 inline-block animate-pulse">▍</span>}
        </p>
        {message.error && (
          <p className="mt-2 border-2 border-ink bg-coral px-2 py-1 text-xs font-medium text-ink">
            {message.error}
          </p>
        )}
        {!isUser && message.citations && <CitationList citations={message.citations} />}
      </div>
    </div>
  );
}
