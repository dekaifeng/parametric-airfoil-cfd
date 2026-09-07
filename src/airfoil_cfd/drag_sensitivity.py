"""Controlled mesh-factor studies; no inferred or fitted drag correction."""

import argparse
import json
import platform
import subprocess
from dataclasses import asdict, replace
from pathlib import Path

import yaml

from airfoil_cfd.config import load_config
from airfoil_cfd.experiments import collect_case, write_rows
from airfoil_cfd.openfoam import run_case


def variants(base):
    """Each variant changes one declared mesh factor from the same baseline."""
    mesh = base.mesh
    return {
        "baseline": base,
        "trailing_edge": replace(base, mesh=replace(mesh, trailing_edge_size=mesh.trailing_edge_size / 2)),
        "wake": replace(base, mesh=replace(mesh, wake_size=mesh.wake_size / 2)),
        "wall_spacing": replace(base, mesh=replace(mesh, first_layer_height=mesh.first_layer_height / 2)),
        "farfield": replace(base, mesh=replace(
            mesh, farfield_upstream=mesh.farfield_upstream * 2,
            farfield_downstream=mesh.farfield_downstream * 2,
            farfield_height=mesh.farfield_height * 2,
        )),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/cp_validation.yaml", type=Path)
    parser.add_argument("--output", default="tmp/drag-sensitivity", type=Path)
    parser.add_argument("--run", action="store_true", help="run all five OpenFOAM cases")
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[2]
    if args.output.exists():
        raise FileExistsError("use a fresh output directory to preserve previous evidence")
    args.output.mkdir(parents=True)
    planned = variants(load_config(args.config))
    manifest = {
        "git_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
        "python": platform.python_version(),
        "status": "planned",
        "comparison_boundary": "same geometry and physics; finite farfield, not NASA point-vortex BC",
        "variants": {name: asdict(config) for name, config in planned.items()},
        "completed": [],
    }
    manifest_path = args.output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    rows = []
    for name, config in planned.items():
        config.validate()
        (args.output / f"{name}.yaml").write_text(yaml.safe_dump(asdict(config)), encoding="utf-8")
        if args.run:
            destination = args.output / "cases" / name
            run_case(config, root, destination)
            rows.append({"variant": name, **collect_case(config, destination)})
            write_rows(rows, args.output / "metrics.csv")
            manifest["completed"].append(name)
            manifest["status"] = "partial" if len(rows) < len(planned) else "completed"
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(manifest_path)


if __name__ == "__main__":
    main()
