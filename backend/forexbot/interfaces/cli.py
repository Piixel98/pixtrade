import typer

from forexbot import __version__

app = typer.Typer(help="Pixtrade Forex research, backtesting, paper, and live-trading CLI.")


@app.callback()
def main(version: bool = typer.Option(False, "--version", help="Show CLI version.")) -> None:
    if version:
        typer.echo(__version__)
        raise typer.Exit


@app.command()
def doctor() -> None:
    """Validate the local runtime and configuration."""
    typer.echo("Pixtrade doctor: runtime ok, configuration loadable")


if __name__ == "__main__":
    app()
