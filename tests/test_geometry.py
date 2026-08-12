import numpy as np
import pytest

from airfoil_cfd.geometry import naca4_coordinates, parse_naca4, signed_area


def test_parse_naca_2412() -> None:
    profile = parse_naca4("NACA2412")
    assert profile.maximum_camber == pytest.approx(0.02)
    assert profile.camber_location == pytest.approx(0.4)
    assert profile.thickness == pytest.approx(0.12)


def test_symmetric_profile_is_closed_and_symmetric() -> None:
    points = naca4_coordinates("0012", 161)
    assert points.shape == (161, 2)
    assert np.linalg.norm(points[0] - points[-1]) < 1e-12
    assert points[:, 0].min() == pytest.approx(0.0)
    assert points[:, 0].max() == pytest.approx(1.0)
    assert points[:, 1].max() == pytest.approx(-points[:, 1].min(), rel=1e-12)
    assert signed_area(points) > 0


def test_rejects_bad_designation() -> None:
    with pytest.raises(ValueError):
        parse_naca4("NACA12")


def test_standard_profile_has_finite_trailing_edge() -> None:
    points = naca4_coordinates("0012", 161, closed_trailing_edge=False)
    assert points[0, 0] == pytest.approx(1.0)
    assert points[-1, 0] == pytest.approx(1.0)
    assert points[0, 1] - points[-1, 1] == pytest.approx(0.00252, rel=1.0e-6)
