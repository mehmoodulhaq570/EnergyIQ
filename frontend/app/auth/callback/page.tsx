"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Alert, Spinner } from "@/components/ui/feedback";
import { useI18n } from "@/lib/i18n";
import { getSupabase } from "@/lib/supabase";

export default function AuthCallback() {
  const router = useRouter();
  const { dict } = useI18n();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const supabase = getSupabase();
    if (!supabase) return router.replace("/");
    const code = new URLSearchParams(window.location.search).get("code");
    const done = () => router.replace("/history");
    if (code) {
      supabase.auth.exchangeCodeForSession(code).then(({ error: e }) => (e ? setError(e.message) : done()));
    } else {
      // Magic links using the implicit flow put the session in the URL hash; the client reads it on load.
      supabase.auth.getSession().then(({ data }) => (data.session ? done() : setError(dict.common.error)));
    }
  }, [router, dict.common.error]);

  return <div className="mx-auto max-w-md px-4 py-16">{error ? <Alert>{error}</Alert> : <Spinner label={dict.common.loading} />}</div>;
}
