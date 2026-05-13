import type { Permission } from "@/features/auth/authTypes";

export type AppRoute = {
  path: string;
  label: string;
  permission: Permission;
};

export const appRoutes: AppRoute[] = [
  { path: "/dashboard", label: "Dashboard", permission: "dashboard:view" },
  { path: "/market", label: "Market", permission: "market:view" },
  { path: "/backtests", label: "Backtests", permission: "backtest:run" },
  { path: "/strategies", label: "Strategies", permission: "strategy:view" },
  { path: "/positions", label: "Positions", permission: "position:close" },
  { path: "/orders", label: "Orders", permission: "order:create" },
  { path: "/risk", label: "Risk", permission: "risk:view" },
  { path: "/optimization", label: "Optimization", permission: "optimization:run" },
  { path: "/settings", label: "Settings", permission: "settings:manage" },
  { path: "/audit", label: "Audit", permission: "audit:view" },
  { path: "/reports", label: "Reports", permission: "dashboard:view" },
];
