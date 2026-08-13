from pathlib import Path

import pytest

from airfoil_cfd.experiments import write_rows
from airfoil_cfd.operating_envelope import envelope_metrics, envelope_summary


def test_envelope_summary_applies_explicit_constraints(tmp_path: Path) -> None:
    rows = []
    for airfoil, intercept, moment in (
        ("NACA0012", 0.0, 0.01),
        ("NACA2412", 0.2, 0.04),
        ("NACA4412", 0.4, 0.08),
    ):
        for angle in (0.0, 4.0, 8.0):
            rows.append(
                {
                    "airfoil": airfoil,
                    "angle_deg": angle,
                    "cl": intercept + 0.1 * angle,
                    "cm": moment,
                    "yplus_max": 1.0,
                    "cl_tail_std": 1.0e-6,
                }
            )
    path = write_rows(rows, tmp_path / "envelope.csv")
    summary = envelope_summary(path)
    by_airfoil = {row["airfoil"]: row for row in summary}
    assert by_airfoil["NACA0012"]["balanced_candidate"] == 0
    assert by_airfoil["NACA2412"]["balanced_candidate"] == 1
    assert by_airfoil["NACA4412"]["balanced_candidate"] == 0
    assert by_airfoil["NACA2412"]["lift_curve_slope_per_deg"] == pytest.approx(0.1)
    metrics = envelope_metrics(summary)
    assert metrics["balanced_candidate_count"] == 1
    assert metrics["minimum_lift_curve_r_squared"] == pytest.approx(1.0)
