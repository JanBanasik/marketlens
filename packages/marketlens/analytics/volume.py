import numpy as np

from marketlens.analytics._arrays import ArrayInput, FloatArray, as_float_array
from marketlens.analytics.percentiles import historical_percentile


def rolling_volume_mean(volume: ArrayInput, window: int = 60) -> FloatArray:
    values = as_float_array(volume)
    result = np.full(values.size, np.nan, dtype=np.float64)
    if values.size >= window:
        result[window - 1 :] = np.convolve(values, np.ones(window) / window, mode="valid")
    return result


def rolling_volume_std(volume: ArrayInput, window: int = 60) -> FloatArray:
    values = as_float_array(volume)
    result = np.full(values.size, np.nan, dtype=np.float64)
    for index in range(window - 1, values.size):
        result[index] = np.std(values[index - window + 1 : index + 1], ddof=1)
    return result


def rolling_volume_zscore(volume: ArrayInput, window: int = 60) -> FloatArray:
    """Score each observation against the preceding window, excluding itself."""
    values = as_float_array(volume)
    result = np.full(values.size, np.nan, dtype=np.float64)
    for index in range(window, values.size):
        history = values[index - window : index]
        standard_deviation = np.std(history, ddof=1)
        if standard_deviation > 0:
            result[index] = (values[index] - np.mean(history)) / standard_deviation
        elif values[index] == np.mean(history):
            result[index] = 0.0
    return result


def volume_percentile(volume: ArrayInput, lookback: int = 252) -> float | None:
    values = as_float_array(volume)
    if values.size < 2:
        return None
    start = max(0, values.size - lookback - 1)
    return historical_percentile(values[-1], values[start:-1])
