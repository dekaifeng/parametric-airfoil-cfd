"""Command-line interface."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from airfoil_cfd.analysis import mesh_verification, polar_verification, write_metrics
from airfoil_cfd.config import load_config
from airfoil_cfd.experiments import run_angle_sweep, run_mesh_study
from airfoil_cfd.openfoam import prepare_case, run_case
from airfoil_cfd.plots import plot_geometry, plot_mesh, plot_mesh_study, plot_polar
from airfoil_cfd.postprocess import averaged_tail, find_coefficient_file, parse_force_coefficients


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Parametric airfoil CFD workflow")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "run"):
        command = subparsers.add_parser(name)
        command.add_argument("--config", required=True, type=Path)
        command.add_argument("--case-dir", type=Path)
    post = subparsers.add_parser("postprocess")
    post.add_argument("case_dir", type=Path)
    sweep = subparsers.add_parser("sweep")
    sweep.add_argument("--config", required=True, type=Path)
    mesh_study = subparsers.add_parser("mesh-study")
    mesh_study.add_argument("--config", required=True, type=Path)
    subparsers.add_parser("figures")
    mesh_figure = subparsers.add_parser("mesh-figure")
    mesh_figure.add_argument("mesh", type=Path)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    root = _project_root()
    if args.command == "sweep":
        csv_path = run_angle_sweep(args.config, root)
        write_metrics(polar_verification(csv_path), root / "results" / "polar_verification.csv")
        print(plot_polar(csv_path, root / "results" / "figures" / "polar.png"))
        return
    if args.command == "mesh-study":
        csv_path = run_mesh_study(args.config, root)
        write_metrics(mesh_verification(csv_path), root / "results" / "mesh_verification.csv")
        print(plot_mesh_study(csv_path, root / "results" / "figures" / "mesh_study.png"))
        return
    if args.command == "figures":
        print(plot_geometry(root / "results" / "figures" / "naca_geometry.png"))
        return
    if args.command == "mesh-figure":
        print(plot_mesh(args.mesh, root / "results" / "figures" / "baseline_mesh.png"))
        return
    if args.command in {"prepare", "run"}:
        config = load_config(args.config)
        case_dir = args.case_dir or root / "cases" / config.case_name
        if args.command == "prepare":
            prepare_case(config, root, case_dir)
            print(case_dir)
            return
        run_case(config, root, case_dir)
    else:
        case_dir = args.case_dir

    result = averaged_tail(parse_force_coefficients(find_coefficient_file(case_dir)))
    print(json.dumps(result.__dict__, indent=2))


if __name__ == "__main__":
    main()
