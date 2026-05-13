from __future__ import annotations

import hashlib
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any

from forexbot.application.security import AuthUser, seed_users


class SettingsValidationError(ValueError):
    """Raised when profile or settings input is invalid."""


@dataclass(slots=True)
class UserProfile:
    user_id: str
    email: str
    roles: tuple[str, ...]
    created_at: str
    first_name: str = ""
    last_name: str = ""
    display_name: str = ""
    phone_number: str = ""
    timezone: str = "Europe/Madrid"
    locale: str = "en-US"
    job_title: str = ""
    company: str = "Pixtrade"
    avatar_initials: str = "PX"
    avatar_color: str = "#00e5b0"
    last_password_change_at: str | None = None


@dataclass(slots=True)
class UserSettings:
    preferences: dict[str, Any] = field(default_factory=dict)
    trading_defaults: dict[str, Any] = field(default_factory=dict)
    notifications: dict[str, Any] = field(default_factory=dict)
    display: dict[str, Any] = field(default_factory=dict)


class UserSettingsService:
    def __init__(self) -> None:
        self.profiles: dict[str, UserProfile] = {}
        self.settings: dict[str, UserSettings] = {}
        for user in seed_users():
            self.ensure_user(AuthUser(email=user.email, roles=(user.role,)))

    def ensure_user(self, user: AuthUser) -> None:
        if user.email not in self.profiles:
            display = user.email.split("@", 1)[0].replace(".", " ").title()
            self.profiles[user.email] = UserProfile(
                user_id=f"user_{hashlib.sha256(user.email.encode()).hexdigest()[:10]}",
                email=user.email,
                roles=user.roles,
                created_at=datetime(2026, 1, 2, tzinfo=UTC).isoformat(),
                first_name=display.split(" ", 1)[0],
                last_name=display.split(" ", 1)[1] if " " in display else "",
                display_name=display,
                job_title=_role_title(user.roles[0]),
                avatar_initials=_initials(display),
            )
        if user.email not in self.settings:
            self.settings[user.email] = default_settings()

    def get_profile(self, user: AuthUser) -> UserProfile:
        self.ensure_user(user)
        return self.profiles[user.email]

    def update_profile(self, user: AuthUser, patch: dict[str, Any]) -> UserProfile:
        self.ensure_user(user)
        if "email" in patch:
            raise SettingsValidationError("email_is_read_only")
        profile = self.profiles[user.email]
        cleaned = _clean_profile_patch(patch)
        for key, value in cleaned.items():
            setattr(profile, key, value)
        return profile

    def get_settings(self, user: AuthUser) -> UserSettings:
        self.ensure_user(user)
        return deepcopy(self.settings[user.email])

    def replace_settings(self, user: AuthUser, patch: dict[str, Any]) -> UserSettings:
        self.ensure_user(user)
        current = self.settings[user.email]
        merged = UserSettings(
            preferences={**current.preferences, **patch.get("preferences", {})},
            trading_defaults={
                **current.trading_defaults,
                **patch.get("trading_defaults", {}),
            },
            notifications={**current.notifications, **patch.get("notifications", {})},
            display={**current.display, **patch.get("display", {})},
        )
        self.settings[user.email] = _validate_settings(merged)
        return deepcopy(self.settings[user.email])

    def update_preferences(self, user: AuthUser, patch: dict[str, Any]) -> UserSettings:
        return self._update_section(user, "preferences", patch)

    def update_trading_defaults(self, user: AuthUser, patch: dict[str, Any]) -> UserSettings:
        return self._update_section(user, "trading_defaults", patch)

    def update_notifications(self, user: AuthUser, patch: dict[str, Any]) -> UserSettings:
        return self._update_section(user, "notifications", patch)

    def update_display(self, user: AuthUser, patch: dict[str, Any]) -> UserSettings:
        return self._update_section(user, "display", patch)

    def mark_password_changed(self, user: AuthUser) -> UserProfile:
        profile = self.get_profile(user)
        profile.last_password_change_at = datetime.now(UTC).isoformat()
        return profile

    def _update_section(self, user: AuthUser, section: str, patch: dict[str, Any]) -> UserSettings:
        self.ensure_user(user)
        current = self.settings[user.email]
        section_value = getattr(current, section)
        setattr(current, section, {**section_value, **patch})
        self.settings[user.email] = _validate_settings(current)
        return deepcopy(self.settings[user.email])


def profile_to_dict(profile: UserProfile) -> dict[str, Any]:
    return asdict(profile)


def settings_to_dict(settings: UserSettings) -> dict[str, Any]:
    return {
        "preferences": settings.preferences,
        "trading_defaults": settings.trading_defaults,
        "notifications": settings.notifications,
        "display": settings.display,
    }


def default_settings() -> UserSettings:
    return UserSettings(
        preferences={
            "default_landing_page": "/dashboard",
            "account_mode": "Paper",
            "default_currency": "USD",
            "timezone": "Europe/Madrid",
            "date_format": "YYYY-MM-DD",
            "number_format": "1,234.56",
            "pnl_display": "both",
            "confirm_before_live_trading": True,
            "compact_mode": False,
            "auto_refresh_interval": 15,
        },
        trading_defaults={
            "default_pair": "EUR_USD",
            "default_timeframe": "H1",
            "default_lot_size": 0.1,
            "default_risk_per_trade": 1.0,
            "default_stop_loss_pips": 25,
            "default_take_profit_pips": 50,
            "max_daily_loss_warning": 3.0,
            "max_open_positions_warning": 5,
            "default_slippage_tolerance": 1.2,
            "default_broker": "PaperBroker",
        },
        notifications={
            "in_app": True,
            "email": False,
            "telegram": False,
            "webhook_url": "",
            "risk_alerts": True,
            "order_events": True,
            "position_updates": True,
            "broker_connection_status": True,
            "backtest_completion": True,
            "optimization_completion": True,
            "system_health": True,
            "quiet_hours_start": "22:00",
            "quiet_hours_end": "07:00",
        },
        display={
            "accent_color": "#00e5b0",
            "density": "comfortable",
            "chart_theme": "professional",
            "bullish_candle_color": "#00e5b0",
            "bearish_candle_color": "#f85149",
            "sidebar_collapsed": False,
            "dashboard_widget_density": "balanced",
        },
    )


def _clean_profile_patch(patch: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "first_name",
        "last_name",
        "display_name",
        "phone_number",
        "timezone",
        "locale",
        "job_title",
        "company",
        "avatar_initials",
        "avatar_color",
    }
    cleaned = {key: value for key, value in patch.items() if key in allowed}
    for key, value in cleaned.items():
        if isinstance(value, str) and len(value) > 128:
            raise SettingsValidationError(f"{key}_too_long")
    if "avatar_color" in cleaned and not str(cleaned["avatar_color"]).startswith("#"):
        raise SettingsValidationError("invalid_avatar_color")
    return cleaned


def _validate_settings(settings: UserSettings) -> UserSettings:
    trading = settings.trading_defaults
    if float(trading.get("default_lot_size", 0)) <= 0:
        raise SettingsValidationError("default_lot_size_must_be_positive")
    if not 0 < float(trading.get("default_risk_per_trade", 0)) <= 10:
        raise SettingsValidationError("default_risk_per_trade_out_of_range")
    if int(trading.get("max_open_positions_warning", 0)) < 1:
        raise SettingsValidationError("max_open_positions_warning_out_of_range")
    refresh = int(settings.preferences.get("auto_refresh_interval", 0))
    if refresh < 5 or refresh > 300:
        raise SettingsValidationError("auto_refresh_interval_out_of_range")
    return settings


def _role_title(role: str) -> str:
    return {
        "Admin": "Operations Administrator",
        "Trader": "Execution Trader",
        "Quant/Researcher": "Quant Researcher",
        "Risk Manager": "Risk Manager",
        "Viewer": "Read-only Analyst",
    }.get(role, role)


def _initials(display_name: str) -> str:
    parts = [part[0] for part in display_name.split() if part]
    return "".join(parts[:2]).upper() or "PX"
