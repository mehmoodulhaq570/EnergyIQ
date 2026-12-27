"use client";

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { num, pkr, pkrShort } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import type { AnalysisResponse } from "@/lib/types";

import { axisStyle, ChartCard, tooltipStyle } from "./chart-card";

type Props = { analysis: AnalysisResponse };

const grid = <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="3 3" vertical={false} />;

export function ConsumptionChart({ analysis }: Props) {
  const { dict, lang } = useI18n();
  const c = analysis.consumption;
  const months = dict.common.months;
  const data = c.monthly_profile.map((m, i) => ({ month: months[i], kwh: m.kwh, reading: m.source === "reading" }));
  return (
    <ChartCard
      summary={`${dict.results.labels.peak}: ${c.peak_month} ${num(c.peak_month_kwh)} kWh. ${dict.results.labels.low}: ${c.low_month} ${num(c.low_month_kwh)} kWh.`}
      table={{ columns: [dict.results.labels.month, "kWh"], rows: data.map((d) => [d.month, num(d.kwh)]) }}
      title={dict.results.sections.consumption}
    >
      <ResponsiveContainer>
        <BarChart data={data} margin={{ left: 0, right: 8 }}>
          {grid}
          <XAxis dataKey="month" reversed={lang === "ur"} tick={axisStyle} tickLine={false} />
          <YAxis orientation={lang === "ur" ? "right" : "left"} tick={axisStyle} tickLine={false} width={48} />
          <Tooltip {...tooltipStyle} formatter={(v) => [`${num(Number(v))} kWh`, dict.results.labels.load]} />
          <ReferenceLine stroke="var(--sun)" strokeDasharray="4 4" y={c.estimated_monthly_kwh} />
          <Bar dataKey="kwh" fill="var(--chart-1)" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function BillMonthsChart({ analysis }: Props) {
  const { dict, lang } = useI18n();
  const months = dict.common.months;
  const data = analysis.recommendation.monthly_detail.map((m, i) => ({
    month: months[i],
    before: m.bill_before_pkr,
    after: m.bill_after_pkr,
  }));
  const l = dict.results.labels;
  return (
    <ChartCard
      summary={`${l.yearly}: ${pkr(analysis.yearly_bill_pkr)}.`}
      table={{ columns: [l.month, l.before, l.after], rows: data.map((d) => [d.month, pkr(d.before), pkr(d.after)]) }}
      title={dict.results.sections.billMonths}
    >
      <ResponsiveContainer>
        <BarChart data={data} margin={{ left: 8, right: 8 }}>
          {grid}
          <XAxis dataKey="month" reversed={lang === "ur"} tick={axisStyle} tickLine={false} />
          <YAxis orientation={lang === "ur" ? "right" : "left"} tick={axisStyle} tickFormatter={(v) => pkrShort(v).replace("Rs. ", "")} tickLine={false} width={60} />
          <Tooltip {...tooltipStyle} formatter={(v, name) => [pkr(Number(v)), name === "before" ? l.before : l.after]} />
          <Legend formatter={(v) => (v === "before" ? l.before : l.after)} wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="before" fill="var(--chart-5)" radius={[4, 4, 0, 0]} />
          <Bar dataKey="after" fill="var(--chart-1)" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function SolarVsDemandChart({ analysis }: Props) {
  const { dict, lang } = useI18n();
  const months = dict.common.months;
  const l = dict.results.labels;
  const forecast = analysis.solar_forecast.monthly_forecast;
  const data = analysis.recommendation.monthly_detail.map((m, i) => ({
    month: months[i],
    load: m.load_kwh,
    selfUse: m.self_consumed_kwh,
    exported: m.exported_kwh,
    generation: m.generation_kwh,
    range: [forecast[i]?.p10_kwh ?? m.generation_kwh, forecast[i]?.p90_kwh ?? m.generation_kwh],
  }));
  return (
    <ChartCard
      summary={`${l.generation}: ${num(analysis.recommendation.expected_generation_kwh)} kWh / month. ${l.load}: ${num(analysis.consumption.estimated_monthly_kwh)} kWh / month.`}
      table={{
        columns: [l.month, l.load, l.generation, l.selfUse, l.exported],
        rows: data.map((d) => [d.month, num(d.load), num(d.generation), num(d.selfUse), num(d.exported)]),
      }}
      title={dict.results.sections.solar}
    >
      <ResponsiveContainer>
        <ComposedChart data={data} margin={{ left: 0, right: 8 }}>
          {grid}
          <XAxis dataKey="month" reversed={lang === "ur"} tick={axisStyle} tickLine={false} />
          <YAxis orientation={lang === "ur" ? "right" : "left"} tick={axisStyle} tickLine={false} width={48} />
          <Tooltip
            {...tooltipStyle}
            formatter={(v, name) => {
              const labels: Record<string, string> = { load: l.load, selfUse: l.selfUse, exported: l.exported, generation: l.generation, range: l.p10p90 };
              const value = Array.isArray(v) ? `${num(Number(v[0]))}–${num(Number(v[1]))}` : num(Number(v));
              return [`${value} kWh`, labels[String(name)] ?? String(name)];
            }}
          />
          <Legend
            formatter={(v) => ({ load: l.load, selfUse: l.selfUse, exported: l.exported, generation: l.generation, range: l.p10p90 })[v as string] ?? v}
            wrapperStyle={{ fontSize: 12 }}
          />
          <Area dataKey="range" fill="var(--chart-2)" fillOpacity={0.15} stroke="none" type="monotone" />
          <Bar dataKey="selfUse" fill="var(--chart-1)" stackId="solar" />
          <Bar dataKey="exported" fill="var(--chart-2)" radius={[4, 4, 0, 0]} stackId="solar" />
          <Line dataKey="load" dot={false} stroke="var(--chart-3)" strokeWidth={2.5} type="monotone" />
        </ComposedChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function CandidatesChart({ analysis }: Props) {
  const { dict } = useI18n();
  const l = dict.results.labels;
  const rec = analysis.recommendation;
  const data = rec.candidates.map((c) => ({ kw: c.system_capacity_kw, savings: c.annual_savings_pkr, npv: c.npv_pkr, payback: c.payback_years }));
  return (
    <ChartCard
      summary={`${l.recommended}: ${rec.recommended_system_kw} kW.`}
      table={{
        columns: [l.kw, l.cost, l.annualSavings, dict.results.kpis.payback, l.npv],
        rows: rec.candidates.map((c) => [
          `${c.system_capacity_kw}${c.system_capacity_kw === rec.recommended_system_kw ? " ★" : ""}`,
          pkr(c.system_cost_pkr),
          pkr(c.annual_savings_pkr),
          c.payback_years == null ? "—" : c.payback_years.toFixed(1),
          pkrShort(c.npv_pkr),
        ]),
      }}
      title={dict.results.sections.candidates}
    >
      <ResponsiveContainer>
        <LineChart data={data} margin={{ left: 8, right: 8 }}>
          {grid}
          <XAxis dataKey="kw" tick={axisStyle} tickLine={false} type="number" domain={["dataMin", "dataMax"]} unit=" kW" />
          <YAxis tick={axisStyle} tickFormatter={(v) => pkrShort(v).replace("Rs. ", "")} tickLine={false} width={64} />
          <Tooltip
            {...tooltipStyle}
            formatter={(v, name) => [pkr(Number(v)), name === "npv" ? l.npv : l.annualSavings]}
            labelFormatter={(v) => `${v} kW`}
          />
          <Legend formatter={(v) => (v === "npv" ? l.npv : l.annualSavings)} wrapperStyle={{ fontSize: 12 }} />
          <ReferenceLine stroke="var(--sun)" strokeDasharray="4 4" x={rec.recommended_system_kw} />
          <Line dataKey="npv" dot={false} stroke="var(--chart-1)" strokeWidth={2.5} />
          <Line dataKey="savings" dot={false} stroke="var(--chart-3)" strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function CashFlowChart({ analysis }: Props) {
  const { dict } = useI18n();
  const l = dict.results.labels;
  const flows = analysis.recommendation.cash_flow;
  return (
    <ChartCard
      summary={`${l.lifetime}: ${pkr(analysis.recommendation.lifetime_savings_pkr)}.`}
      table={{
        columns: ["#", l.annualSavings, l.cost, l.net, l.cumulative],
        rows: flows.map((f) => [f.year, pkr(f.savings_pkr), pkr(f.costs_pkr), pkr(f.net_pkr), pkr(f.cumulative_pkr)]),
      }}
      title={dict.results.sections.cashflow}
    >
      <ResponsiveContainer>
        <AreaChart data={flows} margin={{ left: 8, right: 8 }}>
          {grid}
          <XAxis dataKey="year" tick={axisStyle} tickLine={false} />
          <YAxis tick={axisStyle} tickFormatter={(v) => pkrShort(v).replace("Rs. ", "")} tickLine={false} width={64} />
          <Tooltip {...tooltipStyle} formatter={(v) => [pkr(Number(v)), l.cumulative]} labelFormatter={(v) => `${dict.results.units.years}: ${v}`} />
          <ReferenceLine stroke="var(--muted)" y={0} />
          <Area dataKey="cumulative_pkr" fill="var(--chart-1)" fillOpacity={0.2} stroke="var(--chart-1)" strokeWidth={2} type="monotone" />
        </AreaChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}
