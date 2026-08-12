import math

import pytest

from airfoil_cfd.config import CaseConfig
from airfoil_cfd.openfoam import set_patch_type, template_values


def test_freestream_vector_and_reference_area() -> None:
    values = template_values(CaseConfig(angle_deg=4.0))
    numbers = [float(value) for value in values["U_VECTOR"].strip("()").split()]
    assert numbers[0] == pytest.approx(30 * math.cos(math.radians(4)))
    assert numbers[1] == pytest.approx(30 * math.sin(math.radians(4)))
    assert values["AREA"] == "0.1"


def test_quarter_chord_reference_scales_with_chord() -> None:
    values = template_values(CaseConfig(chord=0.601))
    assert values["QUARTER_CHORD"] == "0.15025"


def test_set_patch_type(tmp_path) -> None:
    boundary = tmp_path / "boundary"
    boundary.write_text(
        "frontAndBack\n{\n    type patch;\n    physicalType patch;\n    nFaces 10;\n}\n",
        encoding="utf-8",
    )
    set_patch_type(boundary, "frontAndBack", "empty")
    text = boundary.read_text(encoding="utf-8")
    assert "type empty;" in text
    assert "physicalType empty;" in text
