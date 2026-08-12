from pathlib import Path

from airfoil_cfd.config import CaseConfig, MeshConfig
from airfoil_cfd.mesh import write_gmsh_geo


def test_wake_refinement_fields_are_parameterized(tmp_path: Path) -> None:
    config = CaseConfig(mesh=MeshConfig(wake_refinement=True))
    text = write_gmsh_geo(config, tmp_path / "mesh.geo").read_text(encoding="utf-8")
    assert "Field[4] = Box;" in text
    assert "Field[5] = Box;" in text
    assert "Field[6].FieldsList = {2, 4, 5};" in text


def test_closed_trailing_edge_boundary_layer_uses_fan(tmp_path: Path) -> None:
    config = CaseConfig(mesh=MeshConfig(boundary_layer=True))
    text = write_gmsh_geo(config, tmp_path / "mesh.geo").read_text(encoding="utf-8")
    assert "Field[3].FanPointsList = {1};" in text
    assert "Field[3].FanPointsSizesList = {7};" in text
