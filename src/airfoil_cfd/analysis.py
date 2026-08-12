"""Quantitative verification metrics for generated studies."""

from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np


def _numeric_rows(path: str | Path) -> list[dict[str, float | str]]:
    with Path(path).open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return [
        {key: (value if key in {"case", "airfoil", "level"} else float(value)) for key, value in row.items()}
        for row in rows
    ]


def polar_verification(path: str | Path, attached_limit_deg: float = 8.0) -> dict[str, float]:
    """Compare the attached-flow lift slope with thin-airfoil theory."""
    rows = [row for row in _numeric_rows(path) if abs(float(row["angle_deg"])) <= attached_limit_deg]
    alpha = np.radians([float(row["angle_deg"]) for row in rows])
    lift = np.array([float(row["cl"]) for row in rows])
    slope, intercept = np.polyfit(alpha, lift, 1)
    predicted = slope * alpha + intercept
    residual = float(np.sum((lift - predicted) ** 2))
    total = float(np.sum((lift - lift.mean()) ** 2))
    theory = 2 * math.pi
    return {
        "lift_slope_per_rad": float(slope),
        "thin_airfoil_slope_per_rad": theory,
        "slope_error_percent": float(100 * (slope - theory) / theory),
        "linear_fit_r_squared": 1.0 - residual / total,
        "zero_lift_angle_deg": float(math.degrees(-intercept / slope)),
    }


def mesh_verification(path: str | Path) -> dict[str, float]:
    """Report relative medium-to-fine changes in force coefficients."""
    rows = {str(row["level"]): row for row in _numeric_rows(path)}
    medium, fine = rows["medium"], rows["fine"]
    return {
        "medium_cells": float(medium["cells"]),
        "fine_cells": float(fine["cells"]),
        "cl_relative_change_percent": float(
            100 * abs(float(fine["cl"]) - float(medium["cl"])) / abs(float(fine["cl"]))
        ),
        "cd_relative_change_percent": float(
            100 * abs(float(fine["cd"]) - float(medium["cd"])) / abs(float(fine["cd"]))
        ),
    }


def write_metrics(metrics: dict[str, float], destination: str | Path) -> Path:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("metric", "value"))
        writer.writerows(metrics.items())
    return path
