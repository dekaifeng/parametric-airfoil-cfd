"""Surface pressure extraction and comparison with NASA reference data."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

from airfoil_cfd.config import CaseConfig

matplotlib.use("Agg")


def read_legacy_vtk_point_field(
    path: str | Path, field_name: str
) -> tuple[np.ndarray, np.ndarray]:
    """Read points and one point field from an ASCII legacy VTK file."""
    tokens = Path(path).read_text(encoding="utf-8").split()
    points_index = tokens.index("POINTS")
    point_count = int(tokens[points_index + 1])
    start = points_index + 3
    points = np.array(tokens[start : start + 3 * point_count], dtype=float).reshape(-1, 3)
    point_data_index = tokens.index("POINT_DATA")
    cursor = point_data_index + 3
    field_count = int(tokens[cursor + 1])
    cursor += 2
    for _ in range(field_count):
        name = tokens[cursor]
        components = int(tokens[cursor + 1])
        tuples = int(tokens[cursor + 2])
        cursor += 4
        size = components * tuples
        values = np.array(tokens[cursor : cursor + size], dtype=float)
        cursor += size
        if name == field_name:
            return points, values.reshape(tuples, components).squeeze()
    raise ValueError(f"point field {field_name!r} not found in {path}")


def extract_surface_cp(
    vtk_path: str | Path, config: CaseConfig
) -> list[dict[str, float | str]]:
    """Extract de-duplicated upper/lower surface Cp from a patch VTK file."""
    points, pressure = read_legacy_vtk_point_field(vtk_path, "p")
    front = np.isclose(points[:, 2], points[:, 2].min(), atol=1.0e-12)
    groups: dict[tuple[float, float], list[float]] = {}
    for point, value in zip(points[front], pressure[front], strict=True):
        key = (round(float(point[0]), 10), round(float(point[1]), 10))
        groups.setdefault(key, []).append(float(value))
    dynamic_pressure = 0.5 * config.speed**2
    rows: list[dict[str, float | str]] = []
    for (x, y), values in groups.items():
        if abs(y) < 1.0e-10:
            continue
        rows.append(
            {
                "surface": "upper" if y > 0 else "lower",
                "x_over_c": x / config.chord,
                "y_over_c": y / config.chord,
                "cp": float(np.mean(values) / dynamic_pressure),
            }
        )
    return sorted(rows, key=lambda row: (str(row["surface"]), float(row["x_over_c"])))


def read_tmr_cp(path: str | Path) -> list[dict[str, float | str]]:
    """Read a TMR Tecplot-style x, z, Cp file."""
    rows: list[dict[str, float | str]] = []
    for raw_line in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", "VARIABLES", "ZONE")):
            continue
        values = line.split()
        if len(values) != 3:
            continue
        x, y, cp = (float(value) for value in values)
        if abs(y) < 1.0e-12:
            continue
        rows.append(
            {
                "surface": "upper" if y > 0 else "lower",
                "x_over_c": x,
                "y_over_c": y,
                "cp": cp,
            }
        )
    if not rows:
        raise ValueError(f"no Cp rows found in {path}")
    return rows


def write_surface_rows(rows: list[dict], destination: str | Path) -> Path:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def cp_error_metrics(
    computed: list[dict[str, float | str]], reference: list[dict[str, float | str]]
) -> dict[str, float]:
    """Compare Cp away from the singular leading edge and trailing-edge base."""
    errors: list[float] = []
    surface_errors: dict[str, list[float]] = {"upper": [], "lower": []}
    for surface, collected_errors in surface_errors.items():
        target = [row for row in computed if row["surface"] == surface]
        source = [row for row in reference if row["surface"] == surface]
        source = sorted(source, key=lambda row: float(row["x_over_c"]))
        ref_x = np.array([float(row["x_over_c"]) for row in source])
        ref_cp = np.array([float(row["cp"]) for row in source])
        for row in target:
            x = float(row["x_over_c"])
            if not 0.002 <= x <= 0.98:
                continue
            error = float(row["cp"]) - float(np.interp(x, ref_x, ref_cp))
            errors.append(error)
            collected_errors.append(error)
    array = np.array(errors)
    return {
        "comparison_points": float(len(errors)),
        "cp_mean_absolute_error": float(np.mean(np.abs(array))),
        "cp_root_mean_square_error": float(np.sqrt(np.mean(array**2))),
        "upper_cp_mean_absolute_error": float(np.mean(np.abs(surface_errors["upper"]))),
        "lower_cp_mean_absolute_error": float(np.mean(np.abs(surface_errors["lower"]))),
    }


def plot_cp_comparison(
    computed: list[dict[str, float | str]],
    fun3d: list[dict[str, float | str]],
    cfl3d: list[dict[str, float | str]],
    destination: str | Path,
) -> Path:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8.5, 5), constrained_layout=True)
    colors = {"upper": "#1f77b4", "lower": "#d62728"}
    for surface in ("upper", "lower"):
        for rows, linestyle, label in (
            (fun3d, "-", f"NASA FUN3D {surface}"),
            (cfl3d, "--", f"NASA CFL3D {surface}"),
        ):
            subset = sorted(
                (row for row in rows if row["surface"] == surface),
                key=lambda row: float(row["x_over_c"]),
            )
            ax.plot(
                [row["x_over_c"] for row in subset],
                [row["cp"] for row in subset],
                linestyle,
                color=colors[surface],
                linewidth=1.2,
                label=label,
            )
        subset = [row for row in computed if row["surface"] == surface]
        ax.plot(
            [row["x_over_c"] for row in subset],
            [row["cp"] for row in subset],
            "o",
            color=colors[surface],
            markerfacecolor="none",
            markersize=3.2,
            markevery=max(1, len(subset) // 45),
            label=f"OpenFOAM {surface}",
        )
    ax.set(xlabel="x/c", ylabel="$C_p$", xlim=(-0.01, 1.01), title="NACA0012 surface pressure")
    ax.invert_yaxis()
    ax.grid(alpha=0.25)
    ax.legend(ncol=2, fontsize=8)
    fig.suptitle("Re = 6 million, angle of attack = 10 deg")
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path
