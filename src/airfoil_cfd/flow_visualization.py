"""Visualize a converged 2D OpenFOAM field exported by foamToVTK."""

from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import meshio
import numpy as np
from matplotlib import animation

from airfoil_cfd.config import CaseConfig
from airfoil_cfd.geometry import naca4_coordinates

matplotlib.use("Agg")


def front_triangulation(mesh: meshio.Mesh) -> tuple[mtri.Triangulation, np.ndarray]:
    """Extract and triangulate the z-min plane of an extruded OpenFOAM mesh."""
    triangles: list[tuple[int, int, int]] = []
    front_indices: set[int] = set()
    for block in mesh.cells:
        if block.type not in {"hexahedron", "wedge"}:
            continue
        for cell in block.data:
            z = mesh.points[cell, 2]
            face = cell[np.isclose(z, z.min(), atol=1.0e-12)]
            coordinates = mesh.points[face, :2]
            centre = coordinates.mean(axis=0)
            order = np.argsort(
                np.arctan2(coordinates[:, 1] - centre[1], coordinates[:, 0] - centre[0])
            )
            face = face[order]
            if len(face) == 3:
                triangles.append(tuple(int(index) for index in face))
            elif len(face) == 4:
                triangles.extend(
                    [
                        (int(face[0]), int(face[1]), int(face[2])),
                        (int(face[0]), int(face[2]), int(face[3])),
                    ]
                )
            else:
                raise ValueError(f"unexpected front face with {len(face)} vertices")
            front_indices.update(int(index) for index in face)
    if not triangles:
        raise ValueError("no extruded volume cells found in VTK mesh")
    indices = np.array(sorted(front_indices), dtype=int)
    remap = {old: new for new, old in enumerate(indices)}
    remapped = np.array([[remap[index] for index in tri] for tri in triangles], dtype=int)
    points = mesh.points[indices]
    return mtri.Triangulation(points[:, 0], points[:, 1], remapped), indices


def _field_interpolators(vtk_path: str | Path):
    mesh = meshio.read(vtk_path)
    triangulation, indices = front_triangulation(mesh)
    pressure = np.asarray(mesh.point_data["p"])[indices]
    velocity = np.asarray(mesh.point_data["U"])[indices]
    return (
        triangulation,
        mtri.LinearTriInterpolator(triangulation, pressure),
        mtri.LinearTriInterpolator(triangulation, velocity[:, 0]),
        mtri.LinearTriInterpolator(triangulation, velocity[:, 1]),
    )


def _grid_fields(vtk_path: str | Path, config: CaseConfig):
    triangulation, p_interp, ux_interp, uy_interp = _field_interpolators(vtk_path)
    chord = config.chord
    x = np.linspace(-0.3 * chord, 2.0 * chord, 520)
    y = np.linspace(-0.5 * chord, 0.5 * chord, 240)
    xx, yy = np.meshgrid(x, y)
    pressure = p_interp(xx, yy)
    ux = ux_interp(xx, yy)
    uy = uy_interp(xx, yy)
    cp = pressure / (0.5 * config.speed**2)
    speed_ratio = np.ma.sqrt(ux**2 + uy**2) / config.speed
    return triangulation, xx, yy, cp, speed_ratio, ux, uy


def _draw_airfoil(ax, config: CaseConfig) -> None:
    points = naca4_coordinates(
        config.airfoil,
        config.mesh.profile_points,
        closed_trailing_edge=config.closed_trailing_edge,
    )
    ax.fill(points[:, 0], points[:, 1], color="white", edgecolor="black", linewidth=1.0, zorder=5)


def plot_flow_fields(vtk_path: str | Path, config: CaseConfig, destination: str | Path) -> Path:
    """Create pressure-coefficient and velocity/streamline panels."""
    _, xx, yy, cp, speed_ratio, ux, uy = _grid_fields(vtk_path, config)
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 1, figsize=(10, 6.4), constrained_layout=True)
    pressure_levels = np.linspace(-3.0, 1.0, 33)
    speed_levels = np.linspace(0.0, 1.7, 35)
    pressure_plot = axes[0].contourf(
        xx / config.chord,
        yy / config.chord,
        np.ma.clip(cp, pressure_levels[0], pressure_levels[-1]),
        levels=pressure_levels,
        cmap="coolwarm",
        extend="both",
    )
    speed_plot = axes[1].contourf(
        xx / config.chord,
        yy / config.chord,
        np.ma.clip(speed_ratio, speed_levels[0], speed_levels[-1]),
        levels=speed_levels,
        cmap="viridis",
        extend="max",
    )
    axes[1].streamplot(
        xx[0] / config.chord,
        yy[:, 0] / config.chord,
        ux,
        uy,
        color="white",
        density=1.4,
        linewidth=0.45,
        arrowsize=0.55,
    )
    for ax in axes:
        _draw_airfoil(ax, config)
        ax.set(xlim=(-0.25, 1.8), ylim=(-0.42, 0.42), ylabel="y/c", aspect="equal")
    axes[0].set_title("Pressure coefficient, $C_p$")
    axes[1].set(title="Velocity magnitude and streamlines", xlabel="x/c")
    fig.colorbar(pressure_plot, ax=axes[0], label="$C_p$", pad=0.02)
    fig.colorbar(speed_plot, ax=axes[1], label=r"$|U|/U_\infty$", pad=0.02)
    fig.suptitle(
        f"{config.airfoil} - {config.angle_deg:g} deg - Re = {config.reynolds:.3g}"
    )
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def animate_particle_advection(
    vtk_path: str | Path,
    config: CaseConfig,
    destination: str | Path,
    frames: int = 72,
) -> Path:
    """Animate tracers through the converged steady field (not transient CFD)."""
    _, xx, yy, cp, _, _, _ = _grid_fields(vtk_path, config)
    _, _, ux_interp, uy_interp = _field_interpolators(vtk_path)
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 4.1), constrained_layout=True)
    levels = np.linspace(-3.0, 1.0, 33)
    contour = ax.contourf(
        xx / config.chord,
        yy / config.chord,
        np.ma.clip(cp, levels[0], levels[-1]),
        levels=levels,
        cmap="coolwarm",
        alpha=0.78,
        extend="both",
    )
    _draw_airfoil(ax, config)
    ax.set(
        xlim=(-0.25, 1.8),
        ylim=(-0.42, 0.42),
        xlabel="x/c",
        ylabel="y/c",
        aspect="equal",
        title="Particle advection through converged steady RANS field",
    )
    ax.text(
        0.01,
        0.02,
        "Visualization only - not a transient CFD solution",
        transform=ax.transAxes,
        fontsize=8,
        color="white",
        bbox={"facecolor": "black", "alpha": 0.45, "pad": 3},
    )
    fig.colorbar(contour, ax=ax, label="$C_p$", pad=0.02)
    particles = np.empty((0, 2), dtype=float)
    scatter = ax.scatter([], [], s=12, color="#ffe66d", edgecolor="none", zorder=6)
    rng = np.random.default_rng(42)
    dt = 0.018 * config.chord / config.speed

    def update(frame: int):
        nonlocal particles
        if frame % 3 == 0:
            seeds = np.column_stack(
                (
                    np.full(9, -0.22 * config.chord),
                    np.linspace(-0.33, 0.25, 9) * config.chord
                    + rng.normal(0, 0.004 * config.chord, 9),
                )
            )
            particles = np.vstack((particles, seeds))
        if len(particles):
            ux = np.ma.filled(ux_interp(particles[:, 0], particles[:, 1]), np.nan)
            uy = np.ma.filled(uy_interp(particles[:, 0], particles[:, 1]), np.nan)
            particles[:, 0] += ux * dt
            particles[:, 1] += uy * dt
            valid = (
                np.isfinite(particles).all(axis=1)
                & (particles[:, 0] < 1.82 * config.chord)
                & (np.abs(particles[:, 1]) < 0.44 * config.chord)
            )
            particles = particles[valid]
        scatter.set_offsets(particles / config.chord)
        return (scatter,)

    movie = animation.FuncAnimation(fig, update, frames=frames, interval=75, blit=True)
    movie.save(path, writer=animation.PillowWriter(fps=13), dpi=110)
    plt.close(fig)
    return path
