from __future__ import annotations

import itertools
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal

from forexbot.application.backtest import (
    BacktestConfig,
    BacktestEngine,
    BacktestResult,
    BacktestStrategy,
)
from forexbot.domain.entities import Candle, Instrument
from forexbot.domain.value_objects import Symbol

StrategyFactory = Callable[[dict[str, object]], BacktestStrategy]


@dataclass(frozen=True, slots=True)
class OptimizationCandidate:
    parameters: dict[str, object]
    metrics: dict[str, Decimal]
    score: Decimal
    run_id: str


def temporal_train_test_split(
    candles: Sequence[Candle], train_fraction: Decimal = Decimal("0.7")
) -> tuple[list[Candle], list[Candle]]:
    split_at = max(1, int(len(candles) * float(train_fraction)))
    return list(candles[:split_at]), list(candles[split_at:])


def grid_search(
    parameter_grid: dict[str, Sequence[object]],
    factory: StrategyFactory,
    instruments: dict[Symbol, Instrument],
    candles: Sequence[Candle],
    config: BacktestConfig | None = None,
) -> list[OptimizationCandidate]:
    candidates = []
    keys = list(parameter_grid)
    for values in itertools.product(*(parameter_grid[key] for key in keys)):
        params = dict(zip(keys, values, strict=True))
        result = BacktestEngine(instruments, candles, factory(params), config).run()
        candidates.append(_candidate(params, result))
    return sorted(candidates, key=lambda candidate: candidate.score, reverse=True)


def random_search(
    parameter_space: dict[str, Sequence[object]],
    iterations: int,
    seed: int,
    factory: StrategyFactory,
    instruments: dict[Symbol, Instrument],
    candles: Sequence[Candle],
    config: BacktestConfig | None = None,
) -> list[OptimizationCandidate]:
    rng = random.Random(seed)
    candidates = []
    for _ in range(iterations):
        params = {key: rng.choice(list(values)) for key, values in parameter_space.items()}
        result = BacktestEngine(instruments, candles, factory(params), config).run()
        candidates.append(_candidate(params, result))
    return sorted(candidates, key=lambda candidate: candidate.score, reverse=True)


def walk_forward(
    windows: Sequence[Sequence[Candle]],
    parameter_grid: dict[str, Sequence[object]],
    factory: StrategyFactory,
    instruments: dict[Symbol, Instrument],
    config: BacktestConfig | None = None,
) -> list[OptimizationCandidate]:
    results = []
    for window in windows:
        train, test = temporal_train_test_split(list(window))
        best = grid_search(parameter_grid, factory, instruments, train, config)[0]
        validation = BacktestEngine(
            instruments, test or train, factory(best.parameters), config
        ).run()
        results.append(_candidate(best.parameters, validation))
    return results


def monte_carlo_drawdown(
    trade_returns: Sequence[Decimal], iterations: int = 500, seed: int = 42
) -> Decimal:
    if not trade_returns:
        return Decimal("0")
    rng = random.Random(seed)
    drawdowns = []
    for _ in range(iterations):
        shuffled = list(trade_returns)
        rng.shuffle(shuffled)
        equity = Decimal("1")
        peak = Decimal("1")
        max_drawdown = Decimal("0")
        for value in shuffled:
            equity *= Decimal("1") + value
            peak = max(peak, equity)
            max_drawdown = min(max_drawdown, (equity - peak) / peak)
        drawdowns.append(max_drawdown)
    drawdowns.sort()
    return drawdowns[int(len(drawdowns) * 0.05)]


def _candidate(parameters: dict[str, object], result: BacktestResult) -> OptimizationCandidate:
    score = (
        result.metrics.get("total_return", Decimal("0"))
        + result.metrics.get("profit_factor", Decimal("0")) / Decimal("10")
        + result.metrics.get("max_drawdown", Decimal("0"))
    )
    return OptimizationCandidate(parameters, result.metrics, score, result.run_id)
