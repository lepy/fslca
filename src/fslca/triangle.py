"""Triangular number as value type for fuzzy parameters and results."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Triangle:
    """Triangular number with minimum, most likely value (mode) and maximum.

    Negative values are allowed (credits).
    """

    min: float
    mode: float
    max: float

    def __post_init__(self) -> None:
        for name in ("min", "mode", "max"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"Value '{name}' must be a number, got: {value!r}")
            if not math.isfinite(value):
                raise ValueError(f"Value '{name}' must be finite, got: {value!r}")
        if not self.min <= self.mode <= self.max:
            raise ValueError(
                "Triangle requires min <= mode <= max, got: "
                f"min={self.min}, mode={self.mode}, max={self.max}"
            )

    @classmethod
    def zero(cls) -> Triangle:
        """Neutral element of addition (0, 0, 0)."""
        return cls(0.0, 0.0, 0.0)

    def __add__(self, other: Triangle) -> Triangle:
        if not isinstance(other, Triangle):
            return NotImplemented
        return Triangle(self.min + other.min, self.mode + other.mode, self.max + other.max)

    def scaled(self, factor: float) -> Triangle:
        """Multiply all three values by a non-negative factor."""
        if (
            isinstance(factor, bool)
            or not isinstance(factor, (int, float))
            or not math.isfinite(factor)
            or factor < 0
        ):
            raise ValueError(f"Scaling factor must be finite and non-negative, got: {factor!r}")
        return Triangle(self.min * factor, self.mode * factor, self.max * factor)

    def to_dict(self) -> dict[str, float]:
        return {"min": self.min, "mode": self.mode, "max": self.max}

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> Triangle:
        if not isinstance(d, Mapping):
            raise ValueError(f"Triangle: mapping expected, got: {d!r}")
        missing = [k for k in ("min", "mode", "max") if k not in d]
        if missing:
            raise ValueError(f"Triangle: missing keys: {', '.join(missing)}")
        return cls(d["min"], d["mode"], d["max"])

    def to_phuzzy(self):
        """Return the triangular number as `phuzzy.Triangle` (optional dependency)."""
        try:
            from phuzzy import Triangle
        except ImportError as exc:
            raise ImportError("phuzzy is not installed: pip install fslca[phuzzy]") from exc
        return Triangle(alpha0=[self.min, self.max], alpha1=[self.mode])
