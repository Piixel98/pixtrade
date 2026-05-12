from typer.testing import CliRunner

from forexbot.interfaces.cli import app


def test_cli_doctor() -> None:
    result = CliRunner().invoke(app, ["doctor"])

    assert result.exit_code == 0
    assert "runtime ok" in result.stdout


def test_cli_backtest_runs() -> None:
    result = CliRunner().invoke(
        app,
        [
            "backtest",
            "--strategy",
            "baseline_buy_hold",
            "--symbol",
            "EUR_USD",
            "--timeframe",
            "M1",
            "--from",
            "2024-01-01",
            "--to",
            "2024-01-02",
        ],
    )

    assert result.exit_code == 0
    assert "Backtest completed" in result.stdout


def test_cli_live_requires_confirmation() -> None:
    result = CliRunner().invoke(app, ["live"])

    assert result.exit_code != 0
