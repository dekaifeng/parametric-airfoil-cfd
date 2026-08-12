"""OpenFOAM case preparation and execution."""

from __future__ import annotations

import math
import re
import shutil
import subprocess
from pathlib import Path

from airfoil_cfd.config import CaseConfig
from airfoil_cfd.mesh import write_gmsh_geo


def template_values(config: CaseConfig) -> dict[str, str]:
    angle = math.radians(config.angle_deg)
    drag = (math.cos(angle), math.sin(angle), 0.0)
    lift = (-math.sin(angle), math.cos(angle), 0.0)
    velocity = (config.speed * drag[0], config.speed * drag[1], 0.0)
    return {
        "U_VECTOR": "(" + " ".join(f"{value:.12g}" for value in velocity) + ")",
        "DRAG_DIR": "(" + " ".join(f"{value:.12g}" for value in drag) + ")",
        "LIFT_DIR": "(" + " ".join(f"{value:.12g}" for value in lift) + ")",
        "SPEED": f"{config.speed:.12g}",
        "DENSITY": f"{config.density:.12g}",
        "NU": f"{config.kinematic_viscosity:.12g}",
        "NU_TILDA": f"{3 * config.kinematic_viscosity:.12g}",
        "CHORD": f"{config.chord:.12g}",
        "QUARTER_CHORD": f"{0.25 * config.chord:.12g}",
        "AREA": f"{config.chord * config.span:.12g}",
        "MAX_ITERATIONS": str(config.solver.max_iterations),
        "WRITE_INTERVAL": str(config.solver.write_interval),
        "RESIDUAL_TOLERANCE": f"{config.solver.residual_tolerance:.12g}",
        "NUT_WALL_FUNCTION": config.solver.nut_wall_function,
    }


def _render_templates(source: Path, destination: Path, values: dict[str, str]) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination)
    for path in destination.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for key, value in values.items():
            text = text.replace("{{" + key + "}}", value)
        path.write_text(text, encoding="utf-8")


def prepare_case(config: CaseConfig, project_root: str | Path, case_dir: str | Path) -> Path:
    """Render templates and write the parameterized Gmsh model."""
    root = Path(project_root).resolve()
    destination = Path(case_dir).resolve()
    _render_templates(root / "templates" / "openfoam", destination, template_values(config))
    write_gmsh_geo(config, destination / "mesh" / "airfoil.geo")
    return destination


def run_command(command: list[str], cwd: Path, log_name: str) -> None:
    """Run one checked command while preserving a readable log."""
    log_path = cwd / log_name
    with log_path.open("w", encoding="utf-8") as log:
        result = subprocess.run(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, check=False)
    if result.returncode:
        raise RuntimeError(f"{' '.join(command)} failed; see {log_path}")


def set_patch_type(boundary_path: str | Path, patch_name: str, patch_type: str) -> None:
    """Set the OpenFOAM geometric type of a Gmsh physical surface."""
    path = Path(boundary_path)
    text = path.read_text(encoding="utf-8")
    pattern = rf"((?:^|\n)\s*{re.escape(patch_name)}\s*\n\s*\{{)(.*?)(\n\s*\}})"
    match = re.search(pattern, text, flags=re.DOTALL)
    if match is None:
        raise ValueError(f"patch {patch_name!r} not found in {path}")
    body = re.sub(
        r"(\n\s*type\s+)\w+(;)", rf"\g<1>{patch_type}\g<2>", match.group(2), count=1
    )
    body = re.sub(
        r"(\n\s*physicalType\s+)\w+(;)", rf"\g<1>{patch_type}\g<2>", body, count=1
    )
    updated = text[: match.start()] + match.group(1) + body + match.group(3) + text[match.end() :]
    path.write_text(updated, encoding="utf-8")


def run_case(config: CaseConfig, project_root: str | Path, case_dir: str | Path) -> Path:
    """Generate, validate, and solve one OpenFOAM case."""
    destination = mesh_case(config, project_root, case_dir)
    run_command(["foamRun"], destination, "log.foamRun")
    return destination


def mesh_case(config: CaseConfig, project_root: str | Path, case_dir: str | Path) -> Path:
    """Generate, convert, and validate one OpenFOAM mesh without solving."""
    destination = prepare_case(config, project_root, case_dir)
    run_command(
        ["gmsh", "-3", "-format", "msh2", "-o", "airfoil.msh", "airfoil.geo"],
        destination / "mesh",
        "log.gmsh",
    )
    shutil.copy2(destination / "mesh" / "airfoil.msh", destination / "airfoil.msh")
    run_command(["gmshToFoam", "airfoil.msh"], destination, "log.gmshToFoam")
    boundary = destination / "constant" / "polyMesh" / "boundary"
    set_patch_type(boundary, "frontAndBack", "empty")
    set_patch_type(boundary, "airfoil", "wall")
    run_command(["checkMesh"], destination, "log.checkMesh")
    check_log = (destination / "log.checkMesh").read_text(encoding="utf-8")
    if "Mesh OK." not in check_log:
        raise RuntimeError(f"checkMesh reported quality failures; see {destination / 'log.checkMesh'}")
    run_command(
        ["checkMesh", "-allGeometry", "-allTopology"], destination, "log.checkMesh.extended"
    )
    return destination
