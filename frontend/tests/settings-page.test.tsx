import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, vi } from "vitest";

import { App } from "@/App";
import { useAuthStore } from "@/features/auth/authStore";
import type { Permission } from "@/features/auth/authTypes";
import { useSettingsStore } from "@/features/settings/settingsStore";

const permissions: Permission[] = [
  "dashboard:view",
  "settings:view",
  "settings:update",
  "profile:view",
  "profile:update",
  "session:manage",
];

const profile = {
  user_id: "user_admin",
  email: "admin@pixtrade.local",
  roles: ["Admin"],
  created_at: "2026-01-02T00:00:00+00:00",
  first_name: "Admin",
  last_name: "",
  display_name: "Admin",
  phone_number: "",
  timezone: "Europe/Madrid",
  locale: "en-US",
  job_title: "Operations Administrator",
  company: "Pixtrade",
  avatar_initials: "AD",
  avatar_color: "#00e5b0",
  last_password_change_at: null,
};

const settings = {
  preferences: {
    default_landing_page: "/dashboard",
    account_mode: "Paper",
    default_currency: "USD",
    timezone: "Europe/Madrid",
    date_format: "YYYY-MM-DD",
    number_format: "1,234.56",
    pnl_display: "both",
    confirm_before_live_trading: true,
    compact_mode: false,
    auto_refresh_interval: 15,
  },
  trading_defaults: {
    default_pair: "EUR_USD",
    default_timeframe: "H1",
    default_lot_size: 0.1,
    default_risk_per_trade: 1,
    default_stop_loss_pips: 25,
    default_take_profit_pips: 50,
    max_daily_loss_warning: 3,
    max_open_positions_warning: 5,
    default_slippage_tolerance: 1.2,
    default_broker: "PaperBroker",
  },
  notifications: {
    in_app: true,
    email: false,
    telegram: false,
    webhook_url: "",
    risk_alerts: true,
    order_events: true,
    position_updates: true,
    broker_connection_status: true,
    backtest_completion: true,
    optimization_completion: true,
    system_health: true,
    quiet_hours_start: "22:00",
    quiet_hours_end: "07:00",
  },
  display: {
    accent_color: "#00e5b0",
    density: "comfortable",
    chart_theme: "professional",
    bullish_candle_color: "#00e5b0",
    bearish_candle_color: "#f85149",
    sidebar_collapsed: false,
    dashboard_widget_density: "balanced",
  },
};

beforeEach(() => {
  window.localStorage.clear();
  useAuthStore.setState({
    user: { email: "admin@pixtrade.local", roles: ["Admin"], permissions },
    accessToken: "access",
    refreshToken: "refresh",
    isAuthenticated: true,
    isLoading: false,
    error: null,
  });
  useSettingsStore.setState({
    profile: null,
    settings: null,
    sessions: [],
    isLoading: false,
    isSaving: false,
    error: null,
  });
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/users/me/profile")) {
        return ok(profile);
      }
      if (url.endsWith("/users/me/settings") || url.includes("/users/me/preferences")) {
        return ok(settings);
      }
      if (url.endsWith("/users/me/sessions")) {
        return ok({
          sessions: [
            {
              id: "sid_current",
              device: "Local browser",
              ip: "127.0.0.1",
              location: "Local development",
              created_at: "2026-05-13T10:00:00+00:00",
              last_seen_at: "2026-05-13T10:10:00+00:00",
              current: true,
            },
          ],
        });
      }
      return ok({ revoked: 0 });
    }),
  );
});

describe("settings page", () => {
  it("renders profile data and keeps email read-only", async () => {
    render(
      <MemoryRouter initialEntries={["/settings"]}>
        <App />
      </MemoryRouter>,
    );

    expect(await screen.findByText("Profile")).toBeInTheDocument();
    const email = screen.getByDisplayValue("admin@pixtrade.local");
    expect(email).toHaveAttribute("readonly");
  });

  it("saves profile changes", async () => {
    render(
      <MemoryRouter initialEntries={["/settings"]}>
        <App />
      </MemoryRouter>,
    );

    const displayName = await screen.findByLabelText("Display name");
    fireEvent.change(displayName, { target: { value: "Ops Admin" } });
    fireEvent.click(screen.getByRole("button", { name: "Save profile" }));

    await waitFor(() => expect(fetch).toHaveBeenCalledWith(expect.stringContaining("/users/me/profile"), expect.objectContaining({ method: "PATCH" })));
  });

  it("renders sessions and protects current session revoke", async () => {
    render(
      <MemoryRouter initialEntries={["/settings"]}>
        <App />
      </MemoryRouter>,
    );

    fireEvent.click(await screen.findByRole("button", { name: "Sessions" }));

    expect(await screen.findByText("Local browser")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Protected" })).toBeDisabled();
  });
});

function ok(body: unknown) {
  return {
    ok: true,
    json: async () => body,
  };
}
