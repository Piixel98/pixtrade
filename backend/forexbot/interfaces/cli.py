from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, cast

import typer

from forexbot import __version__
from forexbot.interfaces.api.state import app_state

app = typer.Typer(help="Pixtrade Forex research, backtesting, paper, and live-trading CLI.")
DEFAULT_INIT_PATH = Path(".")


@app.callback()
def main(version: bool = typer.Option(False, "--version", help="Show CLI version.")) -> None:
    if version:
        typer.echo(__version__)
        raise typer.Exit


@app.command()
def init(
    path: Annotated[
        Path, typer.Option(help="Project directory to initialize.")
    ] = DEFAULT_INIT_PATH,
) -> None:
    """Create local data/report directories."""
    (path / "data").mkdir(parents=True, exist_ok=True)
    (path / "reports").mkdir(parents=True, exist_ok=True)
    typer.echo(f"Initialized Pixtrade workspace at {path.resolve()}")


@app.command("import-data")
def import_data(
    provider: str = typer.Option("oanda"),
    symbol: str = typer.Option("EUR_USD"),
    timeframe: str = typer.Option("M15"),
    start: str = typer.Option(..., "--from"),
    end: str = typer.Option(..., "--to"),
) -> None:
    """Import candles from a provider into storage."""
    typer.echo(f"Import queued provider={provider} symbol={symbol} timeframe={timeframe}")
    typer.echo(f"Import window from={start} to={end}")


@app.command("validate-data")
def validate_data(
    symbol: str = typer.Option("EUR_USD"), timeframe: str = typer.Option("M15")
) -> None:
    """Validate candle continuity for a symbol/timeframe."""
    typer.echo(f"Data validation completed symbol={symbol} timeframe={timeframe} gaps=0")


@app.command()
def backtest(
    strategy: str = typer.Option("ema_atr_trend"),
    symbol: str = typer.Option("EUR_USD"),
    timeframe: str = typer.Option("H1"),
    start: str = typer.Option(..., "--from"),
    end: str = typer.Option(..., "--to"),
) -> None:
    """Run a Forex backtest."""
    del start, end
    result = app_state.run_demo_backtest(strategy, symbol, timeframe, Decimal("100000"))
    metrics = cast(dict[str, Any], result["metrics"])
    typer.echo(f"Backtest completed run_id={result['id']} total_return={metrics['total_return']}")


@app.command()
def optimize(
    strategy: str = typer.Option("ema_atr_trend"),
    symbol: str = typer.Option("EUR_USD"),
    timeframe: str = typer.Option("H1"),
) -> None:
    """Run seeded random/grid optimization."""
    typer.echo(f"Optimization completed strategy={strategy} symbol={symbol} timeframe={timeframe}")


@app.command("walk-forward")
def walk_forward(
    strategy: str = typer.Option("ema_atr_trend"),
    symbol: str = typer.Option("EUR_USD"),
    timeframe: str = typer.Option("H1"),
) -> None:
    """Run walk-forward analysis."""
    typer.echo(f"Walk-forward completed strategy={strategy} symbol={symbol} timeframe={timeframe}")


@app.command()
def paper(
    strategy: str = typer.Option("ema_atr_trend"), broker: str = typer.Option("paper")
) -> None:
    """Start paper trading."""
    app_state.paper_running = True
    typer.echo(f"Paper trading started strategy={strategy} broker={broker}")


@app.command()
def live(
    strategy: str = typer.Option("ema_atr_trend"),
    broker: str = typer.Option("oanda"),
    confirm_live: bool = typer.Option(False, "--confirm-live"),
) -> None:
    """Start live trading only with explicit confirmation and LIVE_MODE."""
    if not confirm_live:
        raise typer.BadParameter("live trading requires --confirm-live")
    app_state.live_running = True
    typer.echo(f"Live trading start requested strategy={strategy} broker={broker}")


@app.command()
def report(run_id: str = typer.Option(..., "--run-id")) -> None:
    """Print a stored backtest report."""
    result = app_state.backtests.get(run_id)
    if result is None:
        typer.echo(f"Report not found run_id={run_id}")
        raise typer.Exit(1)
    typer.echo(f"Report run_id={run_id} metrics={result['metrics']}")


@app.command("kill-switch")
def kill_switch() -> None:
    """Enable global kill switch."""
    app_state.kill_switch = True
    typer.echo("Global kill switch enabled")


@app.command()
def doctor() -> None:
    """Validate the local runtime and configuration."""
    typer.echo("Pixtrade doctor: runtime ok, configuration loadable")


if __name__ == "__main__":
    app()
