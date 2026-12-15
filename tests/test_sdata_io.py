import math

import pandas as pd
import pytest
from sdata.sclass import DataFrame

import fslca
from fslca import (
    Request,
    ReferenceKernel,
    example_bom,
    example_factors,
    bom_from_sdata,
    result_to_sdata,
    factors_from_sdata,
    read,
    write,
)


def _compute(bom, factors):
    request = Request(bom_from_sdata(bom), factors_from_sdata(factors))
    e = ReferenceKernel().compute(request)
    return result_to_sdata(e, bom.sname, factors.sname)


def _value(obj, name):
    return obj.metadata.get(name).value


def test_example_computation():
    res = _compute(example_bom(), example_factors())
    assert _value(res, "gwp_total_min") == pytest.approx(1.525 * 1.9 + 0.553 * 15)
    assert _value(res, "gwp_total_mode") == pytest.approx(1.525 * 2.4 + 0.553 * 22)
    assert _value(res, "gwp_total_max") == pytest.approx(1.525 * 3.1 + 0.553 * 35)
    assert _value(res, "gwp_total_min") == pytest.approx(11.1925)
    assert _value(res, "gwp_total_mode") == pytest.approx(15.826)
    assert _value(res, "gwp_total_max") == pytest.approx(24.0825)
    assert res.metadata.get("gwp_total_mode").unit == "kg CO2e"
    assert _value(res, "unmatched_materials") == ""
    assert _value(res, "kernel") == f"fslca-reference {fslca.__version__}"
    assert res.name == "fslca_result"
    assert res.get_column("mass_kg").unit == "kg"
    assert res.get_column("gwp_mode").unit == "kg CO2e"


def test_example_data_flagged():
    for obj in (example_bom(), example_factors()):
        assert _value(obj, "example_data") is True
        assert _value(obj, "note") == "Example data for trying out the package, not verified emission factors"


def test_file_roundtrip(tmp_path):
    res = _compute(example_bom(), example_factors())
    path = tmp_path / "result.json"
    write(res, path)
    new = read(path)
    pd.testing.assert_frame_equal(new.df, res.df)
    assert _value(new, "gwp_total_mode") == pytest.approx(15.826)
    assert new.metadata.get("gwp_total_mode").unit == "kg CO2e"
    assert _value(new, "bom_sname") == _value(res, "bom_sname")
    assert new.get_column("mass_kg").unit == "kg"
    assert new.get_column("gwp_max").unit == "kg CO2e"


def test_read_invalid_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON"):
        read(path)


def test_extra_columns_ignored():
    bom = DataFrame(
        df=pd.DataFrame({"material": ["Steel"], "mass_kg": [2.0], "remark": ["x"], "position": ["A"]}),
        name="b",
    )
    items = bom_from_sdata(bom)
    assert len(items) == 1 and items[0].id == "A" and items[0].mass_kg == 2.0


def test_without_position():
    bom = DataFrame(df=pd.DataFrame({"material": ["Steel", "Aluminium"], "mass_kg": [1.0, 2.0]}), name="b")
    assert [p.id for p in bom_from_sdata(bom)] == ["1", "2"]


def test_missing_column():
    bom = DataFrame(df=pd.DataFrame({"material": ["Steel"]}), name="b")
    with pytest.raises(ValueError, match="mass_kg"):
        bom_from_sdata(bom)
    fac = DataFrame(df=pd.DataFrame({"material": ["Steel"], "gwp_min": [1.0]}), name="f")
    with pytest.raises(ValueError, match="gwp_mode"):
        factors_from_sdata(fac)


def test_wrong_unit():
    fac = example_factors()
    fac.set_column("gwp_mode", unit="g CO2e/g")
    with pytest.raises(ValueError, match="gwp_mode"):
        factors_from_sdata(fac)
    without = DataFrame(
        df=pd.DataFrame({"material": ["S"], "gwp_min": [1.0], "gwp_mode": [1.0], "gwp_max": [1.0]}),
        name="f",
    )
    with pytest.raises(ValueError):
        factors_from_sdata(without)


def test_unknown_material_nan():
    bom = DataFrame(
        df=pd.DataFrame({"material": ["PP-GF30", "Unobtanium"], "mass_kg": [1.0, 1.0]}), name="b"
    )
    res = _compute(bom, example_factors())
    row = res.df[res.df["material"] == "Unobtanium"].iloc[0]
    assert math.isnan(row["gwp_min"]) and math.isnan(row["gwp_mode"]) and math.isnan(row["gwp_max"])
    assert _value(res, "unmatched_materials") == "Unobtanium"


def test_provenance():
    bom, fac = example_bom(), example_factors()
    res = _compute(bom, fac)
    assert _value(res, "bom_sname") == bom.sname
    assert _value(res, "factors_sname") == fac.sname


def test_bom_mass_unit_gram_rejected():
    obj = example_bom()
    obj.set_column("mass_kg", unit="g")
    with pytest.raises(ValueError, match="'g'"):
        bom_from_sdata(obj)


def test_bom_mass_unit_missing_accepted():
    obj = example_bom()
    obj.set_column("mass_kg", unit="")
    assert len(bom_from_sdata(obj)) == 2
    plain = DataFrame(df=obj.df.copy(), name="plain")
    assert len(bom_from_sdata(plain)) == 2


def test_factor_errors_name_the_material():
    for column, value in (("gwp_mode", float("nan")), ("gwp_mode", "abc"), ("gwp_min", 99.0)):
        obj = example_factors()
        obj.df[column] = obj.df[column].astype(object)
        obj.df.loc[1, column] = value
        with pytest.raises(ValueError, match="CF-Tape"):
            factors_from_sdata(obj)
