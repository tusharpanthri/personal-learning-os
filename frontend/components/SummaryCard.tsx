import type { SummaryContent } from "@/lib/types";

export function SummaryCard({ content }: { content: SummaryContent }) {
  return (
    <div className="card-brutal p-5">
      <h3 className="pill mb-3 bg-yellow">Summary</h3>
      <p className="text-sm text-ink/80">{content.summary}</p>
      {content.key_points?.length > 0 && (
        <ul className="mt-4 flex flex-col gap-2">
          {content.key_points.map((point, i) => (
            <li key={i} className="flex items-start gap-2 text-sm text-ink/80">
              <span className="mt-1 h-2 w-2 shrink-0 rotate-45 border border-ink bg-coral" />
              {point}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
