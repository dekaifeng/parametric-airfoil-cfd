"""Validated project configuration."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class MeshConfig:
    profile_points: int = 161
    farfield_upstream: float = 10.0
    farfield_downstream: float = 20.0
    farfield_height: float = 10.0
    near_size: float = 0.006
    far_size: float = 0.8
    refine_distance: float = 1.0
    boundary_layer: bool = False
    first_layer_height: float = 2.0e-5
    layer_thickness: float = 0.03
    layer_ratio: float = 1.2
    wake_refinement: bool = False
    trailing_edge_size: float = 7.5e-4
    trailing_edge_length: float = 0.25
    trailing_edge_half_height: float = 0.04
    wake_size: float = 0.006
    wake_length: float = 5.0
    wake_half_height: float = 0.15

    def validate(self) -> None:
        if self.profile_points < 41 or self.profile_points % 2 == 0:
            raise ValueError("profile_points must be an odd integer >= 41")
        positive = (
            self.farfield_upstream,
            self.farfield_downstream,
            self.farfield_height,
            self.near_size,
            self.far_size,
            self.refine_distance,
            self.first_layer_height,
            self.layer_thickness,
            self.layer_ratio,
            self.trailing_edge_size,
            self.trailing_edge_length,
            self.trailing_edge_half_height,
            self.wake_size,
            self.wake_length,
            self.wake_half_height,
        )
        if any(value <= 0 for value in positive):
            raise ValueError("all mesh dimensions must be positive")
        if self.near_size >= self.far_size:
            raise ValueError("near_size must be smaller than far_size")
        if self.first_layer_height >= self.layer_thickness:
            raise ValueError("first_layer_height must be smaller than layer_thickness")
        if self.layer_ratio <= 1:
            raise ValueError("layer_ratio must be greater than one")
        if self.trailing_edge_size >= self.far_size or self.wake_size >= self.far_size:
            raise ValueError("trailing-edge and wake sizes must be smaller than far_size")


@dataclass(frozen=True)
class SolverConfig:
    max_iterations: int = 1200
    write_interval: int = 200
    residual_tolerance: float = 1.0e-6
    nut_wall_function: str = "nutUSpaldingWallFunction"

    def validate(self) -> None:
        if self.max_iterations <= 0 or self.write_interval <= 0:
            raise ValueError("solver iteration counts must be positive")
        if not 0 < self.residual_tolerance < 1:
            raise ValueError("residual_tolerance must be between zero and one")
        supported = {"nutUSpaldingWallFunction", "nutLowReWallFunction"}
        if self.nut_wall_function not in supported:
            raise ValueError(f"nut_wall_function must be one of {sorted(supported)}")


@dataclass(frozen=True)
class CaseConfig:
    airfoil: str = "NACA0012"
    closed_trailing_edge: bool = True
    angle_deg: float = 4.0
    reynolds: float = 1.0e6
    speed: float = 30.0
    chord: float = 1.0
    span: float = 0.1
    density: float = 1.225
    mesh: MeshConfig = field(default_factory=MeshConfig)
    solver: SolverConfig = field(default_factory=SolverConfig)

    @property
    def kinematic_viscosity(self) -> float:
        return self.speed * self.chord / self.reynolds

    @property
    def case_name(self) -> str:
        code = self.airfoil.upper().removeprefix("NACA")
        angle = f"m{abs(self.angle_deg):g}" if self.angle_deg < 0 else f"p{self.angle_deg:g}"
        return f"naca{code}_a{angle}_re{self.reynolds:.0e}".replace("+", "")

    def validate(self) -> None:
        code = self.airfoil.upper().removeprefix("NACA")
        if len(code) != 4 or not code.isdigit():
            raise ValueError("airfoil must be a NACA four-digit designation")
        if not -20 <= self.angle_deg <= 20:
            raise ValueError("angle_deg must be between -20 and 20 degrees")
        if min(self.reynolds, self.speed, self.chord, self.span, self.density) <= 0:
            raise ValueError("physical inputs must be positive")
        self.mesh.validate()
        self.solver.validate()


def load_config(path: str | Path) -> CaseConfig:
    """Load and validate a YAML case configuration."""
    config_path = Path(path)
    with config_path.open(encoding="utf-8") as stream:
        raw: dict[str, Any] = yaml.safe_load(stream) or {}
    config = CaseConfig(
        airfoil=str(raw.get("airfoil", "NACA0012")),
        closed_trailing_edge=bool(raw.get("closed_trailing_edge", True)),
        angle_deg=float(raw.get("angle_deg", 4.0)),
        reynolds=float(raw.get("reynolds", 1.0e6)),
        speed=float(raw.get("speed", 30.0)),
        chord=float(raw.get("chord", 1.0)),
        span=float(raw.get("span", 0.1)),
        density=float(raw.get("density", 1.225)),
        mesh=MeshConfig(**raw.get("mesh", {})),
        solver=SolverConfig(**raw.get("solver", {})),
    )
    config.validate()
    return config
