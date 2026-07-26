import numpy as np

from marketlens.analytics._arrays import ArrayInput, FloatArray, as_float_array


def rolling_realized_volatility(
    returns: ArrayInput, window: int = 20, annualization_factor: int = 252
) -> FloatArray:
    if window < 2 or annualization_factor <= 0:
        raise ValueError("Window must be at least 2 and annualization factor must be positive")
    values = as_float_array(returns)
    result = np.full(values.size, np.nan, dtype=np.float64)
    for index in range(window - 1, values.size):
        sample = values[index - window + 1 : index + 1]
        sample = sample[np.isfinite(sample)]
        if sample.size >= window:
            result[index] = np.std(sample, ddof=1) * np.sqrt(annualization_factor)
    return result
