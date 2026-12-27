"use client";

import { useState, type ReactNode } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useI18n } from "@/lib/i18n";

export interface TableData {
  columns: string[];
  rows: (string | number)[][];
}

/** A chart with a text summary for screen readers and an optional table view. */
export function ChartCard({
  title,
  summary,
  table,
  children,
  action,
  className,
}: {
  title: string;
  summary: string;
  table?: TableData;
  children: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  const { dict } = useI18n();
  const [showTable, setShowTable] = useState(false);
  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <div className="no-print flex items-center gap-2">
          {action}
          {table && (
            <button
              aria-expanded={showTable}
              className="text-xs font-medium text-primary underline-offset-2 hover:underline"
              onClick={() => setShowTable((v) => !v)}
              type="button"
            >
              {showTable ? dict.results.labels.hideTable : dict.results.labels.showTable}
            </button>
          )}
        </div>
      </CardHeader>
      <CardContent>
        <p className="sr-only">{summary}</p>
        {showTable && table ? (
          <DataTable table={table} />
        ) : (
          <div aria-hidden className="h-72 w-full">
            {children}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export function DataTable({ table, caption }: { table: TableData; caption?: string }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        {caption && <caption className="sr-only">{caption}</caption>}
        <thead>
          <tr className="border-b border-border text-muted">
            {table.columns.map((c) => (
              <th className="px-2 py-2 text-start font-medium" key={c} scope="col">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.rows.map((row, i) => (
            <tr className="border-b border-border/60 last:border-0" key={i}>
              {row.map((cell, j) => (
                <td className={j === 0 ? "px-2 py-2" : "num px-2 py-2 text-end"} key={j}>
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export const axisStyle = { fontSize: 12, fill: "var(--muted)" };
export const tooltipStyle = {
  contentStyle: {
    background: "var(--surface)",
    border: "1px solid var(--border)",
    borderRadius: 8,
    color: "var(--foreground)",
    fontSize: 12,
  },
  labelStyle: { color: "var(--foreground)", fontWeight: 600 },
};
