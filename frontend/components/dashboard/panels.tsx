"use client";

import { BatteryCharging, Clock, Leaf, PiggyBank, Receipt, SunMedium, Zap } from "lucide-react";
import type { ReactNode } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, Badge } from "@/components/ui/feedback";
import { num, percent, pkr, years } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import type { AnalysisResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

import { DataTable } from "./chart-card";

type Props = { analysis: AnalysisResponse };

function Kpi({ icon, label, value, sub, tone }: { icon: ReactNode; label: string; value: string; sub?: string; tone?: "primary" | "sun" }) {
  return (
    <div className="card rounded-xl border border-border bg-surface p-4">
      <div className="flex items-center gap-2 text-sm text-muted">
        <span className={cn("text-muted", tone === "primary" && "text-primary", tone === "sun" && "text-sun")}>{icon}</span>
        {label}
      </div>
      <div className="num mt-2 text-2xl font-semibold">{value}</div>
      {sub && <div className="mt-1 text-xs text-muted">{sub}</div>}
    </div>
  );
}

export function KpiRow({ analysis }: Props) {
  const { dict } = useI18n();
  const k = dict.results.kpis;
  const u = dict.results.units;
  const rec = analysis.recommendation;
  const iconCls = "h-4 w-4";
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
      <Kpi icon={<Zap aria-hidden className={iconCls} />} label={k.usage} sub={u.kwhMonth} value={num(analysis.consumption.estimated_monthly_kwh)} />
      <Kpi icon={<Receipt aria-hidden className={iconCls} />} label={k.bill} sub={`${dict.results.labels.yearly}: ${pkr(analysis.yearly_bill_pkr)}`} value={pkr(analysis.average_monthly_bill_pkr)} />
      <Kpi icon={<SunMedium aria-hidden className={iconCls} />} label={k.solar} sub={rec.battery_kwh > 0 ? `+ ${num(rec.battery_kwh, 1)} kWh` : undefined} tone="sun" value={`${num(rec.recommended_system_kw, 1)} kW`} />
      <Kpi icon={<PiggyBank aria-hidden className={iconCls} />} label={k.savings} tone="primary" value={pkr(rec.monthly_savings_pkr)} />
      <Kpi icon={<Clock aria-hidden className={iconCls} />} label={k.payback} sub={u.years} value={years(rec.payback_years)} />
      <Kpi icon={<Leaf aria-hidden className={iconCls} />} label={k.co2} sub={u.kgYear} tone="primary" value={num(rec.co2_avoided_kg_year)} />
    </div>
  );
}

export function BillPanel({ analysis }: Props) {
  const { dict, t } = useI18n();
  const l = dict.results.labels;
  const bill = analysis.bill;
  return (
    <Card>
      <CardHeader>
        <CardTitle>{dict.results.sections.bill}</CardTitle>
        <Badge>{bill.disco}</Badge>
      </CardHeader>
      <CardContent className="grid gap-4">
        <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
          <div>
            <dt className="text-muted">{l.slab}</dt>
            <dd className="font-medium">{bill.slab_label}</dd>
          </div>
          <div>
            <dt className="text-muted">{l.rate}</dt>
            <dd className="num font-medium">Rs. {num(bill.rate_pkr_per_kwh, 2)}</dd>
          </div>
          <div>
            <dt className="text-muted">{l.effective}</dt>
            <dd className="num font-medium">Rs. {num(bill.effective_rate_pkr_per_kwh, 2)}</dd>
          </div>
          <div>
            <dt className="text-muted">kWh</dt>
            <dd className="num font-medium">{num(bill.monthly_kwh)}</dd>
          </div>
        </dl>
        <table className="w-full text-sm">
          <caption className="sr-only">{dict.results.sections.bill}</caption>
          <tbody>
            {bill.line_items.map((item) => (
              <tr className="border-b border-border/60" key={item.key}>
                <th className="py-2 text-start font-normal" scope="row">
                  {item.label}{" "}
                  {item.status === "assumed" && <Badge tone="sun">{l.assumed}</Badge>}
                </th>
                <td className="num py-2 text-end">{pkr(item.amount_pkr)}</td>
              </tr>
            ))}
            <tr>
              <th className="py-2 text-start font-semibold" scope="row">
                {l.billTotal}
              </th>
              <td className="num py-2 text-end text-lg font-semibold">{pkr(bill.estimated_bill_pkr)}</td>
            </tr>
          </tbody>
        </table>
        {bill.slab_warning && (
          <Alert tone="sun">
            {t(l.slabWarning, {
              units: num(bill.slab_warning.units_to_next_slab),
              label: bill.slab_warning.next_slab_label,
              cost: pkr(bill.slab_warning.extra_cost_pkr),
            })}
          </Alert>
        )}
      </CardContent>
    </Card>
  );
}

export function AppliancePanel({ analysis }: Props) {
  const { dict } = useI18n();
  const items = [...analysis.consumption.appliance_breakdown].sort((a, b) => b.share_percent - a.share_percent);
  if (items.length === 0) return null;
  const max = items[0].share_percent || 1;
  return (
    <Card>
      <CardHeader>
        <CardTitle>{dict.results.sections.appliances}</CardTitle>
      </CardHeader>
      <CardContent>
        <ul className="grid gap-3">
          {items.map((a) => (
            <li className="grid gap-1" key={a.appliance_key}>
              <div className="flex justify-between gap-3 text-sm">
                <span>
                  {a.appliance_name} <span className="num text-muted">×{a.quantity}</span>
                </span>
                <span className="num text-muted">
                  {num(a.average_monthly_kwh)} kWh · {num(a.share_percent, 1)}%
                </span>
              </div>
              <div aria-hidden className="h-2 rounded-full bg-surface-muted">
                <div className="h-2 rounded-full bg-primary" style={{ width: `${(a.share_percent / max) * 100}%` }} />
              </div>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}

export function RecommendationPanel({ analysis }: Props) {
  const { dict } = useI18n();
  const l = dict.results.labels;
  const rec = analysis.recommendation;
  const stats: [string, string][] = [
    [l.cost, pkr(rec.system_cost_pkr)],
    [l.annualSavings, pkr(rec.annual_savings_pkr)],
    [l.npv, pkr(rec.npv_pkr)],
    [l.irr, rec.irr_percent == null ? "—" : `${num(rec.irr_percent, 1)}%`],
    [l.lifetime, pkr(rec.lifetime_savings_pkr)],
    [l.selfSufficiency, percent(rec.self_sufficiency)],
    [l.panels, num(rec.panel_count)],
    [l.roofNeeded, `${num(rec.roof_area_needed_m2)} m²`],
    [l.before, pkr(rec.current_monthly_bill_pkr)],
    [l.after, pkr(rec.estimated_bill_after_solar_pkr)],
  ];
  if (rec.battery_kwh > 0) stats.push([l.backup, `${num(rec.backup_hours, 1)} ${l.hours}`]);
  return (
    <Card className="border-primary/40">
      <CardHeader>
        <div>
          <CardTitle>{dict.results.sections.recommendation}</CardTitle>
          <p className="num mt-1 text-3xl font-semibold text-primary">
            {num(rec.recommended_system_kw, 1)} kW
            {rec.battery_kwh > 0 && <span className="text-xl text-muted"> + {num(rec.battery_kwh, 1)} kWh</span>}
          </p>
        </div>
        <Badge tone="primary">{dict.wizard.solar.goals[rec.goal as keyof typeof dict.wizard.solar.goals] ?? rec.goal}</Badge>
      </CardHeader>
      <CardContent className="grid gap-5">
        <dl className="grid grid-cols-2 gap-x-4 gap-y-3 text-sm sm:grid-cols-3">
          {stats.map(([label, value]) => (
            <div key={label}>
              <dt className="text-muted">{label}</dt>
              <dd className="num font-medium">{value}</dd>
            </div>
          ))}
        </dl>
        <div>
          <h3 className="mb-2 text-sm font-semibold">{dict.results.sections.why}</h3>
          <ul className="grid list-disc gap-1.5 ps-5 text-sm leading-6">
            {rec.reasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        </div>
      </CardContent>
    </Card>
  );
}

export function BatteryPanel({ analysis }: Props) {
  const { dict } = useI18n();
  const l = dict.results.labels;
  const options = analysis.recommendation.battery_options;
  if (options.length === 0) return null;
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <BatteryCharging aria-hidden className="h-4 w-4 text-primary" />
          {dict.results.sections.battery}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <DataTable
          caption={dict.results.sections.battery}
          table={{
            columns: ["kWh", l.cost, l.annualSavings, dict.results.kpis.payback, l.selfSufficiency, l.backup],
            rows: options.map((o) => [
              num(o.battery_kwh, 1),
              pkr(o.system_cost_pkr),
              pkr(o.annual_savings_pkr),
              years(o.payback_years),
              percent(o.self_sufficiency),
              `${num(o.backup_hours, 1)} ${l.hours}`,
            ]),
          }}
        />
      </CardContent>
    </Card>
  );
}

export function CostLoanPanel({ analysis }: Props) {
  const { dict } = useI18n();
  const l = dict.results.labels;
  const c = analysis.recommendation.cost_breakdown;
  const loan = analysis.recommendation.loan;
  const rows: [string, number][] = [
    [l.panels, c.panels_pkr],
    [l.inverter, c.inverter_pkr],
    [l.structure, c.structure_and_wiring_pkr],
    [l.installation, c.installation_pkr],
    ...(c.battery_pkr > 0 ? ([[l.battery, c.battery_pkr]] as [string, number][]) : []),
    [l.fixedCosts, c.fixed_costs_pkr],
  ];
  return (
    <Card>
      <CardHeader>
        <CardTitle>{dict.results.sections.costs}</CardTitle>
      </CardHeader>
      <CardContent className="grid gap-5">
        <table className="w-full text-sm">
          <tbody>
            {rows.map(([label, value]) => (
              <tr className="border-b border-border/60" key={label}>
                <th className="py-2 text-start font-normal" scope="row">
                  {label}
                </th>
                <td className="num py-2 text-end">{pkr(value)}</td>
              </tr>
            ))}
            <tr>
              <th className="py-2 text-start font-semibold" scope="row">
                {l.cost}
              </th>
              <td className="num py-2 text-end font-semibold">{pkr(c.total_pkr)}</td>
            </tr>
          </tbody>
        </table>
        {loan && (
          <div>
            <h3 className="mb-2 text-sm font-semibold">{dict.results.sections.loan}</h3>
            <dl className="grid grid-cols-2 gap-3 text-sm">
              {(
                [
                  [l.downPayment, loan.down_payment_pkr],
                  [l.principal, loan.principal_pkr],
                  [l.installment, loan.monthly_installment_pkr],
                  [l.markupTotal, loan.total_markup_pkr],
                  [dict.results.kpis.savings, loan.average_monthly_savings_pkr],
                  [l.monthlyNet, loan.monthly_net_pkr],
                ] as [string, number][]
              ).map(([label, value]) => (
                <div key={label}>
                  <dt className="text-muted">{label}</dt>
                  <dd className={cn("num font-medium", label === l.monthlyNet && value < 0 && "text-danger")}>{pkr(value)}</dd>
                </div>
              ))}
            </dl>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export function NotesPanel({ analysis }: Props) {
  const { dict } = useI18n();
  const f = analysis.solar_forecast;
  const assumptions = Object.entries(analysis.recommendation.assumptions ?? {});
  const notes = [
    ...(analysis.recommendation.notes ?? []),
    ...(analysis.notes ?? []),
    ...(analysis.bill.notes ?? []),
    ...(analysis.consumption.notes ?? []),
    ...(f.notes ?? []),
  ];
  const unique = Array.from(new Set(notes));
  return (
    <Card>
      <CardHeader>
        <CardTitle>{dict.results.sections.assumptions}</CardTitle>
        <Badge>
          {dict.results.labels.method}: {f.method}
          {f.model_version ? ` ${f.model_version}` : ""}
        </Badge>
      </CardHeader>
      <CardContent className="grid gap-3 text-sm">
        <p className="text-muted">
          {dict.results.labels.p10p90}:{" "}
          <span className="num">
            {num(f.annual_p10_kwh)}–{num(f.annual_p90_kwh)} kWh
          </span>
        </p>
        {assumptions.length > 0 && (
          <dl className="grid grid-cols-1 gap-x-6 gap-y-1 sm:grid-cols-2">
            {assumptions.map(([key, value]) => (
              <div className="flex justify-between gap-3 border-b border-border/60 py-1" key={key}>
                <dt className="text-muted">{key.replaceAll("_", " ")}</dt>
                <dd className="num">{typeof value === "number" ? num(value, 2) : value}</dd>
              </div>
            ))}
          </dl>
        )}
        <ul className="grid list-disc gap-1.5 ps-5 leading-6 text-muted">
          {unique.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}

export function ReadinessBadge({ analysis }: Props) {
  const { dict } = useI18n();
  const r = analysis.readiness;
  const tone = r.score >= 75 ? "primary" : r.score >= 50 ? "sun" : "default";
  return (
    <span title={[r.message, ...r.factors].join("\n")}>
      <Badge tone={tone}>
        {dict.results.readiness}: <span className="num ms-1">{r.score}/100</span>
      </Badge>
    </span>
  );
}
