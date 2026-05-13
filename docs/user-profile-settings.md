# User Profile and Settings

Pixtrade stores profile and workspace settings per authenticated user. The frontend keeps settings logic inside `frontend/src/features/settings`, while backend route handlers stay thin and delegate validation/state changes to `forexbot.application.user_settings`.

## Editable Profile

Users can update name, display name, phone, timezone, locale, job title, company, avatar initials, and avatar color. Email, user id, roles, and creation date are read-only in both the UI and backend.

## Settings Sections

- Preferences: landing page, account mode, currency, formatting, refresh interval, compact mode, live confirmation.
- Trading Defaults: pair, timeframe, lot size, risk per trade, SL/TP, daily loss warning, position warning, slippage, broker.
- Notifications: in-app, email, Telegram, webhook URL, categories, quiet hours.
- Display: dark-only density, chart theme, candle colors, sidebar default, dashboard widget density.
- Sessions: active refresh sessions with revoke-other-session support.
- API Access: intentionally disabled until durable secret storage and token retention are configured.

## Backend Endpoints

- `GET /users/me/profile`
- `PATCH /users/me/profile`
- `GET /users/me/settings`
- `PUT /users/me/settings`
- `PATCH /users/me/preferences`
- `PATCH /users/me/trading-defaults`
- `PATCH /users/me/notifications`
- `PATCH /users/me/display`
- `GET /users/me/sessions`
- `DELETE /users/me/sessions/{session_id}`
- `POST /users/me/sessions/revoke-others`
- `POST /users/me/change-password`

All endpoints require JWT auth and backend RBAC guards. Frontend route visibility is only a convenience layer.

## Test Users

The local seeded users receive deterministic profiles and default settings:

- `admin@pixtrade.local`
- `trader@pixtrade.local`
- `quant@pixtrade.local`
- `risk@pixtrade.local`
- `viewer@pixtrade.local`

These credentials are development-only and must never be used in production.
