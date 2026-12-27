"use client";

import { Trash2 } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Alert, Badge, Spinner } from "@/components/ui/feedback";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDate, num, pkr, years } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import type { AnalysisSummary } from "@/lib/types";

export default function HistoryPage() {
  const { dict, lang } = useI18n();
  const auth = useAuth();
  const [items, setItems] = useState<AnalysisSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!auth.ready || !auth.user) return;
    api.listAnalyses().then(setItems, () => setError(dict.common.error));
  }, [auth.ready, auth.user, dict.common.error]);

  const remove = async (id: string) => {
    if (!window.confirm(dict.history.confirmDelete)) return;
    try {
      await api.deleteAnalysis(id);
      setItems((list) => list?.filter((i) => i.id !== id) ?? null);
    } catch {
      setError(dict.common.error);
    }
  };

  return (
    <div className="mx-auto grid max-w-5xl gap-6 px-4 py-10 md:px-8">
      <h1 className="text-3xl font-semibold">{dict.history.title}</h1>
      {!auth.enabled || (auth.ready && !auth.user) ? (
        <Alert tone="info">
          {dict.history.signInNeeded}{" "}
          {auth.enabled && (
            <Link className="font-medium text-primary underline" href="/login">
              {dict.nav.signIn}
            </Link>
          )}
        </Alert>
      ) : error ? (
        <Alert>{error}</Alert>
      ) : items === null ? (
        <Spinner label={dict.common.loading} />
      ) : items.length === 0 ? (
        <p className="text-muted">{dict.history.empty}</p>
      ) : (
        <ul className="grid gap-3">
          {items.map((item) => (
            <li key={item.id}>
              <Card className="flex flex-wrap items-center justify-between gap-4 p-4">
                <div className="grid gap-1">
                  <Link className="font-semibold hover:underline" href={`/results/${item.id}`}>
                    {item.title}
                  </Link>
                  <div className="num flex flex-wrap gap-x-3 text-sm text-muted">
                    <span>{formatDate(item.created_at, lang === "ur" ? "ur-PK" : "en-PK")}</span>
                    <span>{num(item.monthly_kwh)} kWh</span>
                    <span>{pkr(item.monthly_bill_pkr)}</span>
                    <span>{num(item.recommended_kw, 1)} kW</span>
                    <span>
                      {dict.results.kpis.payback}: {years(item.payback_years)}
                    </span>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {item.shared && <Badge tone="primary">{dict.history.shared}</Badge>}
                  <Button asChild size="sm" variant="outline">
                    <Link href={`/results/${item.id}`}>{dict.history.open}</Link>
                  </Button>
                  <Button aria-label={`${dict.history.delete} ${item.title}`} onClick={() => remove(item.id)} size="icon" variant="danger">
                    <Trash2 aria-hidden className="h-4 w-4" />
                  </Button>
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
