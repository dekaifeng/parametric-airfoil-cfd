import math

import pytest

from airfoil_cfd.design_study import generate_design_space, thin_airfoil_coefficients


def test_symmetric_thin_airfoil_matches_two_pi_slope() -> None:
    result = thin_airfoil_coefficients("NACA0012", 4.0)
    assert result["cl_theory"] == pytest.approx(2 * math.pi * math.radians(4.0))
    assert result["cm_c4_theory_standard"] == pytest.approx(0.0, abs=1.0e-12)
    assert result["zero_lift_angle_deg"] == pytest.approx(0.0, abs=1.0e-12)


def test_camber_produces_positive_lift_and_nose_down_moment() -> None:
    result = thin_airfoil_coefficients("NACA2412", 0.0)
    assert result["cl_theory"] == pytest.approx(0.228, rel=0.01)
    assert result["cm_c4_theory_standard"] == pytest.approx(-0.053, rel=0.02)
    assert result["zero_lift_angle_deg"] == pytest.approx(-2.08, rel=0.02)


def test_design_space_uses_one_canonical_position_for_symmetric_profiles() -> None:
    raw = {
        "angle_deg": 4,
        "camber_percent": [0, 2],
        "camber_positions_tenths": [3, 4],
        "thickness_percent": [9, 12],
    }
    rows = generate_design_space(raw)
    assert len(rows) == 6
    assert {row["airfoil"] for row in rows if row["camber_percent"] == 0} == {
        "NACA0009",
        "NACA0012",
    }
