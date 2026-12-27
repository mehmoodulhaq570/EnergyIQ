"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Alert } from "@/components/ui/feedback";
import { Field, Input } from "@/components/ui/form";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";

export default function LoginPage() {
  const { dict } = useI18n();
  const auth = useAuth();
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await auth.signInWithEmail(email);
      setSent(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : dict.common.error);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto grid max-w-md gap-6 px-4 py-16">
      <div>
        <h1 className="text-3xl font-semibold">{dict.login.title}</h1>
        <p className="mt-2 text-muted">{dict.login.lead}</p>
      </div>
      {!auth.enabled ? (
        <Alert tone="info">{dict.login.disabled}</Alert>
      ) : (
        <Card>
          <CardContent className="grid gap-4 pt-6">
            {sent ? (
              <Alert tone="info">{dict.login.sent}</Alert>
            ) : (
              <form className="grid gap-3" onSubmit={submit}>
                <Field label={dict.login.email}>
                  {(id) => <Input autoComplete="email" id={id} onChange={(e) => setEmail(e.target.value)} required type="email" value={email} />}
                </Field>
                <Button disabled={busy} type="submit">
                  {dict.login.sendLink}
                </Button>
              </form>
            )}
            <div className="flex items-center gap-3 text-xs text-muted">
              <span className="h-px flex-1 bg-border" />
              {dict.login.or}
              <span className="h-px flex-1 bg-border" />
            </div>
            <Button
              onClick={() => auth.signInWithGoogle().catch((err: Error) => setError(err.message))}
              variant="outline"
            >
              {dict.login.google}
            </Button>
            {error && <Alert>{error}</Alert>}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
