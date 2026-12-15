"""Example data for trying out the package (not verified emission factors)."""

from __future__ import annotations

import pandas as pd

from fslca._sdata import DataFrame
from fslca.sdata_io import UNIT_FACTOR, UNIT_MASS

NOTE = "Example data for trying out the package, not verified emission factors"


def example_bom() -> DataFrame:
    """Example BOM of a battery tray made of PP-GF30 and CF tape."""
    df = pd.DataFrame(
        {
            "position": ["1", "2"],
            "material": ["PP-GF30", "CF-Tape"],
            "mass_kg": [1.525, 0.553],
        }
    )
    obj = DataFrame(df=df, name="example_bom_battery_tray")
    obj.set_column("mass_kg", unit=UNIT_MASS)
    obj.metadata.add("example_data", True, dtype="bool", description="Example data")
    obj.metadata.add("note", NOTE, dtype="str", description="Note")
    return obj


def example_factors() -> DataFrame:
    """Example factors as triangular numbers in kg CO2e/kg."""
    df = pd.DataFrame(
        {
            "material": ["PP-GF30", "CF-Tape", "Steel", "Aluminium"],
            "gwp_min": [1.9, 15.0, 1.6, 6.0],
            "gwp_mode": [2.4, 22.0, 2.1, 9.0],
            "gwp_max": [3.1, 35.0, 2.8, 14.0],
        }
    )
    obj = DataFrame(df=df, name="example_factors")
    for column in ("gwp_min", "gwp_mode", "gwp_max"):
        obj.set_column(column, unit=UNIT_FACTOR)
    obj.metadata.add("example_data", True, dtype="bool", description="Example data")
    obj.metadata.add("note", NOTE, dtype="str", description="Note")
    return obj
