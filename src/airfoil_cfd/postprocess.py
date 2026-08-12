"""OpenFOAM force-coefficient parsing."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ForceCoefficients:
    iteration: float
    cm: float
    cd: float
    cl: float


@dataclass(frozen=True)
class YPlusSummary:
    minimum: float
    maximum: float
    average: float


@dataclass(frozen=True)
class ForceComponents:
    iteration: float
    pressure: tuple[float, float, float]
    viscous: tuple[float, float, float]


def parse_yplus_log(path: str | Path) -> YPlusSummary:
    """Return the final airfoil y+ summary written by OpenFOAM."""
    pattern = re.compile(
        r"patch\s+airfoil\s+y\+\s*:\s*min\s*=\s*([+\-\d.eE]+),\s*"
        r"max\s*=\s*([+\-\d.eE]+),\s*average\s*=\s*([+\-\d.eE]+)"
    )
    matches = pattern.findall(Path(path).read_text(encoding="utf-8"))
    if not matches:
        raise ValueError(f"airfoil y+ summary not found in {path}")
    minimum, maximum, average = (float(value) for value in matches[-1])
    return YPlusSummary(minimum, maximum, average)


def parse_force_components(path: str | Path) -> list[ForceComponents]:
    """Parse pressure and viscous force vectors from OpenFOAM forces.dat."""
    vector_pattern = re.compile(
        r"\(\s*([+\-\d.eE]+)\s+([+\-\d.eE]+)\s+([+\-\d.eE]+)\s*\)"
    )
    records: list[ForceComponents] = []
    for raw_line in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        vectors = vector_pattern.findall(line)
        if len(vectors) < 2:
            continue
        pressure = tuple(float(value) for value in vectors[0])
        viscous = tuple(float(value) for value in vectors[1])
        records.append(
            ForceComponents(
                iteration=float(line.split(maxsplit=1)[0]),
                pressure=pressure,
                viscous=viscous,
            )
        )
    if not records:
        raise ValueError(f"no force components found in {path}")
    return records


def find_force_file(case_dir: str | Path) -> Path:
    candidates = sorted(Path(case_dir).glob("postProcessing/forceComponents/**/forces.dat"))
    if not candidates:
        raise FileNotFoundError("OpenFOAM pressure/viscous force output was not generated")
    return candidates[-1]


def averaged_force_tail(
    records: list[ForceComponents], fraction: float = 0.1
) -> ForceComponents:
    if not 0 < fraction <= 1:
        raise ValueError("fraction must be in (0, 1]")
    count = max(1, round(len(records) * fraction))
    tail = records[-count:]
    pressure = tuple(sum(row.pressure[index] for row in tail) / count for index in range(3))
    viscous = tuple(sum(row.viscous[index] for row in tail) / count for index in range(3))
    return ForceComponents(tail[-1].iteration, pressure, viscous)


def parse_force_coefficients(path: str | Path) -> list[ForceCoefficients]:
    """Parse OpenFOAM coefficient.dat while ignoring comment headers."""
    records: list[ForceCoefficients] = []
    for raw_line in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        values = [float(value) for value in line.split()]
        if len(values) < 4:
            continue
        records.append(ForceCoefficients(values[0], values[1], values[2], values[3]))
    if not records:
        raise ValueError(f"no force coefficients found in {path}")
    return records


def find_coefficient_file(case_dir: str | Path) -> Path:
    root = Path(case_dir)
    candidates = sorted(root.glob("postProcessing/**/forceCoeffs.dat"))
    candidates.extend(sorted(root.glob("postProcessing/**/coefficient.dat")))
    if not candidates:
        raise FileNotFoundError("OpenFOAM force-coefficient output was not generated")
    return candidates[-1]


def averaged_tail(records: list[ForceCoefficients], fraction: float = 0.1) -> ForceCoefficients:
    """Average the final fraction of a steady run to reduce iteration noise."""
    if not 0 < fraction <= 1:
        raise ValueError("fraction must be in (0, 1]")
    count = max(1, round(len(records) * fraction))
    tail = records[-count:]
    return ForceCoefficients(
        iteration=tail[-1].iteration,
        cm=sum(row.cm for row in tail) / count,
        cd=sum(row.cd for row in tail) / count,
        cl=sum(row.cl for row in tail) / count,
    )
