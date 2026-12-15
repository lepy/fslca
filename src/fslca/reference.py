"""Reference computation: mass times factor per item, summed over the BOM."""

from __future__ import annotations

from fslca.model import ItemResult, Request, Result
from fslca.triangle import Triangle


class ReferenceKernel:
    """Simple computation kernel in pure Python (triangle arithmetic)."""

    def compute(self, request: Request) -> Result:
        results: list[ItemResult] = []
        missing: set[str] = set()
        total = Triangle.zero()
        for p in request.items:
            factor = request.factors.get(p.material)
            gwp = None if factor is None else factor.scaled(p.mass_kg)
            if gwp is None:
                missing.add(p.material)
            else:
                total = total + gwp
            results.append(ItemResult(p.id, p.material, p.mass_kg, gwp))
        return Result(tuple(results), total, tuple(sorted(missing)))
