import numpy as np

from marketlens.analytics._arrays import ArrayInput, FloatArray, as_float_array


def rolling_correlation(
    asset_returns: ArrayInput, benchmark_returns: ArrayInput, window: int = 60
) -> FloatArray:
    asset = as_float_array(asset_returns)
    benchmark = as_float_array(benchmark_returns)
    if asset.shape != benchmark.shape:
        raise ValueError("Return series must be aligned")
    result = np.full(asset.size, np.nan, dtype=np.float64)
    for index in range(window - 1, asset.size):
        left = asset[index - window + 1 : index + 1]
        right = benchmark[index - window + 1 : index + 1]
        valid = np.isfinite(left) & np.isfinite(right)
        if np.sum(valid) >= window and np.std(left[valid]) > 0 and np.std(right[valid]) > 0:
            result[index] = np.corrcoef(left[valid], right[valid])[0, 1]
    return result
