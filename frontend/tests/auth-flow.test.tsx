import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, vi } from "vitest";

import { App } from "@/App";
import { useAuthStore } from "@/features/auth/authStore";
import type { Permission } from "@/features/auth/authTypes";

const allPermissions: Permission[] = [
  "dashboard:view",
  "market:view",
  "backtest:run",
  "strategy:view",
  "position:close",
  "order:create",
  "risk:view",
  "optimization:run",
  "settings:view",
  "settings:update",
  "profile:view",
  "profile:update",
  "session:manage",
  "audit:view",
];

beforeEach(() => {
  window.localStorage.clear();
  useAuthStore.setState({
    user: null,
    accessToken: null,
    refreshToken: null,
    isAuthenticated: false,
    isLoading: false,
    error: null,
  });
  vi.restoreAllMocks();
});

function setSession(permissions: Permission[] = allPermissions) {
  useAuthStore.setState({
    user: { email: "admin@pixtrade.local", roles: ["Admin"], permissions },
    accessToken: "access",
    refreshToken: "refresh",
    isAuthenticated: true,
  });
}

describe("auth routing", () => {
  it("renders the login form", () => {
    render(
      <MemoryRouter initialEntries={["/login"]}>
        <App />
      </MemoryRouter>,
    );

    expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByLabelText("Email")).toBeInTheDocument();
  });

  it("shows an error for invalid credentials", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false }));

    render(
      <MemoryRouter initialEntries={["/login"]}>
        <App />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "wrong" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Invalid email or password.")).toBeInTheDocument();
  });

  it("redirects valid login to dashboard", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          access_token: "access",
          refresh_token: "refresh",
          user: { email: "admin@pixtrade.local", roles: ["Admin"], permissions: allPermissions },
        }),
      }),
    );

    render(
      <MemoryRouter initialEntries={["/login"]}>
        <App />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "Pixtrade2026!" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => expect(screen.getByText("Trading Operations")).toBeInTheDocument());
  });

  it("redirects unauthenticated users to login", () => {
    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <App />
      </MemoryRouter>,
    );

    expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
  });

  it("redirects authenticated users away from login", () => {
    setSession();

    render(
      <MemoryRouter initialEntries={["/login"]}>
        <App />
      </MemoryRouter>,
    );

    expect(screen.queryByRole("heading", { name: "Sign in" })).not.toBeInTheDocument();
  });

  it("hides navigation items without permissions", () => {
    setSession(["dashboard:view", "market:view"]);

    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <App />
      </MemoryRouter>,
    );

    expect(screen.getByText("Dashboard")).toBeInTheDocument();
    expect(screen.queryByText("Orders")).not.toBeInTheDocument();
  });

  it("logout clears the active session", async () => {
    setSession();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true }));

    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <App />
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Logout" }));

    await waitFor(() => expect(useAuthStore.getState().isAuthenticated).toBe(false));
  });
});
