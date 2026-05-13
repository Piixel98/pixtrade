import React, { useState } from "react";
import { Eye, EyeOff, LockKeyhole, ShieldCheck, TrendingUp } from "lucide-react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";

import { useAuthStore } from "@/features/auth/authStore";

type LocationState = { from?: string };

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const state = location.state as LocationState | null;
  const { error, isAuthenticated, isLoading, login } = useAuthStore();
  const [email, setEmail] = useState("admin@pixtrade.local");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  if (isAuthenticated) {
    return <Navigate replace to="/dashboard" />;
  }

  const emailError = submitted && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email);
  const passwordError = submitted && password.length === 0;

  return (
    <main className="grid min-h-screen bg-background text-foreground lg:grid-cols-[0.9fr_1.1fr]">
      <section className="hidden border-r border-border bg-surface p-10 lg:flex lg:flex-col lg:justify-between">
        <div>
          <div className="flex items-center gap-3">
            <div className="grid h-12 w-12 place-items-center rounded-xl border border-primary/40 bg-primary/10 text-primary shadow-[0_0_30px_rgba(0,229,176,0.18)]">
              <TrendingUp className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-semibold">Pixtrade</h1>
              <p className="text-sm text-secondary">Forex Ops</p>
            </div>
          </div>
          <div className="mt-16 max-w-md">
            <p className="text-sm uppercase tracking-[0.28em] text-primary">Secure console</p>
            <h2 className="mt-4 text-4xl font-semibold leading-tight">
              Research, risk and execution access in one controlled workspace.
            </h2>
            <p className="mt-5 text-secondary">
              Paper and live trading access is permission controlled. Backend RBAC remains the
              source of truth for sensitive trading actions.
            </p>
          </div>
        </div>
        <div className="grid gap-3 text-sm text-secondary">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-primary" />
            JWT access tokens with refresh rotation
          </div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-primary" />
            Role-based navigation and backend guards
          </div>
        </div>
      </section>

      <section className="grid place-items-center p-5">
        <form
          className="card w-full max-w-md p-6"
          onSubmit={async (event) => {
            event.preventDefault();
            setSubmitted(true);
            if (emailError || password.length === 0) {
              return;
            }
            await login({ email, password, remember });
            if (useAuthStore.getState().isAuthenticated) {
              navigate(state?.from ?? "/dashboard", { replace: true });
            }
          }}
        >
          <div className="mb-6">
            <div className="mb-4 grid h-11 w-11 place-items-center rounded-xl border border-primary/40 bg-primary/10 text-primary">
              <LockKeyhole className="h-5 w-5" />
            </div>
            <h2 className="text-2xl font-semibold">Sign in</h2>
            <p className="mt-1 text-sm text-secondary">Use your Pixtrade local test account.</p>
          </div>

          {error ? (
            <div className="mb-4 rounded-xl border border-danger/40 bg-danger/10 p-3 text-sm text-danger">
              {error}
            </div>
          ) : null}

          <label className="block text-sm text-secondary" htmlFor="email">
            Email
          </label>
          <input
            aria-describedby={emailError ? "email-error" : undefined}
            aria-invalid={emailError}
            autoComplete="email"
            className="mt-2 w-full rounded-xl border border-border bg-surface px-3 py-2.5 text-foreground outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/20"
            id="email"
            onChange={(event) => setEmail(event.target.value)}
            type="email"
            value={email}
          />
          {emailError ? (
            <p className="mt-1 text-xs text-danger" id="email-error">
              Enter a valid email address.
            </p>
          ) : null}

          <label className="mt-4 block text-sm text-secondary" htmlFor="password">
            Password
          </label>
          <div className="mt-2 flex rounded-xl border border-border bg-surface focus-within:border-primary focus-within:ring-2 focus-within:ring-primary/20">
            <input
              aria-describedby={passwordError ? "password-error" : undefined}
              aria-invalid={passwordError}
              autoComplete="current-password"
              className="w-full bg-transparent px-3 py-2.5 text-foreground outline-none"
              id="password"
              onChange={(event) => setPassword(event.target.value)}
              type={showPassword ? "text" : "password"}
              value={password}
            />
            <button
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="px-3 text-secondary hover:text-primary"
              onClick={() => setShowPassword((value) => !value)}
              type="button"
            >
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>
          {passwordError ? (
            <p className="mt-1 text-xs text-danger" id="password-error">
              Password is required.
            </p>
          ) : null}

          <label className="mt-4 flex items-center gap-2 text-sm text-secondary">
            <input
              checked={remember}
              className="h-4 w-4 accent-primary"
              onChange={(event) => setRemember(event.target.checked)}
              type="checkbox"
            />
            Remember this session
          </label>

          <button className="btn-primary mt-6 w-full" disabled={isLoading} type="submit">
            {isLoading ? "Checking access..." : "Sign in"}
          </button>

          <p className="mt-4 rounded-xl border border-border bg-surface p-3 text-xs text-secondary">
            Development users are seeded for local testing only and must never be used in
            production.
          </p>
        </form>
      </section>
    </main>
  );
}
