from pathlib import Path

import pytest

from airfoil_cfd.config import CaseConfig, load_config


def test_baseline_config() -> None:
    config = load_config(Path("configs/baseline.yaml"))
    assert config.airfoil == "NACA0012"
    assert config.kinematic_viscosity == pytest.approx(3.0e-5)
    assert config.case_name == "naca0012_ap4_re1e06"


def test_rejects_invalid_angle() -> None:
    with pytest.raises(ValueError):
        CaseConfig(angle_deg=30).validate()
