"use client";

import { Button } from "@/components/ui/button";

export default function ErrorPage({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="mx-auto grid max-w-xl justify-items-start gap-4 px-4 py-20">
      <h1 className="text-3xl font-semibold">Something went wrong</h1>
      <p className="text-muted">Please try again. If it keeps happening, check that the EnergyIQ server is running.</p>
      <Button onClick={reset}>Try again</Button>
    </div>
  );
}
