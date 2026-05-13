import { render, screen } from "@testing-library/react";
import React from "react";
import { MemoryRouter } from "react-router-dom";

import { App } from "@/App";
import { useAuthStore } from "@/features/auth/authStore";

describe("home page", () => {
  it("renders the trading operations console", () => {
    useAuthStore.setState({
      user: {
        email: "admin@pixtrade.local",
        roles: ["Admin"],
        permissions: [
          "dashboard:view",
          "market:view",
          "backtest:run",
          "strategy:view",
          "position:close",
          "order:create",
          "risk:view",
          "optimization:run",
          "settings:manage",
          "audit:view",
        ],
      },
      accessToken: "access",
      refreshToken: "refresh",
      isAuthenticated: true,
    });

    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <App />
      </MemoryRouter>,
    );

    expect(screen.getByText(/Trading Operations/i)).toBeInTheDocument();
  });
});
