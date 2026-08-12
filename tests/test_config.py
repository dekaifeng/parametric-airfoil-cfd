from pathlib import Path

import pytest

from airfoil_cfd.config import CaseConfig, MeshConfig, load_config


def test_baseline_config() -> None:
    config = load_config(Path("configs/baseline.yaml"))
    assert config.airfoil == "NACA0012"
    assert config.kinematic_viscosity == pytest.approx(3.0e-5)
    assert config.case_name == "naca0012_ap4_re1e06"


def test_rejects_invalid_angle() -> None:
    with pytest.raises(ValueError):
        CaseConfig(angle_deg=30).validate()


def test_rejects_invalid_boundary_layer() -> None:
    with pytest.raises(ValueError):
        CaseConfig(mesh=MeshConfig(first_layer_height=0.1, layer_thickness=0.01)).validate()


def test_rejects_wake_size_larger_than_far_field() -> None:
    with pytest.raises(ValueError):
        CaseConfig(mesh=MeshConfig(wake_size=1.0, far_size=0.8)).validate()
