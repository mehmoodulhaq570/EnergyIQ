"use client";

import { Send, ShieldCheck, Wrench } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Alert, Badge, Spinner } from "@/components/ui/feedback";
import { ApiError, streamAdvisor } from "@/lib/api";
import { num, pkr } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import { loadLatest } from "@/lib/storage";
import type { AnalysisResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

/** Human name for the provider id the backend reports. */
export function providerName(id: string, builtIn: string): string {
  const lower = id.toLowerCase();
  if (lower === "fallback") return builtIn;
  if (lower.startsWith("gemini")) return "Gemini";
  if (lower.startsWith("qwen") || lower.includes("dashscope")) return "Qwen";
  return id;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  provider?: string;
  replaced?: boolean;
  tools?: string[];
  pending?: boolean;
}

export function AdvisorChat() {
  const { dict, lang, t } = useI18n();
  const [analysis, setAnalysis] = useState<AnalysisResponse | null | undefined>(undefined);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const abort = useRef<AbortController | null>(null);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- read the report kept in this browser
    setAnalysis(loadLatest());
    return () => abort.current?.abort();
  }, []);

  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: "end" });
  }, [messages]);

  const ask = async (question: string) => {
    if (!analysis || !question.trim() || busy) return;
    const history = messages.filter((m) => !m.pending).map(({ role, content }) => ({ role, content }));
    setMessages((m) => [...m, { role: "user", content: question }, { role: "assistant", content: "", pending: true }]);
    setInput("");
    setBusy(true);
    setError(null);
    abort.current = new AbortController();

    const patchLast = (fn: (m: ChatMessage) => ChatMessage) =>
      setMessages((list) => [...list.slice(0, -1), fn(list[list.length - 1])]);

    try {
      await streamAdvisor(
        {
          question,
          context: analysis.advisor_context,
          history: history.slice(-8),
          language: lang,
          analysis_id: analysis.id ?? null,
          session_id: sessionId,
        },
        (event) => {
          if (event.event === "meta") patchLast((m) => ({ ...m, provider: event.provider }));
          else if (event.event === "token") patchLast((m) => ({ ...m, content: m.content + event.text }));
          else if (event.event === "done") {
            if (event.session_id) setSessionId(event.session_id);
            patchLast((m) => ({
              ...m,
              content: event.replace ? event.answer : m.content || event.answer,
              provider: event.provider,
              replaced: event.replace && !event.grounded ? true : event.replace,
              tools: event.tools_used,
              pending: false,
            }));
          }
        },
        abort.current.signal,
      );
      patchLast((m) => ({ ...m, pending: false }));
    } catch (e) {
      if ((e as Error).name === "AbortError") return;
      setMessages((list) => list.slice(0, -1));
      setError(e instanceof ApiError ? e.message : dict.common.error);
    } finally {
      setBusy(false);
    }
  };

  if (analysis === undefined) return <Spinner className="m-8" label={dict.common.loading} />;

  return (
    <div className="mx-auto grid max-w-3xl gap-5 px-4 py-8 md:px-8">
      <div>
        <h1 className="text-3xl font-semibold">{dict.advisor.title}</h1>
        <p className="mt-2 text-muted">{dict.advisor.intro}</p>
      </div>

      {!analysis ? (
        <Alert tone="info">
          {dict.advisor.needReport}{" "}
          <Link className="font-medium text-primary underline" href="/analyze">
            {dict.results.startOne}
          </Link>
        </Alert>
      ) : (
        <>
          <Card className="flex flex-wrap gap-x-5 gap-y-1 p-4 text-sm">
            <span>{analysis.advisor_context.location_city}</span>
            <span className="num">{num(analysis.consumption.estimated_monthly_kwh)} kWh</span>
            <span className="num">{pkr(analysis.average_monthly_bill_pkr)}</span>
            <span className="num">{num(analysis.recommendation.recommended_system_kw, 1)} kW</span>
          </Card>

          <div aria-live="polite" className="grid gap-4" role="log">
            {messages.map((m, i) => (
              <div className={cn("flex", m.role === "user" ? "justify-end" : "justify-start")} key={i}>
                <div
                  className={cn(
                    "max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-7",
                    m.role === "user" ? "bg-primary text-white dark:text-[#0e1411]" : "border border-border bg-surface",
                  )}
                >
                  {m.pending && !m.content ? (
                    <Spinner label={dict.advisor.thinking} />
                  ) : (
                    <div className="whitespace-pre-wrap">{m.content}</div>
                  )}
                  {m.role === "assistant" && !m.pending && (
                    <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted">
                      {m.provider && <span>{t(dict.advisor.provider, { provider: providerName(m.provider, dict.advisor.builtIn) })}</span>}
                      {m.tools && m.tools.length > 0 && (
                        <Badge>
                          <Wrench aria-hidden className="me-1 h-3 w-3" />
                          {dict.advisor.tools}
                        </Badge>
                      )}
                      {m.replaced && (
                        <Badge tone="sun">
                          <ShieldCheck aria-hidden className="me-1 h-3 w-3" />
                          {dict.advisor.replaced}
                        </Badge>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))}
            <div ref={bottom} />
          </div>

          {messages.length === 0 && (
            <div className="flex flex-wrap gap-2">
              {dict.advisor.suggestions.map((s) => (
                <Button key={s} onClick={() => ask(s)} size="sm" variant="outline">
                  {s}
                </Button>
              ))}
            </div>
          )}

          {error && <Alert>{error}</Alert>}

          <form
            className="sticky bottom-4 flex gap-2 rounded-xl border border-border bg-surface p-2 shadow-sm"
            onSubmit={(e) => {
              e.preventDefault();
              ask(input);
            }}
          >
            <label className="sr-only" htmlFor="advisor-input">
              {dict.advisor.placeholder}
            </label>
            <input
              className="h-10 flex-1 bg-transparent px-2 text-sm outline-none"
              dir="auto"
              id="advisor-input"
              maxLength={1000}
              onChange={(e) => setInput(e.target.value)}
              placeholder={dict.advisor.placeholder}
              value={input}
            />
            <Button aria-label={dict.advisor.send} disabled={busy || !input.trim()} size="icon" type="submit">
              <Send aria-hidden className="h-4 w-4 rtl:-scale-x-100" />
            </Button>
          </form>
        </>
      )}
    </div>
  );
}
