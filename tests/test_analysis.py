import csv
import math
from pathlib import Path

import pytest

from airfoil_cfd.analysis import polar_verification


def test_thin_airfoil_slope_recovery(tmp_path: Path) -> None:
    path = tmp_path / "polar.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["angle_deg", "cl"])
        writer.writeheader()
        for angle in (-4, 0, 4, 8):
            writer.writerow({"angle_deg": angle, "cl": 2 * math.pi * math.radians(angle)})
    metrics = polar_verification(path)
    assert metrics["lift_slope_per_rad"] == pytest.approx(2 * math.pi)
    assert metrics["linear_fit_r_squared"] == pytest.approx(1.0)
