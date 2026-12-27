"use client";

import { useI18n } from "@/lib/i18n";

export function SiteFooter() {
  const { dict } = useI18n();
  return (
    <footer className="border-t border-border">
      <div className="mx-auto max-w-7xl px-4 py-6 text-xs text-muted md:px-8">{dict.footer}</div>
    </footer>
  );
}
