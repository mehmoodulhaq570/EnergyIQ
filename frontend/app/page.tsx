"use client";

import { ArrowRight, Calculator, MessageCircle, Receipt, SunMedium } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

const icons = [Calculator, Receipt, SunMedium, MessageCircle];

export default function Home() {
  const { dict } = useI18n();
  const [online, setOnline] = useState<boolean | null>(null);

  useEffect(() => {
    api.health().then(
      () => setOnline(true),
      () => setOnline(false),
    );
  }, []);

  return (
    <div>
      <section className="relative overflow-hidden border-b border-border">
        <div
          aria-hidden
          className="pointer-events-none absolute -end-40 -top-40 h-[34rem] w-[34rem] rounded-full bg-sun/20 blur-3xl"
        />
        <div className="relative mx-auto grid max-w-7xl gap-10 px-4 py-16 md:px-8 md:py-24 lg:grid-cols-[1.2fr_1fr] lg:items-center">
          <div>
            <p className="mb-4 text-sm font-semibold text-primary">{dict.home.eyebrow}</p>
            <h1 className="text-4xl font-semibold leading-tight tracking-tight md:text-6xl">{dict.home.title}</h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-muted">{dict.home.lead}</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button asChild size="lg">
                <Link href="/analyze">
                  {dict.home.start}
                  <ArrowRight aria-hidden className="h-4 w-4 rtl:rotate-180" />
                </Link>
              </Button>
              <Button asChild size="lg" variant="outline">
                <Link href="/analyze?scenario=lahore-house">{dict.home.demo}</Link>
              </Button>
            </div>
            <p className="mt-6 flex items-center gap-2 text-sm text-muted" role="status">
              <span
                aria-hidden
                className={`h-2 w-2 rounded-full ${online === null ? "bg-border" : online ? "bg-primary" : "bg-danger"}`}
              />
              {online === null ? dict.common.loading : online ? dict.home.statusOnline : dict.home.statusOffline}
            </p>
          </div>

          <div aria-label={dict.home.example} className="relative grid gap-3 rounded-2xl border border-border bg-surface p-6" role="figure">
            <span className="absolute -top-3 start-6 rounded-full bg-sun-soft px-2 py-0.5 text-xs font-medium">{dict.home.example}</span>
            <div className="flex items-baseline justify-between">
              <span className="text-sm text-muted">{dict.results.kpis.bill}</span>
              <span className="num text-2xl font-semibold">Rs. 48,576</span>
            </div>
            <div className="h-2 rounded-full bg-surface-muted">
              <div className="h-2 w-full rounded-full bg-danger/70" />
            </div>
            <div className="flex items-baseline justify-between">
              <span className="text-sm text-muted">{dict.results.labels.after}</span>
              <span className="num text-2xl font-semibold text-primary">Rs. 18,457</span>
            </div>
            <div className="h-2 rounded-full bg-surface-muted">
              <div className="h-2 w-[38%] rounded-full bg-primary" />
            </div>
            <div className="mt-2 grid grid-cols-3 gap-3 text-center">
              {[
                ["9 kW", dict.results.kpis.solar],
                ["2.5", dict.results.kpis.payback],
                ["41%", dict.results.labels.selfSufficiency],
              ].map(([value, label]) => (
                <div className="rounded-lg bg-surface-muted p-3" key={label}>
                  <div className="num text-lg font-semibold">{value}</div>
                  <div className="text-xs text-muted">{label}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-16 md:px-8">
        <h2 className="text-2xl font-semibold">{dict.home.stepsTitle}</h2>
        <ol className="mt-8 grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {dict.home.steps.map(([title, body], i) => {
            const Icon = icons[i];
            return (
              <li className="rounded-xl border border-border bg-surface p-5" key={title}>
                <Icon aria-hidden className="h-6 w-6 text-primary" />
                <h3 className="mt-4 font-semibold">{title}</h3>
                <p className="mt-2 text-sm leading-6 text-muted">{body}</p>
              </li>
            );
          })}
        </ol>
        <p className="mt-8 rounded-xl bg-primary-soft p-4 text-sm text-primary-strong">{dict.home.trust}</p>
      </section>
    </div>
  );
}
