import pytest

from fslca import Request, Triangle, BomItem, ReferenceKernel, Kernel

FACTORS = {"PP-GF30": Triangle(2, 3, 4), "CF-Tape": Triangle(10, 20, 30)}


def test_computation():
    e = ReferenceKernel().compute(Request((BomItem("1", "PP-GF30", 2.0), BomItem("2", "CF-Tape", 0.5)), FACTORS))
    assert e.items[0].gwp == Triangle(4, 6, 8)
    assert e.total == Triangle(9, 16, 23)
    assert e.unmatched == ()


def test_order_preserved():
    e = ReferenceKernel().compute(Request((BomItem("b", "CF-Tape", 1), BomItem("a", "PP-GF30", 1)), FACTORS))
    assert [p.id for p in e.items] == ["b", "a"]


def test_unknown_material():
    e = ReferenceKernel().compute(
        Request((BomItem("1", "Wood", 1.0), BomItem("2", "Wood", 2.0), BomItem("3", "PP-GF30", 1.0)), FACTORS)
    )
    assert e.items[0].gwp is None and e.unmatched == ("Wood",)
    assert e.total == Triangle(2, 3, 4)


def test_unmatched_sorted():
    e = ReferenceKernel().compute(Request((BomItem("1", "Zinc", 1), BomItem("2", "Alu", 1)), FACTORS))
    assert e.unmatched == ("Alu", "Zinc")


def test_empty_bom():
    assert ReferenceKernel().compute(Request((), FACTORS)).total == Triangle.zero()


def test_material_strip():
    e = ReferenceKernel().compute(Request((BomItem("1", " PP-GF30 ", 1.0), BomItem("2", "pp-gf30", 1.0)), FACTORS))
    assert e.items[0].gwp == Triangle(2, 3, 4) and e.unmatched == ("pp-gf30",)


def test_factor_key_strip():
    a = Request((BomItem("1", "PP-GF30", 1.0),), {" PP-GF30 ": Triangle(2, 3, 4)})
    assert ReferenceKernel().compute(a).total == Triangle(2, 3, 4)


def test_negative_mass():
    with pytest.raises(ValueError):
        BomItem("1", "PP-GF30", -0.1)


@pytest.mark.parametrize("mass", [float("nan"), float("inf"), "1", True])
def test_invalid_mass(mass):
    with pytest.raises(ValueError):
        BomItem("1", "PP-GF30", mass)


def test_empty_material():
    with pytest.raises(ValueError):
        BomItem("1", "  ", 1.0)


def test_duplicate_id():
    with pytest.raises(ValueError):
        Request((BomItem("1", "PP-GF30", 1), BomItem("1", "CF-Tape", 1)), FACTORS)


def test_protocol():
    assert isinstance(ReferenceKernel(), Kernel)


def test_api_bad_input_raises_value_error():
    import pytest

    from fslca import Request, Triangle

    with pytest.raises(ValueError):
        Request((), {1: Triangle(1, 2, 3)})
    with pytest.raises(ValueError):
        Triangle(1, 2, 3).scaled("x")
    with pytest.raises(ValueError):
        Triangle.from_dict(5)
