"use client";

import { LogIn, LogOut, Menu, Moon, Sun, Zap } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { useTheme } from "@/lib/theme";
import { cn } from "@/lib/utils";

export function SiteHeader() {
  const { dict, lang, setLang } = useI18n();
  const { theme, toggle } = useTheme();
  const auth = useAuth();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  const links = [
    { href: "/analyze", label: dict.nav.analyze },
    { href: "/results/latest", label: dict.nav.results },
    { href: "/advisor", label: dict.nav.advisor },
    ...(auth.enabled ? [{ href: "/history", label: dict.nav.history }] : []),
  ];

  return (
    <header className="no-print sticky top-0 z-30 border-b border-border bg-background/90 backdrop-blur">
      <a className="sr-only-focusable absolute start-2 top-2 rounded bg-primary px-3 py-2 text-white" href="#main">
        {dict.nav.skip}
      </a>
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 md:px-8">
        <Link className="flex items-center gap-2.5" href="/">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-white dark:text-[#0e1411]">
            <Zap aria-hidden className="h-5 w-5" />
          </span>
          <span className="leading-tight">
            <span className="block font-semibold">{dict.app.name}</span>
            <span className="hidden text-xs text-muted sm:block">{dict.app.tagline}</span>
          </span>
        </Link>

        <nav aria-label="Main" className="hidden items-center gap-1 md:flex">
          {links.map((link) => (
            <Link
              aria-current={pathname.startsWith(link.href.split("/").slice(0, 2).join("/")) ? "page" : undefined}
              className={cn(
                "rounded-lg px-3 py-2 text-sm font-medium text-muted hover:bg-surface-muted hover:text-foreground",
                "aria-[current=page]:bg-primary-soft aria-[current=page]:text-primary-strong",
              )}
              href={link.href}
              key={link.href}
            >
              {link.label}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-1">
          <Button
            aria-label={dict.nav.languageLabel}
            onClick={() => setLang(lang === "en" ? "ur" : "en")}
            size="sm"
            variant="ghost"
          >
            {dict.nav.language}
          </Button>
          <Button
            aria-label={theme === "dark" ? dict.nav.themeLight : dict.nav.themeDark}
            onClick={toggle}
            size="icon"
            variant="ghost"
          >
            {theme === "dark" ? <Sun aria-hidden className="h-4 w-4" /> : <Moon aria-hidden className="h-4 w-4" />}
          </Button>
          {auth.enabled &&
            (auth.user ? (
              <Button aria-label={dict.nav.signOut} className="hidden md:inline-flex" onClick={auth.signOut} size="sm" variant="outline">
                <LogOut aria-hidden className="h-4 w-4" />
                <span className="max-w-32 truncate">{auth.user.email}</span>
              </Button>
            ) : (
              <Button asChild className="hidden md:inline-flex" size="sm" variant="outline">
                <Link href="/login">
                  <LogIn aria-hidden className="h-4 w-4" />
                  {dict.nav.signIn}
                </Link>
              </Button>
            ))}
          <Button
            aria-controls="mobile-nav"
            aria-expanded={open}
            aria-label={dict.nav.menu}
            className="md:hidden"
            onClick={() => setOpen((v) => !v)}
            size="icon"
            variant="ghost"
          >
            <Menu aria-hidden className="h-5 w-5" />
          </Button>
        </div>
      </div>
      {open && (
        <nav aria-label="Main" className="grid gap-1 border-t border-border px-4 py-3 md:hidden" id="mobile-nav">
          {links.map((link) => (
            <Link className="rounded-lg px-3 py-3 text-sm font-medium hover:bg-surface-muted" href={link.href} key={link.href} onClick={() => setOpen(false)}>
              {link.label}
            </Link>
          ))}
          {auth.enabled &&
            (auth.user ? (
              <button className="rounded-lg px-3 py-3 text-start text-sm font-medium hover:bg-surface-muted" onClick={auth.signOut} type="button">
                {dict.nav.signOut}
              </button>
            ) : (
              <Link className="rounded-lg px-3 py-3 text-sm font-medium hover:bg-surface-muted" href="/login" onClick={() => setOpen(false)}>
                {dict.nav.signIn}
              </Link>
            ))}
        </nav>
      )}
    </header>
  );
}
