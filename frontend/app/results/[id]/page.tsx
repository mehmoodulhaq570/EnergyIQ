"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { Dashboard } from "@/components/dashboard/dashboard";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/feedback";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { loadLatest, saveLatest } from "@/lib/storage";
import type { AnalysisResponse } from "@/lib/types";

type State = { status: "loading" } | { status: "ready"; analysis: AnalysisResponse } | { status: "missing"; message: string };

export default function ResultsPage() {
  const { id } = useParams<{ id: string }>();
  const { dict } = useI18n();
  const auth = useAuth();
  const [state, setState] = useState<State>({ status: "loading" });

  useEffect(() => {
    const latest = loadLatest();
    if (id === "latest" || (latest && latest.id === id)) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- read the report kept in this browser
      setState(latest ? { status: "ready", analysis: latest } : { status: "missing", message: dict.results.none });
      return;
    }
    if (!auth.ready) return;
    let active = true;
    api.getAnalysis(id).then(
      (analysis) => {
        if (!active) return;
        saveLatest(analysis);
        setState({ status: "ready", analysis });
      },
      (e) => active && setState({ status: "missing", message: e instanceof ApiError && e.status !== 404 ? e.message : dict.results.notFound }),
    );
    return () => {
      active = false;
    };
  }, [id, auth.ready, dict.results.none, dict.results.notFound]);

  if (state.status === "loading") {
    return (
      <div className="mx-auto max-w-7xl px-4 py-16 md:px-8">
        <Spinner label={dict.results.loading} />
      </div>
    );
  }
  if (state.status === "missing") {
    return (
      <div className="mx-auto grid max-w-xl justify-items-start gap-4 px-4 py-16">
        <h1 className="text-2xl font-semibold">{state.message}</h1>
        <Button asChild>
          <Link href="/analyze">{dict.results.startOne}</Link>
        </Button>
      </div>
    );
  }
  return <Dashboard analysis={state.analysis} />;
}
