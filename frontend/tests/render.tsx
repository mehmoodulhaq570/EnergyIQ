import { render } from "@testing-library/react";
import type { ReactElement } from "react";

import { AuthProvider } from "@/lib/auth";
import { I18nProvider, type Lang } from "@/lib/i18n";
import { ThemeProvider } from "@/lib/theme";

export function renderWithProviders(ui: ReactElement, lang: Lang = "en") {
  if (lang !== "en") localStorage.setItem("energyiq:lang", lang);
  return render(
    <ThemeProvider>
      <I18nProvider>
        <AuthProvider>{ui}</AuthProvider>
      </I18nProvider>
    </ThemeProvider>,
  );
}
