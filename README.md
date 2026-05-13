# Pixtrade

Pixtrade is a production-oriented Forex algorithmic trading framework for research, realistic backtesting, paper trading, guarded live execution, broker adapters, observability, and an operations dashboard.

## Financial Risk Warning

Forex trading can produce rapid losses, especially with leverage, gaps, spread widening, swaps, and execution failures. Pixtrade does not promise profitability. Every strategy included here is a professional template for research and validation, not a recommendation.

## Crypto vs Forex

Forex is a leveraged OTC market with bid/ask execution, 24/5 sessions, rollover swaps, margin calls, stop-out rules, quote/base currency conversion, pip values, and broker-specific execution. Crypto venues often trade 24/7 with different fee, custody, funding, and liquidity mechanics. Pixtrade is designed around Forex-specific costs and risk.

## Architecture

Backend follows Clean/Hexagonal Architecture:

- `domain`: entities, value objects, ports, calculations, order state.
- `application`: backtesting, risk, optimization, events, security.
- `infrastructure`: SQLAlchemy, market data, brokers.
- `interfaces`: FastAPI and Typer CLI.
- `strategies`: reusable quantitative templates.

Frontend is a React + TypeScript + Vite SPA with feature-oriented architecture:

- `src/main.tsx` and `src/App.tsx`: Vite SPA entrypoint and router shell.
- `components`: charts, layout, tables, UI primitives.
- `features`: auth, settings, dashboard, market, backtests, strategies, positions, orders, risk, optimization, logs.
- `lib`: API, WebSocket, formatting, validators.
- `stores`: Zustand state.

SOLID is applied through small domain services, broker/market-data ports, strategy abstractions, repository boundaries, and explicit risk policies.

## Local Install

```bash
cd backend
python -m pip install -e ".[dev]"
cd ../frontend
npm install
```

## Docker Install

```bash
docker compose up --build
```

Services:

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:3000`
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

## Environment

Copy `.env.example` to `.env` and fill only local/demo credentials. Never commit real API keys.

Important guards:

- `LIVE_MODE=false` by default.
- `READ_ONLY=false` can block live trading.
- OANDA defaults to practice API.
- Secrets are loaded as `SecretStr` and are not printed.

## Broker Setup

OANDA: set `OANDA_ACCOUNT_ID`, `OANDA_API_TOKEN`, and `OANDA_API_URL`. The adapter maps v20 account, pricing, candles, and order creation.

IBKR: set `IBKR_HOST`, `IBKR_PORT`, and `IBKR_CLIENT_ID`. The adapter is intentionally extensible for a gateway/TWS bridge.

MT5: set `MT5_LOGIN`, `MT5_SERVER`, and `MT5_PASSWORD`. The adapter validates configuration and is ready for a MetaTrader Python bridge.

## Data

Import:

```bash
forexbot import-data --provider oanda --symbol EUR_USD --timeframe M15 --from 2022-01-01 --to 2024-01-01
```

Validate:

```bash
forexbot validate-data --symbol EUR_USD --timeframe M15
```

Supported concepts include CSV, Parquet, broker import, bid/ask/mid candles, UTC normalization, Forex 24/5 sessions, gap validation, historical spreads, and resampling.

## Backtesting

```bash
forexbot backtest --strategy ema_atr_trend --symbol EUR_USD --timeframe H1 --from 2022-01-01 --to 2024-01-01
```

The engine is event-driven and models bid/ask execution, variable spread, slippage, commission, swap hooks, stop loss, take profit, gaps, warmup, no look-ahead history, margin rejection, margin protection, multi-symbol inputs, and persisted-ready results.

## Metrics

Implemented metrics include total return, win rate, trade count, profit factor, max drawdown, spread cost, slippage cost, commission cost, and swap cost. The domain is ready to extend with CAGR, Sharpe, Sortino, Calmar, expectancy, average R, recovery factor, session PnL, and Monte Carlo drawdown.

## Optimization

Pixtrade includes grid search, seeded random search, temporal train/test split, walk-forward validation, multi-metric ranking, overfitting-aware scoring hooks, export-ready candidates, and Monte Carlo drawdown estimation.

```bash
forexbot optimize --strategy ema_atr_trend --symbol EUR_USD --timeframe H1
forexbot walk-forward --strategy ema_atr_trend --symbol EUR_USD --timeframe H1
```

## Paper Trading

```bash
forexbot paper --strategy ema_atr_trend --broker paper
```

`PaperBroker` supports instruments, quotes, candles, market orders, pending order state, positions, partial closes, bid/ask PnL, duplicate client order protection, margin checks, and account snapshots.

## Live Trading

Live trading requires both:

- `LIVE_MODE=true`
- explicit `--confirm-live` or API `confirm_live=true`

```bash
forexbot live --strategy ema_atr_trend --broker oanda --confirm-live
```

## Kill Switch

```bash
forexbot kill-switch
curl -X POST http://localhost:8000/risk/kill-switch -H "content-type: application/json" -d "{\"enabled\":true}"
```

The API rejects new orders while the kill switch is enabled.

## Dashboard

The Vite SPA dashboard includes:

- Equity curve and balances.
- Interactive candlestick chart.
- Bid/ask spread status.
- Broker and strategy status.
- Backtest list and run action.
- Strategy parameter form.
- Positions, orders, risk, optimization, config, logs/audit.
- Dark mode, responsive layout, virtualized tables, TanStack Query cache, Zustand store, WebSocket helpers.
- Real `/login` and single-segment app routes for `/dashboard`, `/market`, `/charts`, `/watchlist`, `/strategies`, `/backtests`, `/lab`, `/optimization`, `/paper`, `/live`, `/positions`, `/orders`, `/trades`, `/portfolio`, `/risk`, `/brokers`, `/market-data`, `/alerts`, `/reports`, `/audit`, `/system-health`, `/users`, `/roles`, and `/settings`.

## Auth, Roles and Permissions

Local auth exposes `/auth/login`, `/auth/refresh`, `/auth/logout`, and `/auth/me`.
Access tokens are short-lived JWTs, refresh tokens rotate on every refresh, refresh reuse revokes the session, logout revokes tokens, and failed login attempts lock the seeded local user after repeated failures.

Roles: Admin, Trader, Quant/Researcher, Risk Manager, Viewer.
Permissions include dashboard, market, charts, watchlist, strategy, backtest, optimization, lab, paper, live, order, position, risk, kill switch, broker, user, role, audit, and settings capabilities.

Local development/test users are deterministic and must never be used in production:

- `admin@pixtrade.local` / `Pixtrade2026!` / Admin
- `trader@pixtrade.local` / `Trader2026!` / Trader
- `quant@pixtrade.local` / `Quant2026!` / Quant/Researcher
- `risk@pixtrade.local` / `Risk2026!` / Risk Manager
- `viewer@pixtrade.local` / `Viewer2026!` / Viewer

Rotate secrets and replace seeded users immediately outside local development.

## Lab

The Lab API is isolated from live trading and never submits broker orders:

- `POST /lab/simulations`
- `GET /lab/simulations`
- `GET /lab/simulations/{id}`
- `POST /lab/simulations/{id}/start`
- `POST /lab/simulations/{id}/pause`
- `POST /lab/simulations/{id}/resume`
- `POST /lab/simulations/{id}/stop`
- `POST /lab/simulations/{id}/step`
- `POST /lab/simulations/{id}/reset`
- `GET /lab/simulations/{id}/state`
- `WS /ws/lab/{simulation_id}`

Lab requests can be guarded with `lab:run` when a bearer token is supplied.

## Strategies

Included templates:

- EMA + ATR Trend Following.
- Donchian Channel Breakout.
- Bollinger Bands Mean Reversion.
- London Breakout.
- Volatility Breakout.
- Carry-Aware Trend.
- Ensemble Strategy.
- Baseline comparator.

Create a strategy by subclassing `BacktestStrategy` and implementing `on_candle(candle, history)`.

## Adding Brokers and Data Providers

Implement `BrokerPort` or `MarketDataProvider`, keep credentials in settings, wrap remote calls with retries/circuit breaker, add contract tests, and never log secrets.

## Testing

Backend:

```bash
cd backend
python -m ruff check forexbot tests
python -m black --check forexbot tests
python -m mypy forexbot
python -m pytest --cov=forexbot
```

Frontend:

```bash
cd frontend
npm run lint
npm run typecheck
npm test
npm run build
npm run test:e2e
```

## API

Core endpoints:

- `GET /health`, `GET /ready`
- `GET /account`, `/positions`, `/orders`, `/trades`, `/instruments`
- `GET /strategies`, `/backtests`, `/backtests/{id}`, `/metrics/{run_id}`
- `POST /backtests`, `/optimize`, `/paper/start`, `/paper/stop`, `/live/start`, `/live/stop`, `/risk/kill-switch`, `/orders`
- `DELETE /orders/{id}`
- `POST /auth/login`, `/auth/refresh`, `/auth/logout`, `GET /auth/me`
- `GET /users/me/profile`, `PATCH /users/me/profile`
- `GET /users/me/settings`, `PUT /users/me/settings`
- `PATCH /users/me/preferences`, `/users/me/trading-defaults`, `/users/me/notifications`, `/users/me/display`
- `GET /users/me/sessions`, `DELETE /users/me/sessions/{session_id}`, `POST /users/me/sessions/revoke-others`
- `POST /users/me/change-password`
- Lab endpoints listed above.
- `WS /ws/market`, `/ws/events`, `/ws/equity`, `/ws/lab/{simulation_id}`

## Profile and Settings

The `/settings` route is protected by `settings:view` and stores workspace preferences per authenticated user. The Settings UI is split into Profile, Security, Preferences, Trading Defaults, Notifications, Display, Sessions, and API Access. Email, user id, roles, and creation date are read-only in the profile form.

Backend profile and settings handlers live under `interfaces/api/routes/users.py`; business state and validation live in `application/user_settings.py`. The API uses schemas and DTO-shaped dictionaries instead of exposing ORM models. Alembic includes user profile, user settings, and user session tables for durable deployments.

Local seeded users receive deterministic profile/settings defaults at startup:

- `admin@pixtrade.local`
- `trader@pixtrade.local`
- `quant@pixtrade.local`
- `risk@pixtrade.local`
- `viewer@pixtrade.local`

Security behavior:

- profile update never accepts email changes.
- password changes verify the current password and revoke other refresh sessions.
- session revocation invalidates refresh sessions backend-side.
- settings updates emit audit events.
- API token creation is intentionally disabled until a durable secret vault and retention policy are configured.

## Deployment

Use Docker Compose for local/staging. For production, run backend and frontend as separate services, restrict DB credentials, terminate TLS at an ingress, pin broker egress, ship JSON logs, and run migrations before rollout.

## Commit Policy

The repository is built with Conventional Commits and phase-based commits. Keep every functional change separately testable.

## Roadmap

- Production-grade IBKR and MT5 execution bridges.
- Full async PostgreSQL persistence for every run.
- More metrics and broker-specific swap calendars.
- Real news provider integration.
- Bayesian optimization backend.

## Known Limitations

External live brokers require credentials and environment-specific bridges. Included strategies are templates and must be validated against high-quality data, costs, slippage, swaps, walk-forward, and paper trading before any live use.

## Pre-Live Checklist

- Confirm account is demo or intended live account.
- Confirm `LIVE_MODE=true` only for live deployment.
- Confirm `READ_ONLY=false` only when execution is intended.
- Validate data quality and gaps.
- Run backtests with spread/slippage/commission/swap.
- Run walk-forward and out-of-sample validation.
- Run paper trading.
- Verify margin, exposure, kill switch, and duplicate order protection.
- Verify broker health and logs.
- Start live only with explicit confirmation.

