from forexbot.config.settings import Settings


class LiveTradingBlocked(PermissionError):
    pass


def assert_live_trading_allowed(settings: Settings, confirm_live: bool) -> None:
    if settings.read_only:
        raise LiveTradingBlocked("read_only")
    if not settings.live_mode:
        raise LiveTradingBlocked("live_mode_disabled")
    if not confirm_live:
        raise LiveTradingBlocked("confirm_live_required")
