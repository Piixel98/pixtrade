export type UserProfile = {
  userId: string;
  email: string;
  roles: string[];
  createdAt: string;
  firstName: string;
  lastName: string;
  displayName: string;
  phoneNumber: string;
  timezone: string;
  locale: string;
  jobTitle: string;
  company: string;
  avatarInitials: string;
  avatarColor: string;
  lastPasswordChangeAt: string | null;
};

export type UserSettings = {
  preferences: PreferencesSettings;
  tradingDefaults: TradingDefaultsSettings;
  notifications: NotificationSettings;
  display: DisplaySettings;
};

export type PreferencesSettings = {
  defaultLandingPage: string;
  accountMode: "Paper" | "Live-readonly" | "Research";
  defaultCurrency: string;
  timezone: string;
  dateFormat: string;
  numberFormat: string;
  pnlDisplay: "currency" | "percent" | "both";
  confirmBeforeLiveTrading: boolean;
  compactMode: boolean;
  autoRefreshInterval: number;
};

export type TradingDefaultsSettings = {
  defaultPair: string;
  defaultTimeframe: string;
  defaultLotSize: number;
  defaultRiskPerTrade: number;
  defaultStopLossPips: number;
  defaultTakeProfitPips: number;
  maxDailyLossWarning: number;
  maxOpenPositionsWarning: number;
  defaultSlippageTolerance: number;
  defaultBroker: string;
};

export type NotificationSettings = {
  inApp: boolean;
  email: boolean;
  telegram: boolean;
  webhookUrl: string;
  riskAlerts: boolean;
  orderEvents: boolean;
  positionUpdates: boolean;
  brokerConnectionStatus: boolean;
  backtestCompletion: boolean;
  optimizationCompletion: boolean;
  systemHealth: boolean;
  quietHoursStart: string;
  quietHoursEnd: string;
};

export type DisplaySettings = {
  accentColor: string;
  density: "comfortable" | "compact";
  chartTheme: string;
  bullishCandleColor: string;
  bearishCandleColor: string;
  sidebarCollapsed: boolean;
  dashboardWidgetDensity: string;
};

export type UserSession = {
  id: string;
  device: string;
  ip: string;
  location: string;
  createdAt: string;
  lastSeenAt: string;
  current: boolean;
};

export type ToastFn = (type: "success" | "warning" | "error", message: string) => void;
