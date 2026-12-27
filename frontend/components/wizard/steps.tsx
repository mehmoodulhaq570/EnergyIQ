"use client";

import { Building2, Home, Plus, Store, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { Checkbox, Field, Input, NumberInput, Segmented, Select } from "@/components/ui/form";
import { useI18n } from "@/lib/i18n";
import type { Appliance, Disco, InputMode, Location } from "@/lib/types";
import type { StepError, WizardState } from "@/lib/wizard";

export interface StepProps {
  state: WizardState;
  update: (patch: Partial<WizardState>) => void;
  error: StepError;
}

export function LocationStep({ state, update, error, locations, discos }: StepProps & { locations: Location[]; discos: Disco[] }) {
  const { dict, t } = useI18n();
  const w = dict.wizard.location;
  const selected = locations.find((l) => l.city === state.city);
  return (
    <div className="grid gap-5">
      {!state.useCoords ? (
        <Field error={error === "city" ? dict.wizard.errors.city : undefined} label={w.city}>
          {(id, d) => (
            <Select aria-describedby={d} id={id} onChange={(e) => update({ city: e.target.value })} value={state.city}>
              {locations.map((l) => (
                <option key={l.city} value={l.city}>
                  {l.city} — {l.province}
                </option>
              ))}
            </Select>
          )}
        </Field>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          <Field error={error === "city" ? dict.wizard.errors.city : undefined} label={w.lat}>
            {(id, d) => (
              <NumberInput aria-describedby={d} id={id} max={37.5} min={23} onChange={(v) => update({ lat: v })} step="0.0001" value={state.lat} />
            )}
          </Field>
          <Field label={w.lon}>
            {(id) => <NumberInput id={id} max={77.5} min={60.5} onChange={(v) => update({ lon: v })} step="0.0001" value={state.lon} />}
          </Field>
        </div>
      )}
      <Checkbox checked={state.useCoords} label={w.usePoint} onChange={(v) => update({ useCoords: v })} />
      <Field label={w.company}>
        {(id) => (
          <Select id={id} onChange={(e) => update({ disco: e.target.value })} value={state.disco}>
            <option value="">{t(w.companyAuto, { code: selected?.disco ?? "—" })}</option>
            {discos.map((d) => (
              <option key={d.code} value={d.code}>
                {d.code} — {d.name}
              </option>
            ))}
          </Select>
        )}
      </Field>
    </div>
  );
}

export function PropertyStep({ state, update }: StepProps) {
  const { dict } = useI18n();
  const w = dict.wizard.property;
  return (
    <div className="grid gap-6">
      <Segmented
        columns={3}
        label={w.title}
        onChange={(v) => update({ propertyType: v })}
        options={[
          { value: "house", label: w.house, icon: <Home aria-hidden className="h-4 w-4" /> },
          { value: "apartment", label: w.apartment, icon: <Building2 aria-hidden className="h-4 w-4" /> },
          { value: "small_business", label: w.small_business, icon: <Store aria-hidden className="h-4 w-4" /> },
        ]}
        value={state.propertyType}
      />
      <Segmented
        label={w.phase}
        onChange={(v) => update({ phase: v })}
        options={[
          { value: "single", label: w.single },
          { value: "three", label: w.three },
        ]}
        value={state.phase}
      />
      {state.propertyType !== "small_business" && (
        <div className="grid gap-1.5">
          <Segmented
            columns={3}
            label={w.protected}
            onChange={(v) => update({ protectedChoice: v })}
            options={[
              { value: "auto", label: w.protectedAuto },
              { value: "yes", label: w.protectedYes },
              { value: "no", label: w.protectedNo },
            ]}
            value={state.protectedChoice}
          />
          <p className="text-xs text-muted">{w.protectedHelp}</p>
        </div>
      )}
      <Checkbox checked={state.filer} label={w.filer} onChange={(v) => update({ filer: v })} />
    </div>
  );
}

export function UsageStep({ state, update, error, appliances }: StepProps & { appliances: Appliance[] }) {
  const { dict, t } = useI18n();
  const w = dict.wizard.usage;
  const months = dict.common.months;
  const modes: InputMode[] = ["monthly_bill", "monthly_kwh", "history", "appliances"];

  const monthSelect = (
    <Field label={w.month}>
      {(id) => (
        <Select
          id={id}
          onChange={(e) => update({ referenceMonth: e.target.value ? Number(e.target.value) : null })}
          value={state.referenceMonth ?? ""}
        >
          <option value="">{w.monthTypical}</option>
          {months.map((m, i) => (
            <option key={m} value={i + 1}>
              {m}
            </option>
          ))}
        </Select>
      )}
    </Field>
  );

  return (
    <div className="grid gap-6">
      <Segmented
        columns={4}
        label={w.title}
        onChange={(v) => update({ mode: v })}
        options={modes.map((m) => ({ value: m, label: w.modes[m] }))}
        value={state.mode}
      />

      {state.mode === "monthly_bill" && (
        <div className="grid gap-4 sm:grid-cols-2">
          <Field error={error === "bill" ? dict.wizard.errors.bill : undefined} label={w.bill}>
            {(id, d) => <NumberInput aria-describedby={d} autoFocus id={id} min={1} onChange={(v) => update({ bill: v })} value={state.bill} />}
          </Field>
          {monthSelect}
        </div>
      )}

      {state.mode === "monthly_kwh" && (
        <div className="grid gap-4 sm:grid-cols-2">
          <Field error={error === "kwh" ? dict.wizard.errors.kwh : undefined} label={w.kwh}>
            {(id, d) => <NumberInput aria-describedby={d} autoFocus id={id} min={1} onChange={(v) => update({ kwh: v })} value={state.kwh} />}
          </Field>
          {monthSelect}
        </div>
      )}

      {state.mode === "history" && (
        <div className="grid gap-4">
          <p className="text-sm text-muted">{w.historyHelp}</p>
          <Segmented
            label=" "
            onChange={(v) => update({ historyKind: v })}
            options={[
              { value: "kwh", label: w.units },
              { value: "bill", label: w.amount },
            ]}
            value={state.historyKind}
          />
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {months.map((m, i) => (
              <Field key={m} label={m}>
                {(id) => (
                  <NumberInput
                    id={id}
                    min={0}
                    onChange={(v) => {
                      const history = [...state.history];
                      history[i] = v;
                      update({ history });
                    }}
                    value={state.history[i]}
                  />
                )}
              </Field>
            ))}
          </div>
          {error === "history" && (
            <p className="text-sm text-danger" role="alert">
              {dict.wizard.errors.history}
            </p>
          )}
        </div>
      )}

      {state.mode === "appliances" && (
        <AppliancePicker appliances={appliances} error={error} state={state} update={update} />
      )}

      {state.mode === "appliances" && (
        <p aria-live="polite" className="text-sm text-muted">
          {t(w.added, { n: state.appliances.length })}
        </p>
      )}
    </div>
  );
}

function AppliancePicker({ state, update, error, appliances }: StepProps & { appliances: Appliance[] }) {
  const { dict } = useI18n();
  const w = dict.wizard.usage;
  const [query, setQuery] = useState("");
  const byKey = useMemo(() => new Map(appliances.map((a) => [a.key, a])), [appliances]);
  const added = new Set(state.appliances.map((a) => a.appliance_key));
  const business = state.propertyType === "small_business";
  const choices = appliances.filter(
    (a) =>
      !added.has(a.key) &&
      (a.used_in === "both" || (business ? a.used_in === "business" : a.used_in === "home")) &&
      a.name.toLowerCase().includes(query.toLowerCase()),
  );

  const setItem = (key: string, patch: Partial<WizardState["appliances"][number]>) =>
    update({ appliances: state.appliances.map((a) => (a.appliance_key === key ? { ...a, ...patch } : a)) });

  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted">{w.appliancesHelp}</p>
      {state.appliances.length > 0 && (
        <ul className="grid gap-2">
          {state.appliances.map((item) => {
            const a = byKey.get(item.appliance_key);
            return (
              <li className="grid items-end gap-3 rounded-lg border border-border p-3 sm:grid-cols-[1fr_5rem_6rem_6rem_auto]" key={item.appliance_key}>
                <span className="font-medium">{a?.name ?? item.appliance_key}</span>
                <Field label={w.quantity}>
                  {(id) => (
                    <NumberInput id={id} min={0} onChange={(v) => setItem(item.appliance_key, { quantity: Math.max(0, Math.round(v ?? 0)) })} value={item.quantity} />
                  )}
                </Field>
                <Field label={w.hours}>
                  {(id) => (
                    <NumberInput id={id} max={24} min={0} onChange={(v) => setItem(item.appliance_key, { hours_per_day: Math.min(24, Math.max(0, v ?? 0)) })} step="0.5" value={item.hours_per_day} />
                  )}
                </Field>
                <Field label={w.watts}>
                  {(id) => (
                    <NumberInput
                      id={id}
                      min={1}
                      onChange={(v) => setItem(item.appliance_key, { power_w: v && v > 0 ? Math.round(v) : null })}
                      placeholder={String(a?.default_power_w ?? "")}
                      value={item.power_w}
                    />
                  )}
                </Field>
                <Button
                  aria-label={`${w.remove} ${a?.name ?? ""}`}
                  onClick={() => update({ appliances: state.appliances.filter((x) => x.appliance_key !== item.appliance_key) })}
                  size="icon"
                  variant="ghost"
                >
                  <Trash2 aria-hidden className="h-4 w-4" />
                </Button>
              </li>
            );
          })}
        </ul>
      )}
      {error === "appliances" && (
        <p className="text-sm text-danger" role="alert">
          {dict.wizard.errors.appliances}
        </p>
      )}
      <Input aria-label={w.search} onChange={(e) => setQuery(e.target.value)} placeholder={w.search} type="search" value={query} />
      <div className="grid max-h-72 gap-2 overflow-y-auto sm:grid-cols-2 lg:grid-cols-3">
        {choices.map((a) => (
          <button
            className="flex items-center justify-between gap-2 rounded-lg border border-border bg-surface px-3 py-2.5 text-start text-sm hover:bg-surface-muted"
            key={a.key}
            onClick={() =>
              update({
                appliances: [...state.appliances, { appliance_key: a.key, quantity: 1, hours_per_day: a.typical_hours_per_day, power_w: null }],
              })
            }
            type="button"
          >
            <span>
              <span className="block font-medium">{a.name}</span>
              <span className="num text-xs text-muted">{a.default_power_w} W</span>
            </span>
            <Plus aria-hidden className="h-4 w-4 shrink-0 text-primary" />
          </button>
        ))}
      </div>
    </div>
  );
}

export function SolarStep({ state, update }: StepProps) {
  const { dict } = useI18n();
  const w = dict.wizard.solar;
  const [advanced, setAdvanced] = useState(false);
  return (
    <div className="grid gap-6">
      <Segmented
        columns={3}
        label={w.goal}
        onChange={(v) => update({ goal: v })}
        options={(["max_savings", "fastest_payback", "max_independence"] as const).map((g) => ({ value: g, label: w.goals[g] }))}
        value={state.goal}
      />
      <Segmented
        columns={3}
        label={w.metering}
        onChange={(v) => update({ metering: v })}
        options={(["net_billing", "net_metering", "none"] as const).map((m) => ({ value: m, label: w.meteringModes[m] }))}
        value={state.metering}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <Field help={w.batteryHelp} label={w.battery}>
          {(id, d) => <NumberInput aria-describedby={d} id={id} max={200} min={0} onChange={(v) => update({ battery: v })} step="0.5" value={state.battery} />}
        </Field>
        <Field label={w.loadShedding}>
          {(id) => <NumberInput id={id} max={24} min={0} onChange={(v) => update({ loadShedding: v })} step="0.5" value={state.loadShedding} />}
        </Field>
      </div>

      <Checkbox checked={state.financingOn} label={w.financing} onChange={(v) => update({ financingOn: v })} />
      {state.financingOn && (
        <div className="grid gap-4 sm:grid-cols-3">
          <Field label={w.downPayment}>
            {(id) => <NumberInput id={id} max={100} min={0} onChange={(v) => update({ downPayment: v })} value={state.downPayment} />}
          </Field>
          <Field label={w.markup}>
            {(id) => <NumberInput id={id} max={60} min={0} onChange={(v) => update({ markup: v })} step="0.5" value={state.markup} />}
          </Field>
          <Field label={w.tenure}>
            {(id) => <NumberInput id={id} max={15} min={1} onChange={(v) => update({ tenure: v })} value={state.tenure} />}
          </Field>
        </div>
      )}

      <div>
        <Button aria-expanded={advanced} onClick={() => setAdvanced((v) => !v)} size="sm" variant="outline">
          {w.advanced}
        </Button>
      </div>
      {advanced && (
        <div className="grid gap-4 sm:grid-cols-2">
          <Field help={w.roofHelp} label={w.roof}>
            {(id, d) => <NumberInput aria-describedby={d} id={id} min={0} onChange={(v) => update({ roof: v })} value={state.roof} />}
          </Field>
          <Field label={w.shading}>
            {(id) => <NumberInput id={id} max={90} min={0} onChange={(v) => update({ shading: v })} value={state.shading} />}
          </Field>
          <Field label={w.exportRate}>
            {(id) => <NumberInput id={id} max={100} min={0} onChange={(v) => update({ exportRate: v })} placeholder="10" step="0.5" value={state.exportRate} />}
          </Field>
          <Field help={w.costHelp} label={w.costPerKw}>
            {(id, d) => <NumberInput aria-describedby={d} id={id} min={0} onChange={(v) => update({ costPerKw: v })} value={state.costPerKw} />}
          </Field>
        </div>
      )}
    </div>
  );
}
