"""Analytic NACA four-digit profile generation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class NACA4:
    maximum_camber: float
    camber_location: float
    thickness: float


def parse_naca4(name: str) -> NACA4:
    """Parse a NACA four-digit designation into chord fractions."""
    code = name.upper().removeprefix("NACA")
    if len(code) != 4 or not code.isdigit():
        raise ValueError(f"invalid NACA four-digit designation: {name!r}")
    return NACA4(int(code[0]) / 100.0, int(code[1]) / 10.0, int(code[2:]) / 100.0)


def naca4_coordinates(
    name: str, n_points: int = 161, *, closed_trailing_edge: bool = True
) -> NDArray[np.float64]:
    """Return a closed clockwise profile starting and ending at the trailing edge.

    Uses cosine spacing to cluster points near the leading edge. Set
    ``closed_trailing_edge=False`` for the standard finite-thickness NACA
    trailing edge (-0.1015 vs -0.1036 x^4 coefficient).
    """
    if n_points < 41 or n_points % 2 == 0:
        raise ValueError("n_points must be an odd integer >= 41")
    profile = parse_naca4(name)
    half = (n_points + 1) // 2
    beta = np.linspace(0.0, np.pi, half)
    x = 0.5 * (1.0 - np.cos(beta))
    trailing_edge_coefficient = -0.1036 if closed_trailing_edge else -0.1015
    yt = 5.0 * profile.thickness * (
        0.2969 * np.sqrt(x)
        - 0.1260 * x
        - 0.3516 * x**2
        + 0.2843 * x**3
        + trailing_edge_coefficient * x**4
    )

    yc = np.zeros_like(x)
    dyc_dx = np.zeros_like(x)
    m, p = profile.maximum_camber, profile.camber_location
    if m > 0 and p > 0:
        forward = x < p
        yc[forward] = m / p**2 * (2 * p * x[forward] - x[forward] ** 2)
        dyc_dx[forward] = 2 * m / p**2 * (p - x[forward])
        aft = ~forward
        yc[aft] = m / (1 - p) ** 2 * (
            (1 - 2 * p) + 2 * p * x[aft] - x[aft] ** 2
        )
        dyc_dx[aft] = 2 * m / (1 - p) ** 2 * (p - x[aft])

    theta = np.arctan(dyc_dx)
    xu = x - yt * np.sin(theta)
    yu = yc + yt * np.cos(theta)
    xl = x + yt * np.sin(theta)
    yl = yc - yt * np.cos(theta)

    upper_te_to_le = np.column_stack((xu[::-1], yu[::-1]))
    lower_le_to_te = np.column_stack((xl[1:], yl[1:]))
    return np.vstack((upper_te_to_le, lower_le_to_te))


def signed_area(points: NDArray[np.float64]) -> float:
    """Signed polygon area; positive is counter-clockwise."""
    x, y = points[:, 0], points[:, 1]
    return float(0.5 * np.sum(x * np.roll(y, -1) - y * np.roll(x, -1)))
