"""Input checks shared by the solver-independent engineering calculators."""

from typing import Annotated

import numpy as np
from pydantic import BaseModel, ConfigDict, Field


class Inputs(BaseModel):
    model_config = ConfigDict(strict=True, allow_inf_nan=False, extra="forbid")


Positive = Annotated[float, Field(gt=0)]
Nonnegative = Annotated[float, Field(ge=0)]
Fraction = Annotated[float, Field(gt=0, le=1)]
Count = Annotated[int, Field(ge=1)]


def matrix(values: list[list[float]], name: str) -> np.ndarray:
    a = np.asarray(values, dtype=float)
    if a.ndim != 2 or a.size == 0 or not np.isfinite(a).all():
        raise ValueError(f"{name} must be a finite nonempty rectangular matrix")
    return a


def unique(labels: list[str]) -> None:
    if not labels or len(labels) != len(set(labels)) or any(not x.strip() for x in labels):
        raise ValueError("Names must be unique and nonempty within each group")
