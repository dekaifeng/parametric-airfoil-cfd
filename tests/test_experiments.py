from pathlib import Path

from airfoil_cfd.experiments import parse_cell_count


def test_parse_cell_count(tmp_path: Path) -> None:
    log = tmp_path / "log.checkMesh"
    log.write_text("Mesh stats\n    cells:          4270\n", encoding="utf-8")
    assert parse_cell_count(log) == 4270
