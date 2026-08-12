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


def validation_metrics(path: str | Path) -> dict[str, float]:
    """Compute absolute and RMS errors against matched experimental data."""
    rows = _numeric_rows(path)
    cl_error = np.array([float(row["cl_error"]) for row in rows])
    cd_error = np.array([float(row["cd_error"]) for row in rows])
    alpha = np.radians([float(row["angle_deg"]) for row in rows])
    computed_cl = np.array([float(row["cl"]) for row in rows])
    experiment_cl = np.array([float(row["experiment_cl"]) for row in rows])
    experiment_cd = np.array([float(row["experiment_cd"]) for row in rows])
    computed_slope = float(np.polyfit(alpha, computed_cl, 1)[0])
    experiment_slope = float(np.polyfit(alpha, experiment_cl, 1)[0])
    cl_rmse = float(np.sqrt(np.mean(cl_error**2)))
    return {
        "case_count": float(len(rows)),
        "cl_mean_absolute_error": float(np.mean(np.abs(cl_error))),
        "cl_root_mean_square_error": cl_rmse,
        "cl_normalized_rmse_percent": float(
            100 * cl_rmse / (experiment_cl.max() - experiment_cl.min())
        ),
        "computed_lift_slope_per_rad": computed_slope,
        "experimental_lift_slope_per_rad": experiment_slope,
        "lift_slope_error_percent": 100 * (computed_slope - experiment_slope) / experiment_slope,
        "cd_mean_absolute_error": float(np.mean(np.abs(cd_error))),
        "cd_root_mean_square_error": float(np.sqrt(np.mean(cd_error**2))),
        "cd_mean_relative_error_percent": float(
            100 * np.mean(np.abs(cd_error) / experiment_cd)
        ),
        "maximum_yplus": float(max(float(row["yplus_max"]) for row in rows)),
        "maximum_average_yplus": float(max(float(row["yplus_average"]) for row in rows)),
    }


def _gci_for_quantity(rows: dict[str, dict[str, float | str]], quantity: str) -> dict[str, float]:
    fine, medium, coarse = rows["fine"], rows["medium"], rows["coarse"]
    phi1, phi2, phi3 = (float(row[quantity]) for row in (fine, medium, coarse))
    r21 = math.sqrt(float(fine["cells"]) / float(medium["cells"]))
    r32 = math.sqrt(float(medium["cells"]) / float(coarse["cells"]))
    epsilon21 = phi2 - phi1
    epsilon32 = phi3 - phi2
    sign = 1.0 if epsilon32 / epsilon21 > 0 else -1.0
    order = 2.0
    for _ in range(100):
        correction = math.log((r21**order - sign) / (r32**order - sign))
        updated = abs(math.log(abs(epsilon32 / epsilon21)) + correction) / math.log(r21)
        if abs(updated - order) < 1.0e-10:
            order = updated
            break
        order = updated
    extrapolated = (r21**order * phi1 - phi2) / (r21**order - 1.0)
    gci21 = 1.25 * abs((phi1 - phi2) / phi1) / (r21**order - 1.0)
    gci32 = 1.25 * abs((phi2 - phi3) / phi2) / (r32**order - 1.0)
    return {
        f"{quantity}_observed_order": order,
        f"{quantity}_extrapolated": extrapolated,
        f"{quantity}_fine_gci_percent": 100 * gci21,
        f"{quantity}_coarse_gci_percent": 100 * gci32,
        f"{quantity}_asymptotic_ratio": gci32 / (gci21 * r21**order),
        f"{quantity}_oscillatory_convergence": 1.0 if sign < 0 else 0.0,
    }


def gci_metrics(path: str | Path) -> dict[str, float]:
    """Celik-style generalized GCI metrics for nonuniform 2D cell counts."""
    rows = {str(row["level"]): row for row in _numeric_rows(path)}
    return {**_gci_for_quantity(rows, "cl"), **_gci_for_quantity(rows, "cd")}
