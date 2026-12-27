export default function Loading() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-16 md:px-8" role="status">
      <div className="h-8 w-64 animate-pulse rounded-lg bg-surface-muted" />
      <div className="mt-6 grid gap-3 md:grid-cols-3">
        <div className="h-28 animate-pulse rounded-xl bg-surface-muted" />
        <div className="h-28 animate-pulse rounded-xl bg-surface-muted" />
        <div className="h-28 animate-pulse rounded-xl bg-surface-muted" />
      </div>
    </div>
  );
}
