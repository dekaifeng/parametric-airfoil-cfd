"""Repeatable angle sweeps and mesh-sensitivity studies."""

from __future__ import annotations

import csv
import re
from dataclasses import replace
from pathlib import Path

import yaml

from airfoil_cfd.config import CaseConfig, load_config
from airfoil_cfd.openfoam import run_case
from airfoil_cfd.postprocess import (
    averaged_tail,
    find_coefficient_file,
    parse_force_coefficients,
    parse_yplus_log,
)


def _load_study(path: str | Path) -> tuple[Path, dict]:
    study_path = Path(path).resolve()
    with study_path.open(encoding="utf-8") as stream:
        raw = yaml.safe_load(stream) or {}
    base = (study_path.parent / raw["base"]).resolve()
    return base, raw


def parse_cell_count(check_mesh_log: str | Path) -> int:
    text = Path(check_mesh_log).read_text(encoding="utf-8")
    match = re.search(r"^\s*cells:\s+(\d+)\s*$", text, flags=re.MULTILINE)
    if match is None:
        raise ValueError("cell count not found in checkMesh log")
    return int(match.group(1))


def collect_case(config: CaseConfig, case_dir: Path) -> dict[str, float | int | str]:
    coefficients = averaged_tail(parse_force_coefficients(find_coefficient_file(case_dir)))
    row: dict[str, float | int | str] = {
        "case": config.case_name,
        "airfoil": config.airfoil,
        "angle_deg": config.angle_deg,
        "reynolds": config.reynolds,
        "cells": parse_cell_count(case_dir / "log.checkMesh"),
        "cm": coefficients.cm,
        "cd": coefficients.cd,
        "cl": coefficients.cl,
    }
    yplus_log = case_dir / "log.foamRun"
    if yplus_log.exists():
        yplus = parse_yplus_log(yplus_log)
        row.update(
            yplus_min=yplus.minimum,
            yplus_max=yplus.maximum,
            yplus_average=yplus.average,
        )
    return row


def write_rows(rows: list[dict], destination: str | Path) -> Path:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def run_angle_sweep(study_path: str | Path, project_root: str | Path) -> Path:
    base_path, raw = _load_study(study_path)
    base = load_config(base_path)
    root = Path(project_root).resolve()
    rows = []
    for angle in raw["angles_deg"]:
        config = replace(base, angle_deg=float(angle))
        case_dir = root / "cases" / "angle_sweep" / config.case_name
        run_case(config, root, case_dir)
        rows.append(collect_case(config, case_dir))
    return write_rows(rows, root / "results" / "polar.csv")


def run_mesh_study(study_path: str | Path, project_root: str | Path) -> Path:
    base_path, raw = _load_study(study_path)
    base = load_config(base_path)
    root = Path(project_root).resolve()
    rows = []
    for level, overrides in raw["levels"].items():
        mesh = replace(base.mesh, **overrides)
        mesh.validate()
        config = replace(base, mesh=mesh)
        case_dir = root / "cases" / raw.get("case_group", "mesh_study") / level
        run_case(config, root, case_dir)
        row = collect_case(config, case_dir)
        row = {"level": level, **row, "near_size": mesh.near_size, "far_size": mesh.far_size}
        rows.append(row)
    return write_rows(rows, root / raw.get("output_csv", "results/mesh_study.csv"))


def run_validation_study(study_path: str | Path, project_root: str | Path) -> Path:
    """Run matched CFD cases and join them to digitized experimental rows."""
    base_path, raw = _load_study(study_path)
    base = load_config(base_path)
    root = Path(project_root).resolve()
    reference_path = (Path(study_path).resolve().parent / raw["reference_csv"]).resolve()
    with reference_path.open(encoding="utf-8") as stream:
        reference = {float(row["angle_deg"]): row for row in csv.DictReader(stream)}

    rows = []
    for angle in raw["angles_deg"]:
        angle = float(angle)
        if angle not in reference:
            raise ValueError(f"angle {angle} is missing from {reference_path}")
        config = replace(base, angle_deg=angle)
        case_dir = root / "cases" / raw.get("case_group", "validation") / config.case_name
        run_case(config, root, case_dir)
        measured = reference[angle]
        row = collect_case(config, case_dir)
        row.update(
            experiment_cl=float(measured["cl"]),
            experiment_cd=float(measured["cd"]),
            cl_error=float(row["cl"]) - float(measured["cl"]),
            cd_error=float(row["cd"]) - float(measured["cd"]),
        )
        rows.append(row)
    return write_rows(rows, root / raw.get("output_csv", "results/validation.csv"))
