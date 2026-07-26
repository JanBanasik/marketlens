from dataclasses import dataclass

import numpy as np

from marketlens.analytics._arrays import ArrayInput, FloatArray, as_float_array
from marketlens.common.errors import InsufficientDataError


@dataclass(frozen=True)
class DrawdownSummary:
    series: FloatArray
    running_peak: FloatArray
    current: float
    maximum: float
    current_duration: int
    maximum_duration: int


def drawdown_analysis(prices: ArrayInput) -> DrawdownSummary:
    values = as_float_array(prices)
    if values.size == 0:
        raise InsufficientDataError("Drawdown analysis requires at least one observation")
    peaks = np.maximum.accumulate(values)
    drawdowns = values / peaks - 1.0
    current_duration = 0
    maximum_duration = 0
    running_duration = 0
    for value in drawdowns:
        if value < 0:
            running_duration += 1
            maximum_duration = max(maximum_duration, running_duration)
        else:
            running_duration = 0
    current_duration = running_duration
    return DrawdownSummary(
        series=drawdowns,
        running_peak=peaks,
        current=float(drawdowns[-1]),
        maximum=float(np.min(drawdowns)),
        current_duration=current_duration,
        maximum_duration=maximum_duration,
    )


def rolling_max_drawdown(prices: ArrayInput, window: int = 252) -> FloatArray:
    values = as_float_array(prices)
    result = np.full(values.size, np.nan, dtype=np.float64)
    for index in range(window - 1, values.size):
        sample = values[index - window + 1 : index + 1]
        peaks = np.maximum.accumulate(sample)
        result[index] = np.min(sample / peaks - 1.0)
    return result
