import numpy as np

from marketlens.analytics._arrays import ArrayInput, FloatArray, as_float_array


def historical_percentile(value: float, history: ArrayInput) -> float | None:
    values = as_float_array(history)
    values = values[np.isfinite(values)]
    if values.size == 0 or not np.isfinite(value):
        return None
    below = np.sum(values < value)
    equal = np.sum(values == value)
    return float((below + 0.5 * equal) / values.size * 100.0)


def empirical_exceedance_frequency(
    value: float, history: ArrayInput, absolute: bool = True
) -> float | None:
    values = as_float_array(history)
    values = values[np.isfinite(values)]
    if values.size == 0 or not np.isfinite(value):
        return None
    comparable = np.abs(values) >= abs(value) if absolute else values >= value
    return float(np.mean(comparable))


def rolling_zscore(values: ArrayInput, window: int = 60) -> FloatArray:
    array = as_float_array(values)
    result = np.full(array.size, np.nan, dtype=np.float64)
    for index in range(window, array.size):
        sample = array[index - window : index]
        sample = sample[np.isfinite(sample)]
        if sample.size == window:
            deviation = np.std(sample, ddof=1)
            result[index] = (
                0.0
                if deviation == 0 and array[index] == np.mean(sample)
                else (array[index] - np.mean(sample)) / deviation
            )
    return result
