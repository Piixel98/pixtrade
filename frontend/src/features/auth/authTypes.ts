export type Permission =
  | "dashboard:view"
  | "market:view"
  | "charts:view"
  | "watchlist:manage"
  | "strategy:view"
  | "strategy:manage"
  | "backtest:run"
  | "optimization:run"
  | "lab:run"
  | "paper:start"
  | "paper:stop"
  | "live:start"
  | "live:stop"
  | "order:create"
  | "order:cancel"
  | "position:close"
  | "risk:view"
  | "risk:manage"
  | "kill_switch:trigger"
  | "broker:view"
  | "broker:manage"
  | "user:view"
  | "user:manage"
  | "role:manage"
  | "audit:view"
  | "profile:view"
  | "profile:update"
  | "settings:view"
  | "settings:update"
  | "session:manage"
  | "api_token:manage"
  | "settings:manage";

export type AuthUser = {
  email: string;
  roles: string[];
  permissions: Permission[];
};

export type AuthSession = {
  user: AuthUser;
  accessToken: string;
  refreshToken: string;
};

export type LoginCredentials = {
  email: string;
  password: string;
  remember: boolean;
};
