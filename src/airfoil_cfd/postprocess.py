"""OpenFOAM force-coefficient parsing."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ForceCoefficients:
    iteration: float
    cm: float
    cd: float
    cl: float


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
