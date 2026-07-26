from marketlens.common.computation_cache import ComputationCache


def test_identical_computation_is_memoized() -> None:
    calls = 0
    cache: ComputationCache[int] = ComputationCache(ttl_seconds=60)

    def calculate() -> int:
        nonlocal calls
        calls += 1
        return 42

    assert cache.get_or_compute("same-observation", calculate) == 42
    assert cache.get_or_compute("same-observation", calculate) == 42
    assert calls == 1
