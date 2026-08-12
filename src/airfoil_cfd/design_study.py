"""Two-stage NACA four-digit design-space screening and CFD confirmation."""

from __future__ import annotations

import csv
import math
from dataclasses import replace
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import yaml

from airfoil_cfd.config import CaseConfig, load_config
from airfoil_cfd.experiments import collect_case, write_rows
from airfoil_cfd.geometry import naca4_coordinates, parse_naca4
from airfoil_cfd.openfoam import run_case
from airfoil_cfd.postprocess import find_coefficient_file, parse_force_coefficients

matplotlib.use("Agg")


def thin_airfoil_coefficients(
    airfoil: str, angle_deg: float, samples: int = 4097
) -> dict[str, float]:
    """Return ideal attached-flow CL, quarter-chord Cm, and zero-lift angle."""
    profile = parse_naca4(airfoil)
    theta = np.linspace(0.0, np.pi, samples)
    x = 0.5 * (1.0 - np.cos(theta))
    slope = np.zeros_like(x)
    m, p = profile.maximum_camber, profile.camber_location
    if m > 0 and p > 0:
        forward = x < p
        slope[forward] = 2 * m / p**2 * (p - x[forward])
        slope[~forward] = 2 * m / (1 - p) ** 2 * (p - x[~forward])
    delta_theta = np.diff(theta)
    integral = lambda values: float(
        np.sum(0.5 * (values[:-1] + values[1:]) * delta_theta)
    )
    a0 = math.radians(angle_deg) - integral(slope) / math.pi
    a1 = 2.0 * integral(slope * np.cos(theta)) / math.pi
    a2 = 2.0 * integral(slope * np.cos(2.0 * theta)) / math.pi
    cl = 2.0 * math.pi * (a0 + 0.5 * a1)
    cm_c4 = -math.pi * (a1 - a2) / 4.0
    return {
        "cl_theory": cl,
        "cm_c4_theory_standard": cm_c4,
        "zero_lift_angle_deg": angle_deg - math.degrees(cl / (2.0 * math.pi)),
    }


def generate_design_space(raw: dict) -> list[dict[str, float | str]]:
    """Generate deterministic analytic rows from discrete NACA parameters."""
    rows: list[dict[str, float | str]] = []
    angle = float(raw["angle_deg"])
    positions = [int(value) for value in raw["camber_positions_tenths"]]
    for camber in (int(value) for value in raw["camber_percent"]):
        candidate_positions = [0] if camber == 0 else positions
        for position in candidate_positions:
            for thickness in (int(value) for value in raw["thickness_percent"]):
                airfoil = f"NACA{camber}{position}{thickness:02d}"
                rows.append(
                    {
                        "airfoil": airfoil,
                        "camber_percent": float(camber),
                        "camber_location_xc": float(position) / 10.0,
                        "thickness_percent": float(thickness),
                        "angle_deg": angle,
                        **thin_airfoil_coefficients(airfoil, angle),
                    }
                )
    return rows


def _load_design_study(study_path: str | Path) -> tuple[dict, CaseConfig]:
    path = Path(study_path).resolve()
    with path.open(encoding="utf-8") as stream:
        raw = yaml.safe_load(stream) or {}
    base = load_config((path.parent / raw["base"]).resolve())
    return raw, base


def collect_design_study(
    study_path: str | Path, project_root: str | Path
) -> tuple[Path, Path]:
    """Collect existing selected cases and regenerate all design reports."""
    raw, base = _load_design_study(study_path)
    root = Path(project_root).resolve()
    screening_path = write_rows(
        generate_design_space(raw), root / "results" / "design_screening.csv"
    )
    rows = []
    for airfoil in raw["cfd_airfoils"]:
        config = replace(base, airfoil=str(airfoil), angle_deg=float(raw["angle_deg"]))
        config.validate()
        case_dir = root / "cases" / "design_study" / config.airfoil.lower()
        coefficients = parse_force_coefficients(find_coefficient_file(case_dir))
        tail = coefficients[-max(1, round(0.1 * len(coefficients))) :]
        rows.append(
            {
                **collect_case(config, case_dir),
                **thin_airfoil_coefficients(config.airfoil, config.angle_deg),
                "cl_tail_std": float(np.std([row.cl for row in tail])),
                "cd_tail_std": float(np.std([row.cd for row in tail])),
                "cm_tail_std": float(np.std([row.cm for row in tail])),
            }
        )
    cfd_path = write_rows(rows, root / "results" / "design_cfd.csv")
    return screening_path, cfd_path


def run_design_study(study_path: str | Path, project_root: str | Path) -> tuple[Path, Path]:
    """Screen a discrete design space, then run selected airfoils in OpenFOAM."""
    raw, base = _load_design_study(study_path)
    root = Path(project_root).resolve()
    for airfoil in raw["cfd_airfoils"]:
        config = replace(base, airfoil=str(airfoil), angle_deg=float(raw["angle_deg"]))
        config.validate()
        run_case(config, root, root / "cases" / "design_study" / config.airfoil.lower())
    return collect_design_study(study_path, project_root)


def _read_rows(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def design_metrics(cfd_path: str | Path) -> dict[str, float]:
    """Summarize agreement and numerical quality without treating drag as an objective."""
    rows = _read_rows(cfd_path)
    theory = np.array([float(row["cl_theory"]) for row in rows])
    cfd = np.array([float(row["cl"]) for row in rows])
    slope, intercept = np.polyfit(theory, cfd, 1)
    fitted = slope * theory + intercept
    r_squared = 1.0 - float(np.sum((cfd - fitted) ** 2) / np.sum((cfd - np.mean(cfd)) ** 2))
    by_airfoil = {row["airfoil"]: row for row in rows}
    baseline = by_airfoil["NACA0012"]
    high_camber = by_airfoil["NACA4412"]
    viscous_drag = [float(row["cd_viscous"]) for row in rows]
    return {
        "cfd_case_count": float(len(rows)),
        "lift_theory_mean_absolute_error": float(np.mean(np.abs(cfd - theory))),
        "lift_theory_regression_slope": float(slope),
        "lift_theory_regression_intercept": float(intercept),
        "lift_theory_regression_r_squared": r_squared,
        "naca4412_lift_gain_percent": 100.0
        * (float(high_camber["cl"]) / float(baseline["cl"]) - 1.0),
        "maximum_yplus": max(float(row["yplus_max"]) for row in rows),
        "maximum_cl_tail_std": max(float(row["cl_tail_std"]) for row in rows),
        "viscous_drag_spread": max(viscous_drag) - min(viscous_drag),
        "pressure_drag_increase_percent": 100.0
        * (
            float(high_camber["cd_pressure"]) / float(baseline["cd_pressure"])
            - 1.0
        ),
    }


def plot_design_study(
    screening_path: str | Path, cfd_path: str | Path, destination: str | Path
) -> Path:
    """Plot the analytic design map, selected geometries, and CFD confirmation."""
    screening, cfd = _read_rows(screening_path), _read_rows(cfd_path)
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.8), constrained_layout=True)
    unique_camber_lines = [row for row in screening if float(row["thickness_percent"]) == 12]
    scatter = axes[0].scatter(
        [float(row["cm_c4_theory_standard"]) for row in unique_camber_lines],
        [float(row["cl_theory"]) for row in unique_camber_lines],
        c=[float(row["camber_location_xc"]) for row in unique_camber_lines],
        cmap="viridis",
        s=26,
        alpha=0.75,
    )
    axes[0].set(
        xlabel="Thin-airfoil $C_{m,c/4}$ (standard sign)",
        ylabel="Thin-airfoil $C_L$",
        title="Design space",
    )
    fig.colorbar(scatter, ax=axes[0], label="Camber location (x/c)")
    axes[0].text(
        0.03,
        0.03,
        "51 geometries; 17 camber lines\nThin-airfoil theory is thickness-independent",
        transform=axes[0].transAxes,
        fontsize=8,
        va="bottom",
    )
    for row in cfd:
        points = naca4_coordinates(row["airfoil"], 241)
        axes[1].plot(points[:, 0], points[:, 1], label=row["airfoil"])
    axes[1].set_aspect("equal")
    axes[1].set(ylabel="y/c", title="CFD-selected profiles")
    axes[1].legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=2)
    labels = [row["airfoil"].removeprefix("NACA") for row in cfd]
    x_values = np.arange(len(cfd))
    axes[2].bar(
        x_values - 0.18,
        [float(row["cl"]) for row in cfd],
        width=0.36,
        label="OpenFOAM RANS",
        color="#4472c4",
    )
    axes[2].bar(
        x_values + 0.18,
        [float(row["cl_theory"]) for row in cfd],
        width=0.36,
        label="Thin-airfoil theory",
        color="#ed7d31",
    )
    axes[2].set_xticks(x_values, labels)
    axes[2].set(xlabel="NACA profile", ylabel="$C_L$", title="CFD confirmation")
    axes[2].legend(fontsize=8)
    for axis in axes:
        axis.grid(alpha=0.25)
    fig.suptitle("NACA four-digit design study at 4 deg and Re = 1 million")
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path
