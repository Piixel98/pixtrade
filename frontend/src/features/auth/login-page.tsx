"use client";

import React, { useState } from "react";
import { LockKeyhole } from "lucide-react";

import { Button } from "@/components/ui/button";
import { login } from "@/lib/api";

export function LoginPage() {
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  return (
    <main className="flex min-h-screen items-center justify-center bg-background p-6 text-foreground">
      <form
        className="w-full max-w-sm rounded-lg border border-border bg-card p-5"
        onSubmit={async (event) => {
          event.preventDefault();
          setLoading(true);
          setError(null);
          const form = new FormData(event.currentTarget);
          try {
            const session = await login(String(form.get("username")), String(form.get("password")));
            window.localStorage.setItem("pixtrade.access_token", session.access_token);
            window.localStorage.setItem("pixtrade.refresh_token", session.refresh_token);
            window.location.assign("/dashboard");
          } catch {
            setError("Invalid credentials or API unavailable.");
          } finally {
            setLoading(false);
          }
        }}
      >
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <LockKeyhole className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-semibold">Pixtrade Access</h1>
            <p className="text-sm text-muted-foreground">RBAC protected trading console</p>
          </div>
        </div>
        <label className="mt-5 block text-sm">
          Username
          <input className="mt-2 w-full rounded-md border border-border bg-background px-3 py-2" name="username" />
        </label>
        <label className="mt-4 block text-sm">
          Password
          <input className="mt-2 w-full rounded-md border border-border bg-background px-3 py-2" name="password" type="password" />
        </label>
        {error ? <p className="mt-3 rounded-md border border-amber-400/30 bg-amber-400/10 p-3 text-sm text-amber-100">{error}</p> : null}
        <Button className="mt-5 w-full justify-center" type="submit">
          {loading ? "Signing in" : "Sign in"}
        </Button>
      </form>
    </main>
  );
}
