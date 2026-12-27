import * as React from "react";
import { AlertTriangle, Loader2 } from "lucide-react";

import { cn } from "@/lib/utils";

export function Spinner({ label, className }: { label?: string; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-2 text-sm text-muted", className)} role="status">
      <Loader2 aria-hidden className="h-4 w-4 animate-spin" />
      {label}
    </span>
  );
}

export function Alert({
  children,
  tone = "danger",
  className,
}: {
  children: React.ReactNode;
  tone?: "danger" | "info" | "sun";
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex items-start gap-3 rounded-lg border p-3 text-sm",
        tone === "danger" && "border-danger/40 bg-danger/5 text-danger",
        tone === "info" && "border-border bg-surface-muted text-foreground",
        tone === "sun" && "border-sun/40 bg-sun-soft text-foreground",
        className,
      )}
      role={tone === "danger" ? "alert" : "status"}
    >
      {tone !== "info" && <AlertTriangle aria-hidden className="mt-0.5 h-4 w-4 shrink-0" />}
      <div>{children}</div>
    </div>
  );
}

export function Badge({ children, tone = "default" }: { children: React.ReactNode; tone?: "default" | "primary" | "sun" }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium",
        tone === "default" && "bg-surface-muted text-muted",
        tone === "primary" && "bg-primary-soft text-primary-strong",
        tone === "sun" && "bg-sun-soft text-foreground",
      )}
    >
      {children}
    </span>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cn("animate-pulse rounded-lg bg-surface-muted", className)} />;
}
