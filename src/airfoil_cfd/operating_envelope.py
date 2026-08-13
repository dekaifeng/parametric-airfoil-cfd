"""Multi-angle operating-envelope study for selected NACA profiles."""

from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import yaml

from airfoil_cfd.config import CaseConfig, load_config
from airfoil_cfd.experiments import collect_case, write_rows
from airfoil_cfd.openfoam import run_case
from airfoil_cfd.postprocess import find_coefficient_file, parse_force_coefficients

matplotlib.use("Agg")


def _load_study(path: str | Path) -> tuple[dict, CaseConfig]:
    study_path = Path(path).resolve()
    with study_path.open(encoding="utf-8") as stream:
        raw = yaml.safe_load(stream) or {}
    return raw, load_config((study_path.parent / raw["base"]).resolve())


def _case_dir(root: Path, airfoil: str, angle: float, reuse_angle: float) -> Path:
    if angle == reuse_angle:
        return root / "cases" / "design_study" / airfoil.lower()
    angle_name = f"m{abs(angle):g}" if angle < 0 else f"p{angle:g}"
    return root / "cases" / "operating_envelope" / airfoil.lower() / angle_name


def _collect(config: CaseConfig, case_dir: Path) -> dict[str, float | int | str]:
    coefficients = parse_force_coefficients(find_coefficient_file(case_dir))
    tail = coefficients[-max(1, round(0.1 * len(coefficients))) :]
    return {
        **collect_case(config, case_dir),
        "cl_tail_std": float(np.std([row.cl for row in tail])),
        "cd_tail_std": float(np.std([row.cd for row in tail])),
        "cm_tail_std": float(np.std([row.cm for row in tail])),
    }


def collect_operating_envelope(study_path: str | Path, project_root: str | Path) -> Path:
    """Collect completed operating points, including the reused design cases."""
    raw, base = _load_study(study_path)
    root = Path(project_root).resolve()
    reuse_angle = float(raw.get("reuse_design_angle_deg", 4.0))
    rows = []
    for airfoil in raw["airfoils"]:
        for angle in raw["angles_deg"]:
            config = replace(base, airfoil=str(airfoil), angle_deg=float(angle))
            rows.append(
                _collect(
                    config,
                    _case_dir(root, config.airfoil, config.angle_deg, reuse_angle),
                )
            )
    return write_rows(rows, root / "results" / "operating_envelope.csv")


def run_operating_envelope(study_path: str | Path, project_root: str | Path) -> Path:
    """Run missing non-reused operating points and collect the full matrix."""
    raw, base = _load_study(study_path)
    root = Path(project_root).resolve()
    reuse_angle = float(raw.get("reuse_design_angle_deg", 4.0))
    for airfoil in raw["airfoils"]:
        for angle in raw["angles_deg"]:
            angle = float(angle)
            if angle == reuse_angle:
                continue
            config = replace(base, airfoil=str(airfoil), angle_deg=angle)
            config.validate()
            run_case(config, root, _case_dir(root, config.airfoil, angle, reuse_angle))
    return collect_operating_envelope(study_path, project_root)


def _read_rows(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def envelope_summary(
    csv_path: str | Path,
    *,
    design_angle_deg: float = 4.0,
    minimum_design_cl: float = 0.55,
    maximum_abs_cm: float = 0.06,
) -> list[dict[str, float | str]]:
    """Fit attached lift curves and evaluate transparent design constraints."""
    source = _read_rows(csv_path)
    summaries = []
    for airfoil in sorted({row["airfoil"] for row in source}):
        rows = sorted(
            (row for row in source if row["airfoil"] == airfoil),
            key=lambda row: float(row["angle_deg"]),
        )
        alpha = np.array([float(row["angle_deg"]) for row in rows])
        lift = np.array([float(row["cl"]) for row in rows])
        slope, intercept = np.polyfit(alpha, lift, 1)
        fitted = slope * alpha + intercept
        r_squared = 1.0 - float(
            np.sum((lift - fitted) ** 2) / np.sum((lift - np.mean(lift)) ** 2)
        )
        design = min(rows, key=lambda row: abs(float(row["angle_deg"]) - design_angle_deg))
        lift_pass = float(design["cl"]) >= minimum_design_cl
        moment_pass = max(abs(float(row["cm"])) for row in rows) <= maximum_abs_cm
        summaries.append(
            {
                "airfoil": airfoil,
                "lift_curve_slope_per_deg": float(slope),
                "lift_curve_intercept": float(intercept),
                "lift_curve_r_squared": r_squared,
                "design_cl": float(design["cl"]),
                "maximum_abs_cm": max(abs(float(row["cm"])) for row in rows),
                "maximum_yplus": max(float(row["yplus_max"]) for row in rows),
                "maximum_cl_tail_std": max(float(row["cl_tail_std"]) for row in rows),
                "lift_constraint_pass": float(lift_pass),
                "moment_constraint_pass": float(moment_pass),
                "balanced_candidate": float(lift_pass and moment_pass),
            }
        )
    return summaries


def envelope_metrics(summary: list[dict[str, float | str]]) -> dict[str, float]:
    """Aggregate quality and constraint-count metrics."""
    return {
        "airfoil_count": float(len(summary)),
        "balanced_candidate_count": sum(float(row["balanced_candidate"]) for row in summary),
        "minimum_lift_curve_r_squared": min(float(row["lift_curve_r_squared"]) for row in summary),
        "maximum_yplus": max(float(row["maximum_yplus"]) for row in summary),
        "maximum_cl_tail_std": max(float(row["maximum_cl_tail_std"]) for row in summary),
    }


def plot_operating_envelope(
    csv_path: str | Path,
    summary: list[dict[str, float | str]],
    destination: str | Path,
) -> Path:
    """Plot lift curves, moments, and the stated constraint decision map."""
    rows = _read_rows(csv_path)
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4), constrained_layout=True)
    colors = plt.get_cmap("tab10")
    airfoils = sorted({row["airfoil"] for row in rows})
    for index, airfoil in enumerate(airfoils):
        subset = sorted(
            (row for row in rows if row["airfoil"] == airfoil),
            key=lambda row: float(row["angle_deg"]),
        )
        alpha = [float(row["angle_deg"]) for row in subset]
        color = colors(index)
        axes[0].plot(alpha, [float(row["cl"]) for row in subset], "o-", label=airfoil, color=color)
        axes[1].plot(alpha, [float(row["cm"]) for row in subset], "o-", label=airfoil, color=color)
    axes[0].set(xlabel="Angle of attack (deg)", ylabel="$C_L$", title="Lift envelope")
    axes[1].set(xlabel="Angle of attack (deg)", ylabel="OpenFOAM $C_m$", title="Moment envelope")
    axes[0].legend(fontsize=8)
    for index, row in enumerate(summary):
        passed = bool(row["balanced_candidate"])
        axes[2].scatter(
            float(row["maximum_abs_cm"]),
            float(row["design_cl"]),
            s=95,
            marker="*" if passed else "o",
            color=colors(index),
            label=str(row["airfoil"]),
        )
    axes[2].axhline(0.55, color="0.35", linestyle="--", linewidth=1)
    axes[2].axvline(0.06, color="0.35", linestyle="--", linewidth=1)
    axes[2].set(
        xlabel="Maximum $|C_m|$ over envelope",
        ylabel="$C_L$ at 4 deg",
        title="Explicit design constraints",
    )
    axes[2].legend(fontsize=8)
    for axis in axes:
        axis.grid(alpha=0.25)
    fig.suptitle("NACA operating envelope at Re = 1 million; star passes both constraints")
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path
