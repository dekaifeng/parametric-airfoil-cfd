from pathlib import Path

import pytest

from airfoil_cfd.postprocess import (
    averaged_force_tail,
    averaged_tail,
    parse_force_coefficients,
    parse_force_components,
    parse_yplus_log,
)


def test_parse_and_average_coefficients(tmp_path: Path) -> None:
    path = tmp_path / "coefficient.dat"
    path.write_text("# Time Cm Cd Cl\n1 -0.1 0.02 0.5\n2 -0.2 0.04 0.7\n", encoding="utf-8")
    records = parse_force_coefficients(path)
    result = averaged_tail(records, fraction=1.0)
    assert result.cm == pytest.approx(-0.15)
    assert result.cd == pytest.approx(0.03)
    assert result.cl == pytest.approx(0.6)


def test_parse_final_yplus_summary(tmp_path: Path) -> None:
    path = tmp_path / "log.foamRun"
    path.write_text(
        "patch airfoil y+ : min = 0.2, max = 4.1, average = 1.3\n"
        "patch airfoil y+ : min = 0.3, max = 3.9, average = 1.2\n",
        encoding="utf-8",
    )
    result = parse_yplus_log(path)
    assert result.minimum == pytest.approx(0.3)
    assert result.maximum == pytest.approx(3.9)
    assert result.average == pytest.approx(1.2)


def test_parse_and_average_force_components(tmp_path: Path) -> None:
    path = tmp_path / "forces.dat"
    path.write_text(
        "# Time forces(pressure viscous) moments(pressure viscous)\n"
        "1 (((2 4 0) (1 2 0)) ((0 0 3) (0 0 1)))\n"
        "2 (((4 6 0) (3 4 0)) ((0 0 5) (0 0 3)))\n",
        encoding="utf-8",
    )
    result = averaged_force_tail(parse_force_components(path), fraction=1.0)
    assert result.pressure == pytest.approx((3, 5, 0))
    assert result.viscous == pytest.approx((2, 3, 0))
