"""Repeatable angle sweeps and mesh-sensitivity studies."""

from __future__ import annotations

import csv
import re
from dataclasses import replace
from pathlib import Path

import yaml

from airfoil_cfd.config import CaseConfig, load_config
from airfoil_cfd.openfoam import run_case
from airfoil_cfd.postprocess import averaged_tail, find_coefficient_file, parse_force_coefficients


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
    return {
        "case": config.case_name,
        "airfoil": config.airfoil,
        "angle_deg": config.angle_deg,
        "reynolds": config.reynolds,
        "cells": parse_cell_count(case_dir / "log.checkMesh"),
        "cm": coefficients.cm,
        "cd": coefficients.cd,
        "cl": coefficients.cl,
    }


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
        case_dir = root / "cases" / "mesh_study" / level
        run_case(config, root, case_dir)
        row = collect_case(config, case_dir)
        row = {"level": level, **row, "near_size": mesh.near_size, "far_size": mesh.far_size}
        rows.append(row)
    return write_rows(rows, root / "results" / "mesh_study.csv")
