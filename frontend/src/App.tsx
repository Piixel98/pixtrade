import React, { useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  LineChart,
  Pie,
  PieChart,
  RadialBar,
  RadialBarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  BarChart2,
  Bell,
  BookOpen,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  FileSearch,
  FileText,
  Layers,
  LayoutDashboard,
  List,
  Search,
  Settings,
  ShieldAlert,
  Sliders,
  TrendingUp,
  X,
} from "lucide-react";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { clsx } from "clsx";
import { format } from "date-fns";
import {
  type Candle,
  activityBars,
  auditRows,
  backtests,
  brokerConnections,
  candles,
  closedPositions,
  depthRows,
  drawdown,
  equityCurve,
  hourlyDistribution,
  monthlyReturns,
  optimizationGrid,
  orders,
  pairs,
  positions,
  recentActivity,
  reportCalendar,
  riskRules,
  strategies,
  tickers,
  timeframes,
} from "@/data/mockData";
import { LoginPage } from "@/features/auth/LoginPage";
import { ProtectedRoute } from "@/features/auth/ProtectedRoute";
import { useAuthStore } from "@/features/auth/authStore";
import { appRoutes } from "@/routes/routeConfig";

type Ticker = (typeof tickers)[number];

const routeIcons = {
  "/dashboard": LayoutDashboard,
  "/market": TrendingUp,
  "/backtests": BarChart2,
  "/strategies": Layers,
  "/positions": BookOpen,
  "/orders": List,
  "/risk": ShieldAlert,
  "/optimization": Sliders,
  "/settings": Settings,
  "/audit": FileSearch,
  "/reports": FileText,
} as const;

type Toast = { id: number; type: "success" | "warning" | "error"; message: string };

export function App() {
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const [mode, setMode] = useState<"PAPER" | "LIVE">("PAPER");
  const [killOpen, setKillOpen] = useState(false);
  const logout = useAuthStore((state) => state.logout);
  const [toasts, setToasts] = useState<Toast[]>([
    { id: 1, type: "success", message: "Paper broker connected at 18 ms" },
  ]);

  const pushToast = (type: Toast["type"], message: string) => {
    const toast = { id: Date.now(), type, message };
    setToasts((current) => [toast, ...current].slice(0, 4));
    window.setTimeout(() => {
      setToasts((current) => current.filter((item) => item.id !== toast.id));
    }, 4200);
  };

  if (location.pathname === "/login") {
    return (
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      <Sidebar collapsed={collapsed} onToggle={() => setCollapsed((value) => !value)} />
      <div className={clsx("transition-all duration-300", collapsed ? "lg:pl-[60px]" : "lg:pl-[200px]")}>
        <TopBar
          mode={mode}
          onMode={() => {
            const next = mode === "PAPER" ? "LIVE" : "PAPER";
            setMode(next);
            pushToast(next === "LIVE" ? "warning" : "success", `Execution mode switched to ${next}`);
          }}
          onKill={() => setKillOpen(true)}
          onLogout={() => {
            void logout();
            pushToast("success", "Session closed");
          }}
        />
        <main className="min-h-screen overflow-y-auto px-4 pb-10 pt-20 md:px-6">
          <div className="animate-fade">
            <Routes>
              <Route path="/" element={<ProtectedRoute><Navigate to="/dashboard" replace /></ProtectedRoute>} />
              <Route path="/dashboard" element={<ProtectedRoute permission="dashboard:view"><Dashboard /></ProtectedRoute>} />
              <Route path="/market" element={<ProtectedRoute permission="market:view"><Market onToast={pushToast} /></ProtectedRoute>} />
              <Route path="/backtests" element={<ProtectedRoute permission="backtest:run"><Backtests /></ProtectedRoute>} />
              <Route path="/strategies" element={<ProtectedRoute permission="strategy:view"><Strategies onToast={pushToast} /></ProtectedRoute>} />
              <Route path="/positions" element={<ProtectedRoute permission="position:close"><Positions /></ProtectedRoute>} />
              <Route path="/orders" element={<ProtectedRoute permission="order:create"><Orders onToast={pushToast} /></ProtectedRoute>} />
              <Route path="/risk" element={<ProtectedRoute permission="risk:view"><Risk /></ProtectedRoute>} />
              <Route path="/optimization" element={<ProtectedRoute permission="optimization:run"><Optimization /></ProtectedRoute>} />
              <Route path="/settings" element={<ProtectedRoute permission="settings:manage"><SettingsPage onToast={pushToast} /></ProtectedRoute>} />
              <Route path="/audit" element={<ProtectedRoute permission="audit:view"><Audit /></ProtectedRoute>} />
              <Route path="/reports" element={<ProtectedRoute permission="dashboard:view"><Reports /></ProtectedRoute>} />
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </div>
        </main>
      </div>
      <KillSwitchModal
        open={killOpen}
        onClose={() => setKillOpen(false)}
        onConfirm={() => {
          setKillOpen(false);
          pushToast("error", "Kill switch confirmed. All simulated trading stopped.");
        }}
      />
      <ToastStack toasts={toasts} />
    </div>
  );
}

function Sidebar({ collapsed, onToggle }: { collapsed: boolean; onToggle: () => void }) {
  const location = useLocation();
  const hasPermission = useAuthStore((state) => state.hasPermission);
  const isLogin = location.pathname === "/login";
  if (isLogin) {
    return null;
  }
  const visibleRoutes = appRoutes.filter((route) => hasPermission(route.permission));
  return (
    <aside
      className={clsx(
        "fixed inset-y-0 left-0 z-30 hidden border-r border-border bg-surface transition-all duration-300 lg:block",
        collapsed ? "w-[60px]" : "w-[200px]",
      )}
    >
      <div className="flex h-16 items-center gap-3 px-4">
        <div className="grid h-9 w-9 place-items-center rounded-xl border border-primary/30 bg-primary/10 text-primary">
          <TrendingUp className="h-5 w-5" />
        </div>
        {!collapsed && (
          <div className="leading-tight">
            <div className="font-semibold">Pixtrade</div>
            <div className="text-xs text-secondary">Forex Ops</div>
          </div>
        )}
      </div>
      <nav className="space-y-1 px-2">
        {visibleRoutes.map((item) => {
          const active = location.pathname === item.path;
          const Icon = routeIcons[item.path as keyof typeof routeIcons];
          return (
            <Link
              className={clsx(
                "flex h-10 cursor-pointer items-center gap-3 rounded-xl px-3 text-sm transition hover:bg-primary/10 hover:text-primary",
                active ? "bg-primary/10 text-primary shadow-[0_0_20px_rgba(0,229,176,0.15)]" : "text-secondary",
              )}
              key={item.path}
              to={item.path}
              title={item.label}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed && <span>{item.label}</span>}
            </Link>
          );
        })}
      </nav>
      <button
        className="absolute bottom-4 left-3 grid h-9 w-9 cursor-pointer place-items-center rounded-xl border border-border text-secondary hover:border-primary hover:text-primary"
        onClick={onToggle}
        type="button"
      >
        {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
      </button>
    </aside>
  );
}

function TopBar({
  mode,
  onMode,
  onKill,
  onLogout,
}: {
  mode: "PAPER" | "LIVE";
  onMode: () => void;
  onKill: () => void;
  onLogout: () => void;
}) {
  const [alertsOpen, setAlertsOpen] = useState(false);
  const location = useLocation();
  const user = useAuthStore((state) => state.user);
  if (location.pathname === "/login") {
    return null;
  }
  return (
    <header className="fixed right-0 top-0 z-20 flex h-16 items-center justify-end gap-3 border-b border-border bg-background/90 px-4 backdrop-blur lg:left-[200px]">
      <div className="relative">
        <button
          className="relative grid h-10 w-10 cursor-pointer place-items-center rounded-xl border border-border bg-card text-secondary hover:border-primary hover:text-primary"
          onClick={() => setAlertsOpen((value) => !value)}
          type="button"
        >
          <Bell className="h-4 w-4" />
          <span className="absolute -right-1 -top-1 grid h-5 w-5 place-items-center rounded-full bg-danger text-xs text-white">5</span>
        </button>
        {alertsOpen && (
          <div className="absolute right-0 mt-2 w-80 rounded-xl border border-border bg-card p-3 shadow-2xl">
            {recentActivity.map((item) => (
              <div className="flex items-center justify-between border-b border-border py-2 last:border-0" key={`${item.time}-${item.pair}`}>
                <span className="text-sm text-secondary">{item.time} {item.pair} {item.action}</span>
                <span className={item.pnl >= 0 ? "text-primary" : "text-danger"}>{money(item.pnl)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
      <button
        className={clsx(
          "cursor-pointer rounded-xl border px-4 py-2 text-sm font-semibold transition",
          mode === "LIVE" ? "border-danger bg-danger/15 text-danger" : "border-border bg-card text-primary",
        )}
        onClick={onMode}
        type="button"
      >
        {mode}
      </button>
      <button
        className="flex cursor-pointer items-center gap-2 rounded-xl border border-danger/40 bg-danger/10 px-4 py-2 text-sm font-semibold text-danger hover:shadow-[0_0_24px_rgba(248,81,73,0.28)]"
        onClick={onKill}
        type="button"
      >
        ⊘ Kill
      </button>
      <button className="btn-secondary" onClick={onLogout} type="button">
        Logout
      </button>
      <div className="hidden text-right text-xs text-secondary md:block">
        <div>{user?.email}</div>
        <div>{user?.roles.join(", ")}</div>
      </div>
    </header>
  );
}

function Dashboard() {
  return (
    <Page title="Trading Operations" subtitle="Multi-broker Forex research and execution">
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Kpi label="Equity" value="$100,000.00" badge="Live via API" accent="primary" />
        <Kpi label="Balance" value="$100,000.00" badge="USD account" accent="primary" />
        <Kpi label="Drawdown" value="-2.40%" badge="Max daily observed" accent="warning" />
        <Kpi label="Risk Level" value="Normal" badge="All policies passing" accent="success" />
      </div>
      <div className="grid gap-4 xl:grid-cols-[7fr_3fr]">
        <Card title="Market" action={<Badge tone="primary">EUR_USD 1.8 pips</Badge>}>
          <Tabs items={pairs} />
          <Tabs items={timeframes} compact />
          <CandlesChart height={360} />
        </Card>
        <Card title="Equity Curve">
          <EquityChart />
        </Card>
      </div>
      <div className="grid gap-4 lg:grid-cols-3 2xl:grid-cols-6">
        <Donut title="P&L Today" value={72} label="+$1,240" sublabel="+1.24%" />
        <ProgressRing title="Win Rate" value={68.4} />
        <ActivePositions />
        <BrokerPanel />
        <Card title="Daily Activity">
          <MiniBars />
        </Card>
        <RiskGauge />
      </div>
      <Card title="Recent Activity">
        <Timeline />
      </Card>
    </Page>
  );
}

function Market({ onToast }: { onToast: (type: Toast["type"], message: string) => void }) {
  const [orderOpen, setOrderOpen] = useState(false);
  const liveTickers = useJitteredTickers();
  return (
    <Page title="Market" subtitle="Live simulated prices, spreads and depth">
      <TickerBar tickers={liveTickers} />
      <div className="grid gap-4 xl:grid-cols-[1.7fr_0.8fr]">
        <Card title="EUR_USD Market" action={<button className="btn-primary" onClick={() => setOrderOpen(true)} type="button">New Order</button>}>
          <Tabs items={pairs} />
          <Tabs items={timeframes} compact />
          <CandlesChart height={520} />
        </Card>
        <div className="space-y-4">
          <Card title="Market Depth">
            <div className="grid grid-cols-4 gap-2 text-xs text-secondary">
              <span>Bid</span><span>Size</span><span>Ask</span><span>Size</span>
            </div>
            {depthRows.map((row) => (
              <div className="mt-2 grid grid-cols-4 rounded-lg bg-surface px-2 py-1 text-sm" key={row.level}>
                <span className="text-primary">{row.bid}</span><span>{row.bidSize}</span><span className="text-danger">{row.ask}</span><span>{row.askSize}</span>
              </div>
            ))}
          </Card>
          <Card title="Spread Tracker">
            <DataTable
              columns={["Pair", "Bid", "Ask", "Spread"]}
              rows={liveTickers.map((row) => [row.pair, row.bid, row.ask, `${row.spread.toFixed(1)} pips`])}
            />
          </Card>
        </div>
      </div>
      <SlidePanel open={orderOpen} onClose={() => setOrderOpen(false)} onToast={onToast} />
    </Page>
  );
}

function Backtests() {
  const [expanded, setExpanded] = useState("BT-2400");
  const [running, setRunning] = useState(false);
  return (
    <Page title="Backtests" subtitle="Historical research runs and monthly attribution">
      <Card
        title="Backtest Runs"
        action={<button className="btn-primary" onClick={() => setRunning(true)} type="button">Run New Backtest</button>}
      >
        {running && <div className="mb-4 h-2 overflow-hidden rounded-full bg-surface"><div className="h-full w-2/3 animate-pulse rounded-full bg-primary" /></div>}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-secondary"><tr>{["Strategy Name", "Pair", "Period", "Total Trades", "Win%", "Net P&L", "Sharpe", "Status"].map((h) => <th className="p-3 text-left" key={h}>{h}</th>)}</tr></thead>
            <tbody>
              {backtests.map((row) => (
                <React.Fragment key={row.id}>
                  <tr className="cursor-pointer border-t border-border hover:bg-primary/5" onClick={() => setExpanded(expanded === row.id ? "" : row.id)}>
                    <td className="p-3">{row.strategy}</td><td>{row.pair}</td><td>{row.period}</td><td>{row.trades}</td><td>{row.win}%</td><td className="text-primary">{money(row.pnl)}</td><td>{row.sharpe}</td><td><Badge tone={row.status === "Running" ? "warning" : "success"}>{row.status}</Badge></td>
                  </tr>
                  {expanded === row.id && (
                    <tr><td className="p-4" colSpan={8}><div className="grid gap-4 lg:grid-cols-2"><EquityChart /><Heatmap data={monthlyReturns} /></div></td></tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
      <Card title="Run Configuration">
        <FormGrid labels={["Strategy", "Pair", "Date Range", "Capital"]} />
      </Card>
    </Page>
  );
}

function Strategies({ onToast }: { onToast: (type: Toast["type"], message: string) => void }) {
  const [modal, setModal] = useState(false);
  return (
    <Page title="Strategies" subtitle="Strategy lifecycle, filters and simulated performance">
      <Card title="Filters" action={<button className="btn-primary" onClick={() => setModal(true)} type="button">Add Strategy</button>}>
        <div className="grid gap-3 md:grid-cols-3">
          <Input icon={<Search className="h-4 w-4" />} label="Search by name" />
          <Select options={["All statuses", "Active", "Paused", "Testing"]} />
          <Select options={["All pairs", ...pairs]} />
        </div>
      </Card>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {strategies.map((strategy) => (
          <Card title={strategy.name} key={strategy.name} action={<Switch enabled={strategy.enabled} />}>
            <div className="flex items-center justify-between">
              <div className="text-sm text-secondary">{strategy.pair} · {strategy.timeframe}</div>
              <Badge tone={strategy.status === "Active" ? "success" : strategy.status === "Testing" ? "warning" : "neutral"}>{strategy.status}</Badge>
            </div>
            <DonutChart value={strategy.winRate} />
            <Sparkline data={strategy.pnl} />
          </Card>
        ))}
      </div>
      {modal && <Modal title="Add Strategy" onClose={() => setModal(false)}><FormGrid labels={["Name", "Description", "Pair", "Timeframe", "Parameters"]} /><button className="btn-primary mt-4" onClick={() => { setModal(false); onToast("success", "Strategy added to simulated workspace"); }} type="button">Create Strategy</button></Modal>}
    </Page>
  );
}

function Positions() {
  const livePositions = useJitteredPositions();
  return (
    <Page title="Positions" subtitle="Open exposure, floating P&L and closed history">
      <div className="grid gap-4 md:grid-cols-3">
        <Kpi label="Total floating P&L" value={money(livePositions.reduce((sum, row) => sum + row.pnl, 0))} badge="updates every 2s" accent="primary" />
        <Kpi label="Margin Used" value="$6,420" badge="6.4%" accent="warning" />
        <Kpi label="Free Margin" value="$93,580" badge="healthy" accent="success" />
      </div>
      <Card title="Open Positions">
        <DataTable columns={["Ticket", "Pair", "Type", "Lots", "Open Price", "Current", "P&L", "Duration", "SL", "TP", ""]} rows={livePositions.map((row) => [row.ticket, row.pair, row.type, row.lots, row.openPrice, row.current, money(row.pnl), row.duration, row.sl, row.tp, "Close"])} />
      </Card>
      <Card title="Closed Positions">
        <DataTable columns={["Ticket", "Pair", "Type", "Lots", "P&L", "Closed"]} rows={closedPositions.map((row) => [row.ticket, row.pair, row.type, row.lots, money(row.pnl), row.closed])} />
      </Card>
    </Page>
  );
}

function Orders({ onToast }: { onToast: (type: Toast["type"], message: string) => void }) {
  return (
    <Page title="Orders" subtitle="Pending orders, history and order entry">
      <div className="grid gap-4 xl:grid-cols-[1.4fr_0.8fr]">
        <Card title="Pending Orders">
          <DataTable columns={["Ticket", "Pair", "Type", "Lots", "Price", "SL", "TP", "Expiry", ""]} rows={orders.map((row) => [row.ticket, row.pair, row.type, row.lots, row.price, row.sl, row.tp, row.expiry, "Cancel"])} />
        </Card>
        <OrderTicket onToast={onToast} />
      </div>
      <Card title="Market Orders History">
        <FormGrid labels={["Date range", "Pair", "Type"]} />
        <DataTable columns={["Ticket", "Pair", "Action", "P&L"]} rows={recentActivity.map((row, index) => [`H-${900 + index}`, row.pair, row.action, money(row.pnl)])} />
      </Card>
    </Page>
  );
}

function Risk() {
  return (
    <Page title="Risk" subtitle="Policy enforcement, exposure and drawdown">
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {riskRules.map((rule) => <RiskRule rule={rule} key={rule.name} />)}
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card title="Drawdown">
          <ResponsiveContainer height={280} width="100%"><AreaChart data={drawdown}><CartesianGrid stroke="#21262d" /><XAxis dataKey="trade" stroke="#8b949e" /><YAxis stroke="#8b949e" /><Tooltip /><Area dataKey="drawdown" fill="#f8514930" stroke="#f85149" /></AreaChart></ResponsiveContainer>
        </Card>
        <Card title="Risk Matrix Heatmap"><Matrix /></Card>
      </div>
      <Card title="Policy Editor">
        <DataTable columns={["Policy", "Enabled", "Action"]} rows={riskRules.map((row) => [row.name, "ON", "Edit"])} />
      </Card>
      <Card title="Alerts Log"><Timeline /></Card>
    </Page>
  );
}

function Optimization() {
  return (
    <Page title="Optimization" subtitle="Parameter sweeps and ranked candidates">
      <div className="grid gap-4 xl:grid-cols-[1.3fr_0.7fr]">
        <Card title="Sharpe Heatmap"><OptimizationGrid /></Card>
        <Card title="Best Params">
          <div className="space-y-3 text-sm">
            <MetricLine label="Fast EMA" value="20" /><MetricLine label="Slow EMA" value="65" /><MetricLine label="Sharpe" value="1.94" /><MetricLine label="Max DD" value="-4.8%" />
          </div>
        </Card>
      </div>
      <Card title="Run Optimization"><FormGrid labels={["Strategy", "Metric", "Parameter ranges", "Passes"]} /><button className="btn-primary mt-4" type="button">Run Optimization</button></Card>
      <Card title="Results"><DataTable columns={["Sharpe", "Net P&L", "Drawdown", "Win%"]} rows={optimizationGrid.slice(0, 10).map((row) => [row.sharpe, money(row.sharpe * 8200), `${(row.sharpe * -2.6).toFixed(1)}%`, `${Math.round(52 + row.sharpe * 8)}%`])} /></Card>
    </Page>
  );
}

function SettingsPage({ onToast }: { onToast: (type: Toast["type"], message: string) => void }) {
  return (
    <Page title="Settings" subtitle="Broker configuration, notifications and display preferences">
      <Card title="Tabbed Settings">
        <Tabs items={["General", "Brokers", "Notifications", "API Keys", "Display"]} />
        <div className="grid gap-4 lg:grid-cols-2">
          <FormGrid labels={["API URL", "API Key", "Secret", "Account ID"]} />
          <div className="space-y-3">
            {["Email", "Telegram", "In-app"].map((item) => <MetricLine key={item} label={item} value={<Switch enabled />} />)}
            <button className="btn-primary" onClick={() => onToast("success", "Simulated broker connection successful")} type="button">Test Connection</button>
          </div>
        </div>
      </Card>
      <Card title="Risk Defaults"><FormGrid labels={["Daily loss", "Max drawdown", "Max positions", "Leverage cap"]} /></Card>
      <Card title="Accent Colors"><div className="flex gap-3">{["#00e5b0", "#58a6ff", "#e3b341", "#f778ba"].map((color) => <span className="h-8 w-8 rounded-full border border-border" key={color} style={{ background: color }} />)}</div></Card>
    </Page>
  );
}

function Audit() {
  const [page, setPage] = useState(0);
  const rows = auditRows.slice(page * 25, page * 25 + 25);
  return (
    <Page title="Audit" subtitle="Chronological security and operations log">
      <Card title="Filters" action={<button className="btn-primary" type="button">Export CSV</button>}><FormGrid labels={["Date range", "Action type", "Entity"]} /></Card>
      <Card title="Audit Log">
        <DataTable columns={["Timestamp", "User", "Action", "Entity", "Details", "IP"]} rows={rows.map((row) => [row.timestamp, row.user, row.action, row.entity, row.details, row.ip])} />
        <div className="mt-4 flex justify-end gap-2"><button className="btn-secondary" onClick={() => setPage(Math.max(0, page - 1))} type="button">Prev</button><button className="btn-secondary" onClick={() => setPage(Math.min(1, page + 1))} type="button">Next</button></div>
      </Card>
    </Page>
  );
}

function Reports() {
  return (
    <Page title="Reports" subtitle="Performance analytics and export-ready summaries">
      <Card title="Monthly P&L Calendar"><CalendarHeatmap /></Card>
      <div className="grid gap-4 md:grid-cols-4">
        {["Sharpe 1.84", "Sortino 2.31", "Calmar 1.42", "Profit Factor 1.76", "Avg Win $420", "Avg Loss -$190", "Max Wins 8", "Max Losses 3"].map((item) => <Card title={item} key={item}><span className="text-secondary">Current report period</span></Card>)}
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card title="Equity + Drawdown"><EquityChart /></Card>
        <Card title="Trade Distribution"><ResponsiveContainer height={280} width="100%"><BarChart data={hourlyDistribution}><XAxis dataKey="hour" stroke="#8b949e" /><YAxis stroke="#8b949e" /><Tooltip /><Bar dataKey="trades" fill="#00e5b0" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></Card>
      </div>
      <button className="btn-primary" type="button">Generate PDF Report</button>
    </Page>
  );
}

function Page({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        <p className="text-sm text-secondary">{subtitle}</p>
      </div>
      {children}
    </div>
  );
}

function Card({ title, action, children }: { title: string; action?: React.ReactNode; children: React.ReactNode }) {
  return (
    <section className="card">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-base font-semibold">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}

function Kpi({ label, value, badge, accent }: { label: string; value: string; badge: string; accent: "primary" | "warning" | "success" }) {
  const color = accent === "primary" ? "border-b-primary" : accent === "warning" ? "border-b-warning" : "border-b-[#3fb950]";
  return <div className={clsx("card border-b-2", color)}><div className="flex items-center justify-between"><span className="text-sm text-secondary">{label}</span><Badge tone={accent}>{badge}</Badge></div><CountValue value={value} /></div>;
}

function CountValue({ value }: { value: string }) {
  return <div className="mt-3 animate-count text-2xl font-semibold">{value}</div>;
}

function Badge({ tone, children }: { tone: "primary" | "warning" | "success" | "danger" | "neutral"; children: React.ReactNode }) {
  return <span className={clsx("rounded-full border px-2.5 py-1 text-xs", tone === "primary" && "border-primary/30 bg-primary/10 text-primary", tone === "warning" && "border-warning/30 bg-warning/10 text-warning", tone === "success" && "border-[#3fb950]/30 bg-success text-[#3fb950]", tone === "danger" && "border-danger/30 bg-danger/10 text-danger", tone === "neutral" && "border-border bg-surface text-secondary")}>{children}</span>;
}

function Tabs<T extends string>({ items, compact = false }: { items: readonly T[]; compact?: boolean }) {
  return <div className="mb-3 flex flex-wrap gap-2">{items.map((item, index) => <button className={clsx("cursor-pointer rounded-xl border px-3 py-1.5 text-sm transition hover:border-primary hover:text-primary", index === 0 ? "border-primary bg-primary/10 text-primary" : "border-border bg-surface text-secondary", compact && "px-2 py-1 text-xs")} key={item} type="button">{item}</button>)}</div>;
}

function CandlesChart({ height }: { height: number }) {
  return (
    <div className="relative">
      <ResponsiveContainer height={height} width="100%">
        <ComposedChart data={candles}>
          <CartesianGrid stroke="#21262d" vertical={false} />
          <XAxis dataKey="index" stroke="#8b949e" tickLine={false} />
          <YAxis domain={["dataMin - 0.001", "dataMax + 0.001"]} stroke="#8b949e" tickLine={false} width={72} />
          <Tooltip content={<CandleTooltip />} cursor={{ stroke: "#00e5b0", strokeDasharray: "4 4" }} />
          <Line dataKey="wick" dot={false} stroke="#8b949e" strokeWidth={1} />
          <Bar dataKey={(entry: Candle) => [entry.bodyLow, entry.bodyHigh]} radius={[3, 3, 3, 3]}>
            {candles.map((entry) => <Cell fill={entry.direction === "up" ? "#00e5b0" : "#f85149"} key={entry.index} />)}
          </Bar>
        </ComposedChart>
      </ResponsiveContainer>
      <div className="absolute bottom-3 left-3 rounded bg-black/50 px-2 py-1 text-xs font-bold text-secondary">TV</div>
    </div>
  );
}

function CandleTooltip({ active, payload }: { active?: boolean; payload?: Array<{ payload: Candle }> }) {
  if (!active || !payload?.[0]) return null;
  const candle = payload[0].payload;
  return <div className="rounded-xl border border-border bg-card p-3 text-xs shadow-xl"><div>{candle.time}</div><div>O {candle.open}</div><div>H {candle.high}</div><div>L {candle.low}</div><div>C {candle.close}</div></div>;
}

function EquityChart() {
  return <ResponsiveContainer height={280} width="100%"><AreaChart data={equityCurve}><defs><linearGradient id="equityFill" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#00e5b0" stopOpacity={0.45} /><stop offset="100%" stopColor="#00e5b0" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#21262d" vertical={false} /><XAxis dataKey="trade" domain={[1, 32]} stroke="#8b949e" /><YAxis domain={[0, 120000]} stroke="#8b949e" /><Tooltip /><Area animationDuration={900} dataKey="equity" fill="url(#equityFill)" stroke="#00e5b0" strokeWidth={2} /></AreaChart></ResponsiveContainer>;
}

function Donut({ title, value, label, sublabel }: { title: string; value: number; label: string; sublabel: string }) {
  return <Card title={title}><div className="grid place-items-center"><PieChart height={140} width={140}><Pie data={[{ value }, { value: 100 - value }]} dataKey="value" innerRadius={45} outerRadius={62} startAngle={90} endAngle={450}>{["#00e5b0", "#21262d"].map((color) => <Cell fill={color} key={color} />)}</Pie></PieChart><div className="-mt-24 text-center"><div className="text-xl font-bold text-primary">{label}</div><div className="text-xs text-secondary">{sublabel}</div></div></div></Card>;
}

function ProgressRing({ title, value }: { title: string; value: number }) {
  return <Card title={title}><DonutChart value={value} /><div className="text-center text-sm text-secondary">wins</div></Card>;
}

function DonutChart({ value }: { value: number }) {
  return <div className="grid place-items-center"><RadialBarChart height={150} width={150} innerRadius={48} outerRadius={68} data={[{ value, fill: "#00e5b0" }]} startAngle={90} endAngle={450}><RadialBar background dataKey="value" cornerRadius={10} /></RadialBarChart><div className="-mt-[92px] mb-8 text-xl font-semibold">{value}%</div></div>;
}

function ActivePositions() {
  return <Card title="Active Positions">{positions.map((row) => <div className="mb-3 grid grid-cols-[1fr_auto] items-center gap-2 last:mb-0" key={row.ticket}><div><div className="text-sm">{row.pair} <span className={row.type === "BUY" ? "text-primary" : "text-danger"}>{row.type}</span></div><div className="text-xs text-secondary">{money(row.pnl)}</div></div><Sparkline data={row.spark} /></div>)}</Card>;
}

function BrokerPanel() {
  return <Card title="Broker Connections">{brokerConnections.map((broker) => <div className="mb-3 flex items-center justify-between last:mb-0" key={broker.name}><span className="flex items-center gap-2 text-sm"><CheckCircle2 className={clsx("h-4 w-4", broker.status === "Connected" ? "text-primary" : "text-secondary")} />{broker.name}</span><span className="text-xs text-secondary">{broker.status} · {broker.latency} ms</span></div>)}</Card>;
}

function MiniBars() {
  return <ResponsiveContainer height={140} width="100%"><BarChart data={activityBars}><XAxis dataKey="day" stroke="#8b949e" /><Tooltip /><Bar dataKey="trades" fill="#00e5b0" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer>;
}

function RiskGauge() {
  return <Card title="Risk Gauge"><div className="relative mx-auto h-32 w-56 overflow-hidden"><div className="absolute inset-x-0 bottom-0 h-28 rounded-t-full border-[18px] border-b-0 border-primary/60" /><div className="absolute bottom-0 left-1/2 h-24 w-1 origin-bottom -rotate-12 rounded bg-warning" /><div className="absolute bottom-0 left-1/2 h-4 w-4 -translate-x-1/2 rounded-full bg-foreground" /></div><div className="text-center text-sm text-secondary">Normal zone</div></Card>;
}

function Timeline() {
  return <div className="space-y-3">{recentActivity.map((item) => <div className="flex items-center justify-between rounded-xl border border-border bg-surface p-3" key={`${item.time}-${item.pair}`}><div className="flex items-center gap-3"><span className={clsx("h-3 w-3 rounded-full", item.pnl >= 0 ? "bg-primary" : "bg-danger")} /><span className="text-sm text-secondary">{item.time}</span><span>{item.pair}</span><span className={item.action === "BUY" ? "text-primary" : "text-danger"}>{item.action}</span></div><span className={item.pnl >= 0 ? "text-primary" : "text-danger"}>{money(item.pnl)}</span></div>)}</div>;
}

function TickerBar({ tickers }: { tickers: Ticker[] }) {
  return <div className="overflow-hidden rounded-xl border border-border bg-card p-3"><div className="flex animate-marquee gap-8 whitespace-nowrap">{[...tickers, ...tickers].map((ticker, index) => <span className="text-sm" key={`${ticker.pair}-${index}`}><span className="text-secondary">{ticker.pair}</span> <span className="text-primary">{ticker.bid}</span> / <span className="text-danger">{ticker.ask}</span></span>)}</div></div>;
}

function SlidePanel({ open, onClose, onToast }: { open: boolean; onClose: () => void; onToast: (type: Toast["type"], message: string) => void }) {
  return <div className={clsx("fixed inset-y-0 right-0 z-40 w-full max-w-md border-l border-border bg-card p-5 shadow-2xl transition-transform", open ? "translate-x-0" : "translate-x-full")}><div className="flex items-center justify-between"><h2 className="text-lg font-semibold">New Order</h2><button className="cursor-pointer" onClick={onClose} type="button"><X /></button></div><OrderTicket onToast={onToast} /></div>;
}

function OrderTicket({ onToast }: { onToast: (type: Toast["type"], message: string) => void }) {
  return <Card title="Order Entry"><Tabs items={["Market", "Limit", "Stop"]} /><FormGrid labels={["Lot size", "Stop Loss", "Take Profit"]} /><div className="mt-4 grid grid-cols-2 gap-3"><button className="btn-primary" onClick={() => onToast("success", "Simulated buy order accepted")} type="button">Buy</button><button className="btn-danger" onClick={() => onToast("warning", "Simulated sell order accepted")} type="button">Sell</button></div></Card>;
}

function RiskRule({ rule }: { rule: (typeof riskRules)[number] }) {
  const pct = Math.min(100, (rule.current / rule.limit) * 100);
  return <Card title={rule.name}><div className="mb-3 flex justify-between text-sm"><span className="text-secondary">{rule.current}</span><span>{rule.limit}</span></div><div className="h-2 rounded-full bg-surface"><div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} /></div><div className="mt-4 flex justify-between"><Badge tone={rule.status === "Watch" ? "warning" : "success"}>{rule.status}</Badge><button className="text-sm text-primary" type="button">Edit</button></div></Card>;
}

function Matrix() {
  return <div className="grid grid-cols-6 gap-2">{pairs.flatMap((pair, pairIndex) => timeframes.map((tf, tfIndex) => <div className="rounded-lg p-2 text-center text-xs" key={`${pair}-${tf}`} style={{ background: `rgba(0, 229, 176, ${0.08 + ((pairIndex + tfIndex) % 5) * 0.1})` }}>{pair}<br />{tf}</div>))}</div>;
}

function OptimizationGrid() {
  const max = Math.max(...optimizationGrid.map((item) => item.sharpe));
  return <div className="grid grid-cols-6 gap-2">{optimizationGrid.map((cell) => <div className="rounded-xl border border-border p-3 text-center text-xs" key={`${cell.fast}-${cell.slow}`} style={{ background: `rgba(0, 229, 176, ${cell.sharpe / max / 2})` }}><div>{cell.fast}/{cell.slow}</div><div className="font-semibold">{cell.sharpe}</div></div>)}</div>;
}

function CalendarHeatmap() {
  return <div className="grid grid-cols-7 gap-2">{reportCalendar.map((day) => <div className="aspect-square rounded-md border border-border p-2 text-xs" key={day.day} style={{ background: day.pnl >= 0 ? `rgba(0, 229, 176, ${Math.min(0.75, Math.abs(day.pnl) / 2000)})` : `rgba(248, 81, 73, ${Math.min(0.75, Math.abs(day.pnl) / 2000)})` }}>{day.day}</div>)}</div>;
}

function Heatmap({ data }: { data: typeof monthlyReturns }) {
  return <div className="grid grid-cols-6 gap-2">{data.map((month) => <div className="rounded-xl border border-border p-3 text-center" key={month.month} style={{ background: month.value >= 0 ? `rgba(0,229,176,${Math.min(0.55, month.value / 5000)})` : "rgba(248,81,73,0.22)" }}><div className="text-xs text-secondary">{month.month}</div><div>{money(month.value)}</div></div>)}</div>;
}

function Sparkline({ data }: { data: number[] }) {
  const chartData = data.map((value, index) => ({ index, value }));
  return <ResponsiveContainer height={36} width={90}><LineChart data={chartData}><Line dataKey="value" dot={false} stroke="#00e5b0" strokeWidth={2} /></LineChart></ResponsiveContainer>;
}

function FormGrid({ labels }: { labels: string[] }) {
  return <div className="grid gap-3 md:grid-cols-2">{labels.map((label) => <label className="text-sm text-secondary" key={label}>{label}<input aria-label={label} className="mt-1 w-full rounded-xl border border-border bg-surface px-3 py-2 text-foreground outline-none focus:border-primary" /></label>)}</div>;
}

function Input({ icon, label }: { icon: React.ReactNode; label: string }) {
  return <label className="flex items-center gap-2 rounded-xl border border-border bg-surface px-3 py-2 text-secondary"><span className="sr-only">{label}</span>{icon}<input aria-label={label} className="w-full bg-transparent outline-none" /></label>;
}

function Select({ options }: { options: readonly string[] }) {
  return <select className="cursor-pointer rounded-xl border border-border bg-surface px-3 py-2 text-foreground outline-none">{options.map((option) => <option key={option}>{option}</option>)}</select>;
}

function Switch({ enabled }: { enabled: boolean }) {
  return <button className={clsx("h-6 w-11 cursor-pointer rounded-full p-1 transition", enabled ? "bg-primary" : "bg-border")} type="button"><span className={clsx("block h-4 w-4 rounded-full bg-background transition", enabled && "translate-x-5")} /></button>;
}

function DataTable({ columns, rows }: { columns: string[]; rows: Array<Array<React.ReactNode>> }) {
  return <div className="overflow-x-auto"><table className="w-full text-sm"><thead className="text-secondary"><tr>{columns.map((column) => <th className="p-3 text-left" key={column}>{column}</th>)}</tr></thead><tbody>{rows.map((row, rowIndex) => <tr className="border-t border-border hover:bg-primary/5" key={rowIndex}>{row.map((cell, index) => <td className={clsx("p-3", String(cell).startsWith("-") ? "text-danger" : String(cell).startsWith("$") ? "text-primary" : "")} key={`${rowIndex}-${index}`}>{cell}</td>)}</tr>)}</tbody></table></div>;
}

function MetricLine({ label, value }: { label: string; value: React.ReactNode }) {
  return <div className="flex items-center justify-between rounded-xl border border-border bg-surface p-3"><span className="text-secondary">{label}</span><span className="font-semibold">{value}</span></div>;
}

function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  return <div className="fixed inset-0 z-50 grid place-items-center bg-black/70 p-4"><div className="w-full max-w-xl rounded-xl border border-border bg-card p-5 shadow-2xl"><div className="mb-4 flex items-center justify-between"><h2 className="text-lg font-semibold">{title}</h2><button className="cursor-pointer" onClick={onClose} type="button"><X /></button></div>{children}</div></div>;
}

function KillSwitchModal({ open, onClose, onConfirm }: { open: boolean; onClose: () => void; onConfirm: () => void }) {
  if (!open) return null;
  return <div className="fixed inset-0 z-50 grid place-items-center bg-black/80 p-4"><div className="w-full max-w-lg rounded-xl border border-danger bg-card p-6 text-center shadow-[0_0_60px_rgba(248,81,73,0.28)]"><ShieldAlert className="mx-auto h-12 w-12 text-danger" /><h2 className="mt-4 text-2xl font-semibold">Stop all trading?</h2><p className="mt-2 text-secondary">This confirms the simulated global kill switch and blocks new order actions.</p><div className="mt-6 flex justify-center gap-3"><button className="btn-secondary" onClick={onClose} type="button">Cancel</button><button className="btn-danger" onClick={onConfirm} type="button">Confirm stop</button></div></div></div>;
}

function ToastStack({ toasts }: { toasts: Toast[] }) {
  return <div className="fixed right-4 top-20 z-50 space-y-2">{toasts.map((toast) => <div className={clsx("w-80 rounded-xl border bg-card p-3 text-sm shadow-xl", toast.type === "success" && "border-primary text-primary", toast.type === "warning" && "border-warning text-warning", toast.type === "error" && "border-danger text-danger")} key={toast.id}>{toast.message}</div>)}</div>;
}

function useJitteredTickers() {
  const [seed, setSeed] = useState(0);
  React.useEffect(() => {
    const id = window.setInterval(() => setSeed((value) => value + 1), 1600);
    return () => window.clearInterval(id);
  }, []);
  return useMemo(() => tickers.map((ticker, index) => ({ ...ticker, bid: Number((ticker.bid + Math.sin(seed + index) * 0.00008).toFixed(String(ticker.bid).includes(".") && ticker.bid > 10 ? 3 : 5)), ask: Number((ticker.ask + Math.sin(seed + index) * 0.00008).toFixed(String(ticker.ask).includes(".") && ticker.ask > 10 ? 3 : 5)) })), [seed]);
}

function useJitteredPositions() {
  const [seed, setSeed] = useState(0);
  React.useEffect(() => {
    const id = window.setInterval(() => setSeed((value) => value + 1), 2000);
    return () => window.clearInterval(id);
  }, []);
  return useMemo(() => positions.map((position, index) => ({ ...position, pnl: Math.round(position.pnl + Math.sin(seed + index) * 42), current: Number((position.current + Math.sin(seed + index) * 0.00012).toFixed(position.pair.includes("JPY") ? 3 : 5)) })), [seed]);
}

function money(value: number) {
  return `${value < 0 ? "-" : ""}$${Math.abs(value).toLocaleString("en-US", { maximumFractionDigits: 0 })}`;
}

void format(new Date(), "yyyy-MM-dd");
