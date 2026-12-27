"use client";

import { ArrowLeft, ArrowRight, Check } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Alert, Spinner } from "@/components/ui/feedback";
import { api, ApiError } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { scenarios } from "@/lib/scenarios";
import { loadLatest, saveLatest } from "@/lib/storage";
import type { Appliance, Disco, Location } from "@/lib/types";
import { cn } from "@/lib/utils";
import { fromRequest, initialState, toRequest, validateStep, type StepError, type WizardState } from "@/lib/wizard";

import { LocationStep, PropertyStep, SolarStep, UsageStep } from "./steps";

const FALLBACK_LOCATIONS: Location[] = [
  { city: "Lahore", province: "Punjab", latitude: 31.5204, longitude: 74.3587, disco: "LESCO", climate_zone: "composite" },
];

export function Wizard() {
  const { dict, t, lang } = useI18n();
  const router = useRouter();
  const params = useSearchParams();
  const [state, setState] = useState<WizardState>(initialState);
  const [step, setStep] = useState(0);
  const [error, setError] = useState<StepError>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [locations, setLocations] = useState<Location[]>(FALLBACK_LOCATIONS);
  const [appliances, setAppliances] = useState<Appliance[]>([]);
  const [discos, setDiscos] = useState<Disco[]>([]);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    Promise.all([api.locations(), api.appliances(), api.discos()]).then(
      ([l, a, d]) => {
        setLocations(l);
        setAppliances(a);
        setDiscos(d);
      },
      () => setSubmitError(dict.home.statusOffline),
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps -- load the catalog once
  }, []);

  useEffect(() => {
    const scenario = scenarios.find((s) => s.id === params.get("scenario"));
    const edit = params.get("edit") ? loadLatest()?.request : undefined;
    const source = scenario?.request ?? edit;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- prefill from the URL once
    if (source) setState(fromRequest(source));
  }, [params]);

  const update = (patch: Partial<WizardState>) => {
    setState((s) => ({ ...s, ...patch }));
    setError(null);
  };

  const goTo = (next: number) => {
    setStep(next);
    requestAnimationFrame(() => heading.current?.focus());
  };

  const next = () => {
    const problem = validateStep(step, state);
    if (problem) return setError(problem);
    goTo(step + 1);
  };

  const run = async () => {
    for (let s = 0; s < 4; s++) {
      const problem = validateStep(s, state);
      if (problem) {
        goTo(s);
        return setError(problem);
      }
    }
    setRunning(true);
    setSubmitError(null);
    try {
      const result = await api.analyze(toRequest(state));
      saveLatest(result);
      router.push(result.id ? `/results/${result.id}` : "/results/latest");
    } catch (e) {
      setSubmitError(e instanceof ApiError ? e.message : dict.common.error);
      setRunning(false);
    }
  };

  const titles = [dict.wizard.location.title, dict.wizard.property.title, dict.wizard.usage.title, dict.wizard.solar.title];
  const stepProps = { state, update, error };

  return (
    <div className="mx-auto grid max-w-4xl gap-6 px-4 py-10 md:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm text-muted">{t(dict.wizard.stepOf, { n: step + 1, total: 4 })}</p>
          <h1 className="mt-1 text-3xl font-semibold outline-none" ref={heading} tabIndex={-1}>
            {titles[step]}
          </h1>
        </div>
        <label className="grid gap-1 text-sm">
          <span className="text-muted">{dict.wizard.scenarios}</span>
          <select
            className="h-9 rounded-lg border border-border bg-surface px-2 text-sm"
            onChange={(e) => {
              const s = scenarios.find((x) => x.id === e.target.value);
              if (s) {
                setState(fromRequest(s.request));
                setError(null);
              }
            }}
            value=""
          >
            <option value="">—</option>
            {scenarios.map((s) => (
              <option key={s.id} value={s.id}>
                {s.label[lang]}
              </option>
            ))}
          </select>
        </label>
      </div>

      <ol aria-label={dict.wizard.title} className="grid grid-cols-4 gap-2">
        {dict.wizard.steps.map((label, i) => (
          <li key={label}>
            <button
              aria-current={i === step ? "step" : undefined}
              className={cn(
                "flex w-full flex-col gap-2 text-start text-xs font-medium",
                i <= step ? "text-primary-strong" : "text-muted",
              )}
              disabled={i > step}
              onClick={() => goTo(i)}
              type="button"
            >
              <span className={cn("h-1.5 rounded-full", i <= step ? "bg-primary" : "bg-border")} />
              <span className="flex items-center gap-1">
                {i < step && <Check aria-hidden className="h-3 w-3" />}
                {label}
              </span>
            </button>
          </li>
        ))}
      </ol>

      <Card>
        <CardContent className="pt-6">
          {step === 0 && <LocationStep {...stepProps} discos={discos} locations={locations} />}
          {step === 1 && <PropertyStep {...stepProps} />}
          {step === 2 && <UsageStep {...stepProps} appliances={appliances} />}
          {step === 3 && <SolarStep {...stepProps} />}
        </CardContent>
      </Card>

      {submitError && <Alert>{submitError}</Alert>}

      <div className="flex items-center justify-between gap-3">
        <Button disabled={step === 0 || running} onClick={() => goTo(step - 1)} variant="outline">
          <ArrowLeft aria-hidden className="h-4 w-4 rtl:rotate-180" />
          {dict.wizard.back}
        </Button>
        {step < 3 ? (
          <Button onClick={next}>
            {dict.wizard.next}
            <ArrowRight aria-hidden className="h-4 w-4 rtl:rotate-180" />
          </Button>
        ) : (
          <Button disabled={running} onClick={run} size="lg" variant="sun">
            {running ? <Spinner className="text-current" label={dict.wizard.running} /> : dict.wizard.run}
          </Button>
        )}
      </div>
    </div>
  );
}
