from pathlib import Path

import numpy as np
import pytest

from airfoil_cfd.bayesian_design import (
    PhysicsInformedGPSurrogate,
    cst_airfoil_coordinates,
    fit_cst_to_naca4,
    max_camber,
    max_thickness,
    propose_cst_candidates,
)
from airfoil_cfd.geometry import signed_area

REPO_ROOT = Path(__file__).resolve().parents[1]
ENVELOPE_CSV = REPO_ROOT / "results" / "operating_envelope.csv"


def test_cst_coordinates_exact_le_te_closure_and_orientation() -> None:
    profile = fit_cst_to_naca4("NACA0012", order=5)
    points = cst_airfoil_coordinates(profile.weights_upper, profile.weights_lower, n_points=161)

    assert points.shape == (161, 2)
    assert np.allclose(points[0], [1.0, 0.0], atol=1.0e-12)
    assert np.allclose(points[-1], [1.0, 0.0], atol=1.0e-12)
    le_index = int(np.argmin(points[:, 0]))
    assert np.allclose(points[le_index], [0.0, 0.0], atol=1.0e-12)
    assert signed_area(points) > 0.0


@pytest.mark.parametrize(
    ("name", "expected_camber", "expected_thickness", "max_err_tol"),
    [
        ("NACA0012", 0.0, 0.12, 5.0e-4),
        ("NACA2412", 0.02, 0.12, 2.5e-3),
    ],
)
def test_fit_cst_to_naca4_accuracy_and_geometry_extraction(
    name: str,
    expected_camber: float,
    expected_thickness: float,
    max_err_tol: float,
) -> None:
    profile = fit_cst_to_naca4(name, order=5)

    assert profile.max_fit_error < max_err_tol
    assert max_thickness(profile.weights_upper, profile.weights_lower) == pytest.approx(
        expected_thickness, abs=1.5e-3
    )
    assert max_camber(profile.weights_upper, profile.weights_lower) == pytest.approx(
        expected_camber, abs=1.5e-3
    )


def test_gp_surrogate_loocv_calibration_and_finite_uncertainty() -> None:
    surrogate = PhysicsInformedGPSurrogate(ENVELOPE_CSV)
    metrics = surrogate.leave_one_out_cv(use_prior=True)

    assert metrics["loocv_r_squared"] > 0.95
    assert metrics["loocv_rmse"] < 1.5
    assert np.isfinite(metrics["mean_pred_std"])
    assert metrics["mean_pred_std"] > 0.0

    profile = surrogate.cst_profiles["NACA2412"]
    ld_mean, ld_std, cm_mean = surrogate.predict(
        profile.weights_upper, profile.weights_lower, angle_deg=4.0
    )
    assert np.isfinite(ld_mean) and ld_mean > 30.0
    assert np.isfinite(ld_std) and ld_std > 0.0
    assert np.isfinite(cm_mean)


def test_constrained_ei_returns_feasible_candidates_within_bounds() -> None:
    surrogate = PhysicsInformedGPSurrogate(ENVELOPE_CSV)
    camber_bounds = (0.005, 0.035)
    thickness_bounds = (0.10, 0.14)
    max_abs_cm = 0.06

    candidates, _ = propose_cst_candidates(
        surrogate,
        angle_deg=4.0,
        camber_bounds=camber_bounds,
        thickness_bounds=thickness_bounds,
        target_thickness=0.12,
        max_abs_cm=max_abs_cm,
        top_k=3,
    )

    assert len(candidates) == 3
    for candidate in candidates:
        assert camber_bounds[0] <= candidate.max_camber <= camber_bounds[1]
        assert thickness_bounds[0] <= candidate.max_thickness <= thickness_bounds[1]
        assert abs(candidate.predicted_cm) <= max_abs_cm
        assert candidate.expected_improvement >= 0.0
        assert candidate.ld_std > 0.0
    assert candidates[0].predicted_ld > 37.5
