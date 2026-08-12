import csv
import math
from pathlib import Path

import pytest

from airfoil_cfd.analysis import gci_metrics, polar_verification, validation_metrics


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


def test_validation_metrics(tmp_path: Path) -> None:
    path = tmp_path / "validation.csv"
    fields = [
        "angle_deg",
        "cl",
        "experiment_cl",
        "experiment_cd",
        "cl_error",
        "cd_error",
        "yplus_max",
        "yplus_average",
    ]
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerow(
            dict(zip(fields, [0, 0, 0, 0.01, 0, 0.002, 1.0, 0.5], strict=True))
        )
        writer.writerow(
            dict(zip(fields, [5, 0.5, 0.45, 0.02, 0.05, 0.004, 2.0, 1.0], strict=True))
        )
    metrics = validation_metrics(path)
    assert metrics["case_count"] == 2
    assert metrics["cl_mean_absolute_error"] == pytest.approx(0.025)
    assert metrics["maximum_yplus"] == pytest.approx(2.0)


def test_gci_metrics_recover_monotonic_order(tmp_path: Path) -> None:
    path = tmp_path / "mesh.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["level", "cells", "cl", "cd"])
        writer.writeheader()
        writer.writerows(
            [
                {"level": "coarse", "cells": 10000, "cl": 1.2, "cd": 0.03},
                {"level": "medium", "cells": 22500, "cl": 1.1, "cd": 0.02},
                {"level": "fine", "cells": 50625, "cl": 1.05556, "cd": 0.01556},
            ]
        )
    metrics = gci_metrics(path)
    assert metrics["cl_observed_order"] == pytest.approx(2.0, rel=0.02)
    assert metrics["cd_oscillatory_convergence"] == 0
