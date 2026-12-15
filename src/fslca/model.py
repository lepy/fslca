"""Data model and protocol of the computation kernel."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Protocol, runtime_checkable

from fslca.triangle import Triangle


@dataclass(frozen=True)
class BomItem:
    """One BOM item: identifier, material and mass in kg."""

    id: str
    material: str
    mass_kg: float

    def __post_init__(self) -> None:
        if not isinstance(self.material, str) or not self.material.strip():
            raise ValueError(f"Item {self.id!r}: material must not be empty")
        object.__setattr__(self, "material", self.material.strip())
        m = self.mass_kg
        if isinstance(m, bool) or not isinstance(m, (int, float)) or not math.isfinite(m) or m < 0:
            raise ValueError(
                f"Item {self.id!r}: mass must be a finite number >= 0, got: {m!r}"
            )


@dataclass(frozen=True)
class Request:
    """BOM items and factors (material -> triangle per kg)."""

    items: tuple[BomItem, ...]
    factors: Mapping[str, Triangle]

    def __post_init__(self) -> None:
        ids = [p.id for p in self.items]
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        if duplicates:
            raise ValueError(f"Duplicate item IDs: {', '.join(map(str, duplicates))}")
        factors: dict[str, Triangle] = {}
        for key, value in self.factors.items():
            if not isinstance(key, str):
                raise ValueError(f"Factor material must be a string, got: {key!r}")
            name = key.strip()
            if name in factors:
                raise ValueError(f"Factor for material {name!r} given more than once")
            if not isinstance(value, Triangle):
                raise ValueError(f"Factor for material {name!r} must be a Triangle")
            factors[name] = value
        object.__setattr__(self, "items", tuple(self.items))
        object.__setattr__(self, "factors", MappingProxyType(factors))


@dataclass(frozen=True)
class ItemResult:
    """Result per item; `gwp` is None if no factor is available."""

    id: str
    material: str
    mass_kg: float
    gwp: Triangle | None


@dataclass(frozen=True)
class Result:
    """Overall result: items in input order, total, materials without a factor."""

    items: tuple[ItemResult, ...]
    total: Triangle
    unmatched: tuple[str, ...]


@runtime_checkable
class Kernel(Protocol):
    """Interface that every computation kernel fulfils."""

    def compute(self, request: Request) -> Result: ...
