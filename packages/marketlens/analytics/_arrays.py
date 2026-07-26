import numpy as np
import numpy.typing as npt

FloatArray = npt.NDArray[np.float64]
ArrayInput = npt.ArrayLike


def as_float_array(values: ArrayInput) -> FloatArray:
    return np.asarray(values, dtype=np.float64)


def require_observations(values: FloatArray, required: int) -> None:
    from marketlens.common.errors import InsufficientDataError

    if values.size < required:
        raise InsufficientDataError(
            f"Requires at least {required} observations; received {values.size}"
        )
