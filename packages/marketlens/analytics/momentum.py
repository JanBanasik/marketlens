from dataclasses import dataclass

import numpy as np

from marketlens.analytics._arrays import ArrayInput, FloatArray, as_float_array


@dataclass(frozen=True)
class MomentumSnapshot:
    returns: dict[int, float | None]
    ma_distance: dict[int, float | None]
    short_term_reversal: float | None


def period_return(prices: ArrayInput, period: int) -> float | None:
    values = as_float_array(prices)
    if values.size <= period:
        return None
    return float(values[-1] / values[-period - 1] - 1.0)


def moving_average(prices: ArrayInput, window: int) -> FloatArray:
    values = as_float_array(prices)
    result = np.full(values.size, np.nan, dtype=np.float64)
    if window <= 0:
        raise ValueError("Moving-average window must be positive")
    if values.size >= window:
        weights = np.ones(window, dtype=np.float64) / window
        result[window - 1 :] = np.convolve(values, weights, mode="valid")
    return result


def momentum_snapshot(prices: ArrayInput) -> MomentumSnapshot:
    values = as_float_array(prices)
    periods = (5, 20, 60, 252)
    period_returns = {period: period_return(values, period) for period in periods}
    distances: dict[int, float | None] = {}
    for window in (20, 50, 200):
        average = moving_average(values, window)
        distances[window] = None if np.isnan(average[-1]) else float(values[-1] / average[-1] - 1)
    five_day = period_returns[5]
    twenty_day = period_returns[20]
    reversal = None if five_day is None or twenty_day is None else float(five_day - twenty_day / 4)
    return MomentumSnapshot(
        returns=period_returns, ma_distance=distances, short_term_reversal=reversal
    )
