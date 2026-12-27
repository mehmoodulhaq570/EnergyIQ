import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { SiteHeader } from "@/components/layout/site-header";
import { en } from "@/lib/i18n/en";
import { fill } from "@/lib/i18n";
import { ur } from "@/lib/i18n/ur";

import { renderWithProviders } from "../render";

function keys(obj: unknown, prefix = ""): string[] {
  if (typeof obj !== "object" || obj === null || Array.isArray(obj)) return [prefix];
  return Object.entries(obj).flatMap(([k, v]) => keys(v, prefix ? `${prefix}.${k}` : k));
}

describe("i18n", () => {
  it("Urdu has every English key", () => {
    expect(keys(ur).sort()).toEqual(keys(en).sort());
  });

  it("fills placeholders", () => {
    expect(fill("Step {n} of {total}", { n: 2, total: 4 })).toBe("Step 2 of 4");
    expect(fill("{missing}")).toBe("{missing}");
  });

  it("switches language and direction from the header", async () => {
    renderWithProviders(<SiteHeader />);
    await userEvent.click(screen.getByRole("button", { name: en.nav.languageLabel }));
    expect(document.documentElement.dir).toBe("rtl");
    expect(document.documentElement.lang).toBe("ur");
    expect(screen.getAllByText(ur.nav.analyze).length).toBeGreaterThan(0);
    await userEvent.click(screen.getByRole("button", { name: ur.nav.languageLabel }));
    expect(document.documentElement.dir).toBe("ltr");
  });

  it("toggles dark mode", async () => {
    renderWithProviders(<SiteHeader />);
    await userEvent.click(screen.getByRole("button", { name: en.nav.themeDark }));
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(localStorage.getItem("energyiq:theme")).toBe("dark");
  });
});
