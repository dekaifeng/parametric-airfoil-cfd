from pathlib import Path

import pytest

from airfoil_cfd.postprocess import averaged_tail, parse_force_coefficients


def test_parse_and_average_coefficients(tmp_path: Path) -> None:
    path = tmp_path / "coefficient.dat"
    path.write_text("# Time Cm Cd Cl\n1 -0.1 0.02 0.5\n2 -0.2 0.04 0.7\n", encoding="utf-8")
    records = parse_force_coefficients(path)
    result = averaged_tail(records, fraction=1.0)
    assert result.cm == pytest.approx(-0.15)
    assert result.cd == pytest.approx(0.03)
    assert result.cl == pytest.approx(0.6)
