from dataclasses import asdict

from airfoil_cfd.config import load_config
from airfoil_cfd.drag_sensitivity import variants


def test_sensitivity_holds_physics_and_unrelated_mesh_settings_fixed():
    base = load_config("configs/cp_validation.yaml")
    expected = {
        "baseline": set(), "trailing_edge": {"trailing_edge_size"},
        "wake": {"wake_size"}, "wall_spacing": {"first_layer_height"},
        "farfield": {"farfield_upstream", "farfield_downstream", "farfield_height"},
    }
    for name, config in variants(base).items():
        original, varied = asdict(base), asdict(config)
        first, second = original.pop("mesh"), varied.pop("mesh")
        assert original == varied
        assert {key for key in first if first[key] != second[key]} == expected[name]
        config.validate()
