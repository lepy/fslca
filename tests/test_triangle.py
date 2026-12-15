import pytest

from fslca.triangle import Triangle


def test_sum():
    assert Triangle(1, 2, 3) + Triangle(0.5, 1, 4) == Triangle(1.5, 3, 7)


def test_scaled():
    assert Triangle(1, 2, 3).scaled(2.0) == Triangle(2, 4, 6)


def test_ordering():
    with pytest.raises(ValueError):
        Triangle(2, 1, 3)


@pytest.mark.parametrize("v", [float("nan"), float("inf")])
def test_invalid_values(v):
    with pytest.raises(ValueError):
        Triangle(v, 2, 3)


def test_negative_scaling_factor():
    with pytest.raises(ValueError):
        Triangle(1, 2, 3).scaled(-1.0)


def test_dict_roundtrip():
    d = {"min": 1.0, "mode": 2.0, "max": 3.0}
    assert Triangle.from_dict(d).to_dict() == d


def test_zero():
    assert Triangle.zero() == Triangle(0, 0, 0)


def test_phuzzy_optional():
    pytest.importorskip("phuzzy")
    assert Triangle(1, 2, 3).to_phuzzy() is not None
