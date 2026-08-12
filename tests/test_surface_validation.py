from pathlib import Path

import pytest

from airfoil_cfd.config import CaseConfig
from airfoil_cfd.surface_validation import extract_surface_cp, read_legacy_vtk_point_field


def test_read_vtk_and_extract_surface_cp(tmp_path: Path) -> None:
    vtk = tmp_path / "airfoil.vtk"
    vtk.write_text(
        "# vtk DataFile Version 2.0\nairfoil\nASCII\nDATASET POLYDATA\n"
        "POINTS 4 float\n0.3 0.1 0  0.3 -0.1 0  0.3 0.1 0.1  0.3 -0.1 0.1\n"
        "POLYGONS 1 5\n4 0 1 3 2\n"
        "POINT_DATA 4\nFIELD attributes 1\np 1 4 float\n-100 200 -100 200\n",
        encoding="utf-8",
    )
    points, pressure = read_legacy_vtk_point_field(vtk, "p")
    assert points.shape == (4, 3)
    assert pressure.tolist() == [-100, 200, -100, 200]
    rows = extract_surface_cp(vtk, CaseConfig(speed=10, chord=1))
    assert len(rows) == 2
    assert rows[0]["cp"] == pytest.approx(4.0)
    assert rows[1]["cp"] == pytest.approx(-2.0)
