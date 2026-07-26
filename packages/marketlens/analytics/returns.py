import numpy as np

from marketlens.analytics._arrays import (
    ArrayInput,
    FloatArray,
    as_float_array,
    require_observations,
)


def simple_returns(prices: ArrayInput) -> FloatArray:
    values = as_float_array(prices)
    require_observations(values, 2)
    result = np.full(values.size, np.nan, dtype=np.float64)
    result[1:] = values[1:] / values[:-1] - 1.0
    return result


def log_returns(prices: ArrayInput) -> FloatArray:
    values = as_float_array(prices)
    require_observations(values, 2)
    if np.any(values <= 0):
        raise ValueError("Log returns require strictly positive prices")
    result = np.full(values.size, np.nan, dtype=np.float64)
    result[1:] = np.log(values[1:] / values[:-1])
    return result


def cumulative_returns(returns: ArrayInput) -> FloatArray:
    values = as_float_array(returns)
    clean = np.where(np.isnan(values), 0.0, values)
    return np.cumprod(1.0 + clean) - 1.0


def benchmark_relative_returns(
    asset_returns: ArrayInput, benchmark_returns: ArrayInput
) -> FloatArray:
    asset = as_float_array(asset_returns)
    benchmark = as_float_array(benchmark_returns)
    if asset.shape != benchmark.shape:
        raise ValueError("Asset and benchmark returns must be aligned and have equal length")
    asset_cumulative = cumulative_returns(asset)
    benchmark_cumulative = cumulative_returns(benchmark)
    return (1.0 + asset_cumulative) / (1.0 + benchmark_cumulative) - 1.0
