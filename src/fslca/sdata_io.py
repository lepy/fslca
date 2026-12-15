"""Input and output of the BOM, the factors and the result as sdata objects."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

import fslca
from fslca._sdata import DataFrame
from fslca.model import BomItem, Result
from fslca.triangle import Triangle

UNIT_MASS = "kg"
UNIT_FACTOR = "kg CO2e/kg"
UNIT_RESULT = "kg CO2e"


def _table(obj: DataFrame, required: list[str], what: str) -> pd.DataFrame:
    df = obj.df
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"{what}: required column(s) missing: {', '.join(missing)}")
    return df


def bom_from_sdata(obj: DataFrame) -> tuple[BomItem, ...]:
    """Read the BOM from an sdata DataFrame (columns `material`, `mass_kg`, optional `position`)."""
    df = _table(obj, ["material", "mass_kg"], "BOM")
    attr = obj.get_column("mass_kg")
    unit = None if attr is None else attr.unit
    if unit not in (None, "", "-") and unit != UNIT_MASS:  # "-" is the sdata default
        raise ValueError(f"BOM: unit of column 'mass_kg' must be {UNIT_MASS!r}, got: {unit!r}")
    has_position = "position" in df.columns
    items = []
    for number, (_, row) in enumerate(df.iterrows(), start=1):
        identifier = str(row["position"]) if has_position else str(number)
        items.append(BomItem(identifier, row["material"], row["mass_kg"]))
    return tuple(items)


def factors_from_sdata(obj: DataFrame) -> dict[str, Triangle]:
    """Read factors (columns `material`, `gwp_min`, `gwp_mode`, `gwp_max` in kg CO2e/kg)."""
    columns = ["gwp_min", "gwp_mode", "gwp_max"]
    df = _table(obj, ["material", *columns], "Factors")
    for column in columns:
        attr = obj.get_column(column)
        unit = None if attr is None else attr.unit
        if unit != UNIT_FACTOR:
            raise ValueError(
                f"Factors: unit of column {column!r} must be {UNIT_FACTOR!r}, "
                f"got: {unit!r}"
            )
    factors: dict[str, Triangle] = {}
    for _, row in df.iterrows():
        name = str(row["material"]).strip()
        if name in factors:
            raise ValueError(f"Factors: material {name!r} given more than once")
        try:
            factors[name] = Triangle(
                float(row["gwp_min"]), float(row["gwp_mode"]), float(row["gwp_max"])
            )
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Factors: material {name!r}: {exc}") from exc
    return factors


def result_to_sdata(
    result: Result,
    bom_sname: str,
    factors_sname: str,
    kernel: str | None = None,
) -> DataFrame:
    """Represent the result as an sdata DataFrame (provenance and totals in the metadata)."""
    if kernel is None:
        kernel = f"fslca-reference {fslca.__version__}"
    nan = math.nan
    rows = []
    for p in result.items:
        t = p.gwp
        rows.append(
            {
                "position": p.id,
                "material": p.material,
                "mass_kg": float(p.mass_kg),
                "gwp_min": nan if t is None else t.min,
                "gwp_mode": nan if t is None else t.mode,
                "gwp_max": nan if t is None else t.max,
            }
        )
    df = pd.DataFrame(
        rows, columns=["position", "material", "mass_kg", "gwp_min", "gwp_mode", "gwp_max"]
    )
    obj = DataFrame(df=df, name="fslca_result")
    obj.set_column("mass_kg", unit=UNIT_MASS)
    for column in ("gwp_min", "gwp_mode", "gwp_max"):
        obj.set_column(column, unit=UNIT_RESULT)
    for name, value in (
        ("gwp_total_min", result.total.min),
        ("gwp_total_mode", result.total.mode),
        ("gwp_total_max", result.total.max),
    ):
        obj.metadata.add(name, value, unit=UNIT_RESULT, dtype="float",
                         description="Overall result of the screening LCA")
    obj.metadata.add("unmatched_materials", ";".join(result.unmatched), dtype="str",
                     description="Materials without a factor, joined with semicolons")
    obj.metadata.add("kernel", kernel, dtype="str", description="Computation kernel")
    obj.metadata.add("bom_sname", bom_sname, dtype="str", description="sname of the BOM")
    obj.metadata.add("factors_sname", factors_sname, dtype="str", description="sname of the factors")
    return obj


def write(obj: DataFrame, path: Path) -> None:
    """Write an sdata object as a JSON file."""
    Path(path).write_text(json.dumps(obj.to_dict(), ensure_ascii=False), encoding="utf-8")


def read(path: Path) -> DataFrame:
    """Read an sdata object from a JSON file."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"File {str(path)!r} is not valid JSON: {exc}") from exc
    if not isinstance(d, dict) or "data" not in d:
        raise ValueError(
            f"File {str(path)!r} is not an sdata file: expected a JSON object "
            "with sdata structure (key 'data')"
        )
    try:
        return DataFrame.from_dict(d)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f"File {str(path)!r} is not a valid sdata file: {exc!r}") from exc
