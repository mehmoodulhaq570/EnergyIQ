import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { Dashboard } from "@/components/dashboard/dashboard";
import { pkr } from "@/lib/format";
import type { AnalysisResponse } from "@/lib/types";

import analysisJson from "../fixtures/analysis.json";
import { renderWithProviders } from "../render";

const analysis = analysisJson as unknown as AnalysisResponse;

describe("Dashboard", () => {
  it("shows the engine's numbers", () => {
    renderWithProviders(<Dashboard analysis={analysis} />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(analysis.title ?? "");
    expect(screen.getAllByText(pkr(analysis.recommendation.monthly_savings_pkr)).length).toBeGreaterThan(0);
    expect(screen.getAllByText(`${analysis.recommendation.recommended_system_kw} kW`).length).toBeGreaterThan(0);
    for (const reason of analysis.recommendation.reasons) expect(screen.getByText(reason)).toBeInTheDocument();
    expect(screen.getByText(pkr(analysis.bill.estimated_bill_pkr))).toBeInTheDocument();
  });

  it("offers each chart as a table", async () => {
    renderWithProviders(<Dashboard analysis={analysis} />);
    const toggles = screen.getAllByRole("button", { name: "Show as table" });
    expect(toggles.length).toBe(5);
    await userEvent.click(toggles[0]);
    const tables = screen.getAllByRole("table");
    expect(tables.length).toBeGreaterThan(0);
    expect(screen.getAllByRole("button", { name: "Hide table" })).toHaveLength(1);
  });

  it("shows the loan when financing was asked for", () => {
    renderWithProviders(<Dashboard analysis={analysis} />);
    const loan = screen.getByRole("heading", { name: "Bank loan" }).parentElement!;
    expect(within(loan).getByText(pkr(analysis.recommendation.loan!.monthly_installment_pkr))).toBeInTheDocument();
  });

  it("hides owner actions in read-only mode", () => {
    renderWithProviders(<Dashboard analysis={analysis} readOnly />);
    expect(screen.queryByRole("button", { name: "Export PDF" })).not.toBeInTheDocument();
    expect(screen.getByText("Read-only copy shared by its owner.")).toBeInTheDocument();
  });

  it("renders in Urdu", () => {
    renderWithProviders(<Dashboard analysis={analysis} />, "ur");
    expect(screen.getByText("تجویز کردہ سسٹم")).toBeInTheDocument();
  });
});
