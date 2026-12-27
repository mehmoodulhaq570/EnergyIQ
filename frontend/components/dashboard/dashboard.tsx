"use client";

import { Check, Link2, MessageCircle, Pencil, Printer, Unlink } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Alert, Badge } from "@/components/ui/feedback";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDate } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import { saveLatest } from "@/lib/storage";
import type { AnalysisResponse } from "@/lib/types";

import { BillMonthsChart, CandidatesChart, CashFlowChart, ConsumptionChart, SolarVsDemandChart } from "./charts";
import { AppliancePanel, BatteryPanel, BillPanel, CostLoanPanel, KpiRow, NotesPanel, ReadinessBadge, RecommendationPanel } from "./panels";

export function Dashboard({ analysis, readOnly = false }: { analysis: AnalysisResponse; readOnly?: boolean }) {
  const { dict, lang } = useI18n();
  const auth = useAuth();
  const [shareToken, setShareToken] = useState(analysis.share_token ?? null);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const share = async () => {
    if (!analysis.id) return;
    try {
      const token = shareToken ?? (await api.share(analysis.id)).share_token;
      setShareToken(token);
      await navigator.clipboard?.writeText(`${window.location.origin}/shared/${token}`);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch {
      setError(dict.common.error);
    }
  };

  const unshare = async () => {
    if (!analysis.id) return;
    try {
      await api.unshare(analysis.id);
      setShareToken(null);
    } catch {
      setError(dict.common.error);
    }
  };

  const place = analysis.consumption.location_city ?? analysis.solar_forecast.location_city ?? "";

  return (
    <div className="mx-auto grid max-w-7xl gap-6 px-4 py-8 md:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold">{analysis.title ?? dict.results.title}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-muted">
            <span>{place}</span>
            {analysis.created_at && <span>· {formatDate(analysis.created_at, lang === "ur" ? "ur-PK" : "en-PK")}</span>}
            <ReadinessBadge analysis={analysis} />
            {!readOnly && (analysis.saved ? <Badge tone="primary">{dict.results.saved}</Badge> : auth.enabled && <Badge>{dict.results.notSaved}</Badge>)}
          </div>
        </div>
        {!readOnly && (
          <div className="no-print flex flex-wrap gap-2">
            <Button asChild variant="outline">
              <Link href="/analyze?edit=1">
                <Pencil aria-hidden className="h-4 w-4" />
                {dict.results.edit}
              </Link>
            </Button>
            <Button onClick={() => window.print()} variant="outline">
              <Printer aria-hidden className="h-4 w-4" />
              {dict.results.exportPdf}
            </Button>
            {analysis.saved && analysis.id && (
              <>
                <Button onClick={share} variant="outline">
                  {copied ? <Check aria-hidden className="h-4 w-4" /> : <Link2 aria-hidden className="h-4 w-4" />}
                  {copied ? dict.results.shared : dict.results.share}
                </Button>
                {shareToken && (
                  <Button onClick={unshare} variant="ghost">
                    <Unlink aria-hidden className="h-4 w-4" />
                    {dict.results.unshare}
                  </Button>
                )}
              </>
            )}
            <Button asChild>
              <Link href="/advisor" onClick={() => saveLatest(analysis)}>
                <MessageCircle aria-hidden className="h-4 w-4" />
                {dict.results.askAdvisor}
              </Link>
            </Button>
          </div>
        )}
      </div>

      {readOnly && <Alert tone="info">{dict.shared.readOnly}</Alert>}
      {error && <Alert>{error}</Alert>}

      <KpiRow analysis={analysis} />

      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <RecommendationPanel analysis={analysis} />
        <SolarVsDemandChart analysis={analysis} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <ConsumptionChart analysis={analysis} />
        <BillMonthsChart analysis={analysis} />
      </div>

      <div className="print-break grid gap-6 lg:grid-cols-2">
        <BillPanel analysis={analysis} />
        {analysis.consumption.appliance_breakdown.length > 0 ? <AppliancePanel analysis={analysis} /> : <CostLoanPanel analysis={analysis} />}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <CandidatesChart analysis={analysis} />
        <CashFlowChart analysis={analysis} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {analysis.consumption.appliance_breakdown.length > 0 && <CostLoanPanel analysis={analysis} />}
        <BatteryPanel analysis={analysis} />
      </div>

      <NotesPanel analysis={analysis} />
    </div>
  );
}
