export function Spinner({ label }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 font-display text-sm font-bold uppercase tracking-wide text-ink">
      <span className="h-5 w-5 animate-spin rounded-full border-[3px] border-ink border-t-coral" />
      {label ?? "Loading…"}
    </div>
  );
}

export function EmptyState({ title, description }: { title: string; description?: string }) {
  return (
    <div className="rounded border-2 border-dashed border-ink bg-paper p-10 text-center">
      <p className="font-display text-lg font-bold uppercase tracking-wide">{title}</p>
      {description && <p className="mt-2 text-sm text-ink/70">{description}</p>}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="card-brutal bg-coral p-5">
      <p className="font-display text-base font-bold uppercase tracking-wide">Something went wrong</p>
      <p className="mt-1 text-sm text-ink/80">{message}</p>
      {onRetry && (
        <button onClick={onRetry} className="btn-brutal mt-4 bg-ink text-paper">
          Retry
        </button>
      )}
    </div>
  );
}
