"""Command-line interface."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from airfoil_cfd.analysis import (
    gci_metrics,
    mesh_verification,
    polar_verification,
    validation_metrics,
    write_metrics,
)
from airfoil_cfd.config import load_config
from airfoil_cfd.design_study import (
    collect_design_study,
    design_metrics,
    plot_design_study,
    run_design_study,
)
from airfoil_cfd.experiments import (
    build_drag_comparison,
    collect_case,
    run_angle_sweep,
    run_mesh_study,
    run_validation_study,
    write_rows,
)
from airfoil_cfd.flow_visualization import animate_particle_advection, plot_flow_fields
from airfoil_cfd.openfoam import mesh_case, prepare_case, run_case, run_command
from airfoil_cfd.operating_envelope import (
    collect_operating_envelope,
    envelope_metrics,
    envelope_summary,
    plot_operating_envelope,
    run_operating_envelope,
)
from airfoil_cfd.plots import (
    plot_drag_decomposition,
    plot_geometry,
    plot_mesh,
    plot_mesh_study,
    plot_polar,
    plot_validation,
)
from airfoil_cfd.postprocess import averaged_tail, find_coefficient_file, parse_force_coefficients
from airfoil_cfd.surface_validation import (
    cp_error_metrics,
    extract_surface_cp,
    plot_cp_comparison,
    read_tmr_cp,
    write_surface_rows,
)


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Parametric airfoil CFD workflow")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "mesh", "run"):
        command = subparsers.add_parser(name)
        command.add_argument("--config", required=True, type=Path)
        command.add_argument("--case-dir", type=Path)
    post = subparsers.add_parser("postprocess")
    post.add_argument("case_dir", type=Path)
    case_report = subparsers.add_parser("case-report")
    case_report.add_argument("--config", required=True, type=Path)
    case_report.add_argument("--case-dir", required=True, type=Path)
    case_report.add_argument("--output", required=True, type=Path)
    visualize = subparsers.add_parser("visualize")
    visualize.add_argument("--config", required=True, type=Path)
    visualize.add_argument("--case-dir", required=True, type=Path)
    drag_report = subparsers.add_parser("drag-report")
    drag_report.add_argument("--finite", required=True, type=Path)
    drag_report.add_argument("--closed", required=True, type=Path)
    drag_report.add_argument("--reference", required=True, type=Path)
    surface_cp = subparsers.add_parser("surface-cp")
    surface_cp.add_argument("--config", required=True, type=Path)
    surface_cp.add_argument("--case-dir", required=True, type=Path)
    surface_cp.add_argument("--fun3d", required=True, type=Path)
    surface_cp.add_argument("--cfl3d", required=True, type=Path)
    gci = subparsers.add_parser("gci-report")
    gci.add_argument("--csv", required=True, type=Path)
    design = subparsers.add_parser("design-study")
    design.add_argument("--config", required=True, type=Path)
    design_report = subparsers.add_parser("design-report")
    design_report.add_argument("--config", required=True, type=Path)
    envelope = subparsers.add_parser("operating-envelope")
    envelope.add_argument("--config", required=True, type=Path)
    envelope_report = subparsers.add_parser("envelope-report")
    envelope_report.add_argument("--config", required=True, type=Path)
    sweep = subparsers.add_parser("sweep")
    sweep.add_argument("--config", required=True, type=Path)
    mesh_study = subparsers.add_parser("mesh-study")
    mesh_study.add_argument("--config", required=True, type=Path)
    mesh_report = subparsers.add_parser("mesh-report")
    mesh_report.add_argument("--csv", required=True, type=Path)
    validation = subparsers.add_parser("validate")
    validation.add_argument("--config", required=True, type=Path)
    validation_report = subparsers.add_parser("validation-report")
    validation_report.add_argument(
        "--csv", type=Path, default=Path("results/validation_ladson.csv")
    )
    subparsers.add_parser("figures")
    mesh_figure = subparsers.add_parser("mesh-figure")
    mesh_figure.add_argument("mesh", type=Path)
    mesh_figure.add_argument("--output", type=Path)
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
        stem = csv_path.stem
        metrics_name = "mesh_verification.csv" if stem == "mesh_study" else f"{stem}_metrics.csv"
        figure_name = "mesh_study.png" if stem == "mesh_study" else f"{stem}.png"
        write_metrics(mesh_verification(csv_path), root / "results" / metrics_name)
        print(plot_mesh_study(csv_path, root / "results" / "figures" / figure_name))
        return
    if args.command == "mesh-report":
        csv_path = args.csv if args.csv.is_absolute() else root / args.csv
        stem = csv_path.stem
        metrics_path = write_metrics(
            mesh_verification(csv_path), root / "results" / f"{stem}_metrics.csv"
        )
        figure_path = plot_mesh_study(
            csv_path, root / "results" / "figures" / f"{stem}.png"
        )
        print(metrics_path)
        print(figure_path)
        return
    if args.command == "validate":
        csv_path = run_validation_study(args.config, root)
        write_metrics(validation_metrics(csv_path), root / "results" / "validation_metrics.csv")
        print(plot_validation(csv_path, root / "results" / "figures" / "validation_ladson.png"))
        return
    if args.command == "validation-report":
        csv_path = args.csv if args.csv.is_absolute() else root / args.csv
        metrics_path = write_metrics(
            validation_metrics(csv_path), root / "results" / "validation_metrics.csv"
        )
        print(metrics_path)
        print(plot_validation(csv_path, root / "results" / "figures" / "validation_ladson.png"))
        return
    if args.command == "case-report":
        config = load_config(args.config)
        output = args.output if args.output.is_absolute() else root / args.output
        case_dir = args.case_dir if args.case_dir.is_absolute() else root / args.case_dir
        print(write_rows([collect_case(config, case_dir)], output))
        return
    if args.command == "visualize":
        config = load_config(args.config)
        case_dir = args.case_dir if args.case_dir.is_absolute() else root / args.case_dir
        run_command(["foamToVTK", "-latestTime", "-ascii"], case_dir, "log.foamToVTK")
        vtk_files = sorted((case_dir / "VTK").glob("*.vtk"))
        if not vtk_files:
            raise FileNotFoundError("foamToVTK did not generate an internal-field VTK file")
        figures = root / "results" / "figures"
        print(plot_flow_fields(vtk_files[-1], config, figures / "flow_fields.png"))
        print(
            animate_particle_advection(
                vtk_files[-1], config, figures / "steady_flow_particles.gif"
            )
        )
        return
    if args.command == "drag-report":
        def resolve(path: Path) -> Path:
            return path if path.is_absolute() else root / path

        csv_path = build_drag_comparison(
            resolve(args.finite),
            resolve(args.closed),
            resolve(args.reference),
            root / "results" / "drag_decomposition.csv",
        )
        print(plot_drag_decomposition(csv_path, root / "results" / "figures" / "drag_decomposition.png"))
        return
    if args.command == "surface-cp":
        config = load_config(args.config)
        case_dir = args.case_dir if args.case_dir.is_absolute() else root / args.case_dir
        run_command(["foamToVTK", "-latestTime", "-ascii"], case_dir, "log.foamToVTK.cp")
        patch_files = sorted((case_dir / "VTK" / "airfoil").glob("airfoil_*.vtk"))
        if not patch_files:
            raise FileNotFoundError("foamToVTK did not generate an airfoil patch VTK file")
        computed = extract_surface_cp(patch_files[-1], config)
        fun3d_path = args.fun3d if args.fun3d.is_absolute() else root / args.fun3d
        cfl3d_path = args.cfl3d if args.cfl3d.is_absolute() else root / args.cfl3d
        fun3d, cfl3d = read_tmr_cp(fun3d_path), read_tmr_cp(cfl3d_path)
        write_surface_rows(computed, root / "results" / "surface_cp.csv")
        write_metrics(cp_error_metrics(computed, fun3d), root / "results" / "surface_cp_metrics.csv")
        print(
            plot_cp_comparison(
                computed, fun3d, cfl3d, root / "results" / "figures" / "surface_cp.png"
            )
        )
        return
    if args.command == "gci-report":
        csv_path = args.csv if args.csv.is_absolute() else root / args.csv
        print(write_metrics(gci_metrics(csv_path), root / "results" / "gci_metrics.csv"))
        return
    if args.command in {"design-study", "design-report"}:
        runner = run_design_study if args.command == "design-study" else collect_design_study
        screening_path, cfd_path = runner(args.config, root)
        write_metrics(design_metrics(cfd_path), root / "results" / "design_metrics.csv")
        print(
            plot_design_study(
                screening_path,
                cfd_path,
                root / "results" / "figures" / "design_study.png",
            )
        )
        return
    if args.command in {"operating-envelope", "envelope-report"}:
        config_path = args.config if args.config.is_absolute() else root / args.config
        runner = (
            run_operating_envelope
            if args.command == "operating-envelope"
            else collect_operating_envelope
        )
        csv_path = runner(config_path, root)
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        summary = envelope_summary(
            csv_path,
            design_angle_deg=float(raw.get("reuse_design_angle_deg", 4.0)),
            minimum_design_cl=float(raw.get("minimum_design_cl", 0.55)),
            maximum_abs_cm=float(raw.get("maximum_abs_cm", 0.06)),
        )
        write_rows(summary, root / "results" / "operating_envelope_summary.csv")
        write_metrics(
            envelope_metrics(summary), root / "results" / "operating_envelope_metrics.csv"
        )
        print(
            plot_operating_envelope(
                csv_path,
                summary,
                root / "results" / "figures" / "operating_envelope.png",
            )
        )
        return
    if args.command == "figures":
        print(plot_geometry(root / "results" / "figures" / "naca_geometry.png"))
        return
    if args.command == "mesh-figure":
        output = args.output or root / "results" / "figures" / "baseline_mesh.png"
        output = output if output.is_absolute() else root / output
        print(plot_mesh(args.mesh, output))
        return
    if args.command in {"prepare", "mesh", "run"}:
        config = load_config(args.config)
        case_dir = args.case_dir or root / "cases" / config.case_name
        if args.command == "prepare":
            prepare_case(config, root, case_dir)
            print(case_dir)
            return
        if args.command == "mesh":
            print(mesh_case(config, root, case_dir))
            return
        run_case(config, root, case_dir)
    else:
        case_dir = args.case_dir

    result = averaged_tail(parse_force_coefficients(find_coefficient_file(case_dir)))
    print(json.dumps(result.__dict__, indent=2))


if __name__ == "__main__":
    main()
