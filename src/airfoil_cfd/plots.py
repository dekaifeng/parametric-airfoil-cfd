"""Publication-style figures for generated study data."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import meshio
import numpy as np
from matplotlib.collections import LineCollection

from airfoil_cfd.geometry import naca4_coordinates

matplotlib.use("Agg")


def _read_csv(path: str | Path) -> list[dict[str, float | str]]:
    with Path(path).open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    strings = {"case", "airfoil", "level", "source"}
    return [
        {
            key: (value if key in strings else float(value) if value else float("nan"))
            for key, value in row.items()
        }
        for row in rows
    ]


def plot_geometry(destination: str | Path) -> Path:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 3.6), constrained_layout=True)
    for name in ("NACA0012", "NACA2412", "NACA4412"):
        points = naca4_coordinates(name, 241)
        ax.plot(points[:, 0], points[:, 1], linewidth=2, label=name)
    ax.set_aspect("equal")
    ax.set_xlabel("x/c")
    ax.set_ylabel("y/c")
    ax.set_title("Analytic NACA four-digit parameterization")
    ax.grid(alpha=0.25)
    ax.legend(ncol=3)
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def plot_mesh(mesh_path: str | Path, destination: str | Path) -> Path:
    """Plot the full domain and an airfoil-region zoom from a Gmsh mesh."""
    mesh = meshio.read(mesh_path)
    triangles = mesh.cells_dict.get("triangle")
    quads = mesh.cells_dict.get("quad")
    if triangles is None and quads is None:
        raise ValueError(f"no surface cells found in {mesh_path}")
    points = mesh.points
    front_triangles = (
        triangles[np.all(np.abs(points[triangles, 2]) < 1.0e-12, axis=1)]
        if triangles is not None
        else np.empty((0, 3), dtype=int)
    )
    front_quads = (
        quads[np.all(np.abs(points[quads, 2]) < 1.0e-12, axis=1)]
        if quads is not None
        else np.empty((0, 4), dtype=int)
    )
    if len(front_triangles) + len(front_quads) == 0:
        raise ValueError("no cells found on the z=0 front surface")
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    for ax in axes:
        if len(front_triangles):
            ax.triplot(
                points[:, 0], points[:, 1], front_triangles, color="#335c81", linewidth=0.18
            )
        if len(front_quads):
            quad_points = points[front_quads, :2]
            edges = quad_points[:, [[0, 1], [1, 2], [2, 3], [3, 0]], :].reshape(-1, 2, 2)
            ax.add_collection(LineCollection(edges, colors="#b24c3e", linewidths=0.22))
        ax.set_aspect("equal")
        ax.set_xlabel("x/c")
        ax.set_ylabel("y/c")
    axes[0].set(xlim=(-10.5, 20.5), ylim=(-10.5, 10.5), title="Computational domain")
    axes[1].set(xlim=(-0.08, 1.12), ylim=(-0.16, 0.16), title="Near-wall boundary layer")
    fig.suptitle("Gmsh mesh - NACA0012")
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def plot_polar(csv_path: str | Path, destination: str | Path) -> Path:
    rows = _read_csv(csv_path)
    alpha = [row["angle_deg"] for row in rows]
    cl = [row["cl"] for row in rows]
    cd = [row["cd"] for row in rows]
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), constrained_layout=True)
    axes[0].plot(alpha, cl, "o-", linewidth=2)
    theory_alpha = np.linspace(min(alpha), min(8.0, max(alpha)), 100)
    axes[0].plot(
        theory_alpha,
        2 * np.pi * np.radians(theory_alpha),
        "--",
        color="0.35",
        label="Thin-airfoil theory",
    )
    axes[0].axhline(0, color="0.5", linewidth=0.8)
    axes[0].set(xlabel="Angle of attack (deg)", ylabel="$C_L$", title="Lift curve")
    axes[0].legend()
    axes[1].plot(cd, cl, "o-", linewidth=2)
    axes[1].set(xlabel="$C_D$", ylabel="$C_L$", title="Drag polar")
    for ax in axes:
        ax.grid(alpha=0.25)
    fig.suptitle("NACA0012 - steady 2D RANS - Re = 1,000,000")
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def plot_mesh_study(csv_path: str | Path, destination: str | Path) -> Path:
    rows = sorted(_read_csv(csv_path), key=lambda row: row["cells"])
    cells = [row["cells"] for row in rows]
    cl = [row["cl"] for row in rows]
    cd = [row["cd"] for row in rows]
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), constrained_layout=True)
    axes[0].plot(cells, cl, "o-", linewidth=2)
    axes[0].set(xlabel="Cell count", ylabel="$C_L$", title="Lift sensitivity")
    axes[1].plot(cells, cd, "o-", linewidth=2)
    axes[1].set(xlabel="Cell count", ylabel="$C_D$", title="Drag sensitivity")
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.ticklabel_format(axis="x", style="sci", scilimits=(0, 0))
    angle = float(rows[0]["angle_deg"])
    reynolds = float(rows[0]["reynolds"])
    fig.suptitle(f"NACA0012 at {angle:g} deg - mesh sensitivity - Re = {reynolds:.3g}")
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def plot_validation(csv_path: str | Path, destination: str | Path) -> Path:
    rows = _read_csv(csv_path)
    alpha = [float(row["angle_deg"]) for row in rows]
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4), constrained_layout=True)
    for ax, coefficient, label in (
        (axes[0], "cl", "$C_L$"),
        (axes[1], "cd", "$C_D$"),
    ):
        ax.plot(alpha, [float(row[coefficient]) for row in rows], "o-", label="OpenFOAM")
        ax.plot(
            alpha,
            [float(row[f"experiment_{coefficient}"]) for row in rows],
            "s--",
            label="Ladson (1988)",
        )
        ax.set(xlabel="Angle of attack (deg)", ylabel=label)
        ax.grid(alpha=0.25)
        ax.legend()
    axes[0].set_title("Lift validation")
    axes[1].set_title("Drag validation")
    fig.suptitle("NACA0012 at Re = 5.95 million and M = 0.15")
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def plot_drag_decomposition(csv_path: str | Path, destination: str | Path) -> Path:
    rows = _read_csv(csv_path)
    labels = [str(row["source"]) for row in rows]
    pressure = np.array([float(row["cd_pressure"]) for row in rows])
    viscous = np.array([float(row["cd_viscous"]) for row in rows])
    lift = np.array([float(row["cl"]) for row in rows])
    x = np.arange(len(rows))
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.1), constrained_layout=True)
    axes[0].bar(x, pressure, label="Pressure drag", color="#4472c4")
    axes[0].bar(x, viscous, bottom=pressure, label="Viscous drag", color="#ed7d31")
    axes[0].axhline(0.01201, color="0.2", linestyle="--", label="Ladson total drag")
    axes[0].set(ylabel="$C_D$", title="Drag decomposition")
    axes[0].legend(fontsize=8)
    axes[1].bar(x, lift, color="#70ad47")
    axes[1].axhline(1.0707, color="0.2", linestyle="--", label="Ladson lift")
    axes[1].set(ylabel="$C_L$", title="Lift comparison")
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.set_xticks(x, labels, rotation=12)
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle("NACA0012 trailing-edge sensitivity and NASA reference")
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path
