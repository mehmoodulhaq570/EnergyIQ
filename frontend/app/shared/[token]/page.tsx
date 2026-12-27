"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { Dashboard } from "@/components/dashboard/dashboard";
import { Spinner } from "@/components/ui/feedback";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { AnalysisResponse } from "@/lib/types";

export default function SharedPage() {
  const { token } = useParams<{ token: string }>();
  const { dict } = useI18n();
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    api.shared(token).then(setAnalysis, () => setMissing(true));
  }, [token]);

  if (missing) {
    return <h1 className="mx-auto max-w-xl px-4 py-16 text-2xl font-semibold">{dict.results.notFound}</h1>;
  }
  if (!analysis) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-16 md:px-8">
        <Spinner label={dict.results.loading} />
      </div>
    );
  }
  return <Dashboard analysis={{ ...analysis, title: analysis.title ?? dict.shared.title }} readOnly />;
}
