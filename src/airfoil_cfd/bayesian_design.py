"""Kulfan CST airfoil parameterization and physics-informed Bayesian optimization."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from numpy.typing import NDArray
from scipy.stats import norm
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
from sklearn.preprocessing import StandardScaler

from airfoil_cfd.geometry import naca4_coordinates

matplotlib.use("Agg")


@dataclass(frozen=True)
class CSTProfile:
    """Kulfan CST representation of an airfoil surface pair."""

    weights_upper: tuple[float, ...]
    weights_lower: tuple[float, ...]
    te_thickness: float = 0.0
    max_fit_error: float = 0.0
    rmse_fit_error: float = 0.0


@dataclass(frozen=True)
class DesignCandidate:
    """Ranked CST design candidate proposed by constrained Expected Improvement."""

    rank: int
    angle_deg: float
    max_camber: float
    max_thickness: float
    predicted_ld: float
    ld_std: float
    predicted_cm: float
    expected_improvement: float
    weights_upper: tuple[float, ...]
    weights_lower: tuple[float, ...]


def _bernstein_basis(x: NDArray[np.float64], order: int) -> NDArray[np.float64]:
    x_clipped = np.clip(np.asarray(x, dtype=float), 0.0, 1.0)
    basis = np.empty((x_clipped.size, order + 1), dtype=float)
    for idx in range(order + 1):
        basis[:, idx] = (
            math.comb(order, idx) * (x_clipped**idx) * ((1.0 - x_clipped) ** (order - idx))
        )
    return basis


def cst_surface(
    x: NDArray[np.float64],
    weights: Sequence[float],
    *,
    n1: float = 0.5,
    n2: float = 1.0,
    te_offset: float = 0.0,
) -> NDArray[np.float64]:
    """Evaluate a single CST surface y(x) = C(x) * S(x) + x * te_offset."""
    x_clipped = np.clip(np.asarray(x, dtype=float), 0.0, 1.0)
    w = np.asarray(weights, dtype=float)
    class_fn = (x_clipped**n1) * ((1.0 - x_clipped) ** n2)
    shape_fn = _bernstein_basis(x_clipped, len(w) - 1) @ w
    return class_fn * shape_fn + x_clipped * te_offset


def cst_airfoil_coordinates(
    weights_upper: Sequence[float],
    weights_lower: Sequence[float],
    n_points: int = 161,
    *,
    n1: float = 0.5,
    n2: float = 1.0,
    te_thickness: float = 0.0,
) -> NDArray[np.float64]:
    """Return a closed clockwise CST airfoil loop starting and ending at the trailing edge."""
    if n_points < 41 or n_points % 2 == 0:
        raise ValueError("n_points must be an odd integer >= 41")
    half = (n_points + 1) // 2
    beta = np.linspace(0.0, np.pi, half)
    x = 0.5 * (1.0 - np.cos(beta))
    yu = cst_surface(x, weights_upper, n1=n1, n2=n2, te_offset=0.5 * te_thickness)
    yl = cst_surface(x, weights_lower, n1=n1, n2=n2, te_offset=-0.5 * te_thickness)
    upper_te_to_le = np.column_stack((x[::-1], yu[::-1]))
    lower_le_to_te = np.column_stack((x[1:], yl[1:]))
    return np.vstack((upper_te_to_le, lower_le_to_te))


def fit_cst_to_naca4(name: str, order: int = 5, n_points: int = 241) -> CSTProfile:
    """Fit Kulfan CST Bernstein weights to a closed-TE NACA four-digit airfoil."""
    points = naca4_coordinates(name, n_points=n_points, closed_trailing_edge=True)
    half = (len(points) + 1) // 2
    upper = points[:half][::-1]
    lower = points[half - 1 :]

    def _fit_side(xy: NDArray[np.float64]) -> tuple[NDArray[np.float64], float, float]:
        x, y = xy[:, 0], xy[:, 1]
        mask = (x > 1.0e-6) & (x < 1.0 - 1.0e-6)
        xm, ym = x[mask], y[mask]
        design = ((xm**0.5) * (1.0 - xm))[:, None] * _bernstein_basis(xm, order)
        weights, *_ = np.linalg.lstsq(design, ym, rcond=None)
        residual = cst_surface(xm, weights) - ym
        return weights, float(np.max(np.abs(residual))), float(np.sqrt(np.mean(residual**2)))

    wu, err_u, rmse_u = _fit_side(upper)
    wl, err_l, rmse_l = _fit_side(lower)
    return CSTProfile(
        weights_upper=tuple(float(v) for v in wu),
        weights_lower=tuple(float(v) for v in wl),
        te_thickness=0.0,
        max_fit_error=max(err_u, err_l),
        rmse_fit_error=max(rmse_u, rmse_l),
    )


def max_thickness(
    weights_upper: Sequence[float],
    weights_lower: Sequence[float],
    n_samples: int = 501,
) -> float:
    """Return maximum thickness-to-chord ratio t/c of a CST airfoil."""
    x = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, n_samples)))
    return float(np.max(cst_surface(x, weights_upper) - cst_surface(x, weights_lower)))


def max_camber(
    weights_upper: Sequence[float],
    weights_lower: Sequence[float],
    n_samples: int = 501,
) -> float:
    """Return maximum camber-to-chord ratio m/c of a CST airfoil."""
    x = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, n_samples)))
    camber_line = 0.5 * (cst_surface(x, weights_upper) + cst_surface(x, weights_lower))
    return float(np.max(camber_line))


def cst_thin_airfoil_cl(
    weights_upper: Sequence[float],
    weights_lower: Sequence[float],
    angle_deg: float,
    samples: int = 1025,
) -> float:
    """Compute attached-flow thin-airfoil lift coefficient via Glauert Fourier integration."""
    theta = np.linspace(0.0, np.pi, samples)
    x = 0.5 * (1.0 - np.cos(theta))
    yc = 0.5 * (cst_surface(x, weights_upper) + cst_surface(x, weights_lower))
    dyc_dtheta = np.gradient(yc, theta)
    dx_dtheta = 0.5 * np.sin(theta)
    slope = np.zeros_like(theta)
    interior = (theta > 1.0e-6) & (theta < np.pi - 1.0e-6)
    slope[interior] = dyc_dtheta[interior] / dx_dtheta[interior]
    slope[0], slope[-1] = slope[1], slope[-2]

    dtheta = np.diff(theta)

    def _trapz(values: NDArray[np.float64]) -> float:
        return float(np.sum(0.5 * (values[:-1] + values[1:]) * dtheta))

    a0 = math.radians(angle_deg) - _trapz(slope) / math.pi
    a1 = 2.0 * _trapz(slope * np.cos(theta)) / math.pi
    return 2.0 * math.pi * (a0 + 0.5 * a1)


def aerodynamic_ld_prior(
    weights_upper: Sequence[float],
    weights_lower: Sequence[float],
    angle_deg: float,
    reynolds: float = 1.0e6,
) -> float:
    """Zero-leakage aerodynamic L/D prior from thin-airfoil lift and Hoerner form drag."""
    t_ratio = max_thickness(weights_upper, weights_lower)
    cl_est = 0.90 * cst_thin_airfoil_cl(weights_upper, weights_lower, angle_deg)
    cf = 0.455 / (math.log10(reynolds) ** 2.58)
    form_factor = 1.0 + 2.0 * t_ratio + 60.0 * (t_ratio**4)
    cd_est = 2.0 * cf * form_factor + 0.012 * (cl_est**2)
    return cl_est / cd_est


def _build_gp(n_features: int, random_state: int = 42) -> GaussianProcessRegressor:
    kernel = ConstantKernel(1.0, (1.0e-3, 1.0e3)) * Matern(
        length_scale=np.ones(n_features, dtype=float),
        length_scale_bounds=(1.0e-2, 1.0e3),
        nu=2.5,
    ) + WhiteKernel(noise_level=1.0e-2, noise_level_bounds=(1.0e-10, 1.0e1))
    return GaussianProcessRegressor(
        kernel=kernel,
        normalize_y=True,
        n_restarts_optimizer=5,
        random_state=random_state,
    )


class PhysicsInformedGPSurrogate:
    """Matern-5/2 GP surrogate trained on OpenFOAM operating-envelope CFD data."""

    def __init__(self, csv_path: str | Path, cst_order: int = 5) -> None:
        self.csv_path = Path(csv_path)
        self.cst_order = cst_order
        with self.csv_path.open(encoding="utf-8") as stream:
            self.rows = list(csv.DictReader(stream))
        if not self.rows:
            raise ValueError(f"No CFD rows found in {self.csv_path}")

        self.cst_profiles: dict[str, CSTProfile] = {
            row["airfoil"]: fit_cst_to_naca4(row["airfoil"], order=cst_order) for row in self.rows
        }
        features, ld_vals, cm_vals, prior_vals = [], [], [], []
        for row in self.rows:
            profile = self.cst_profiles[row["airfoil"]]
            alpha = float(row["angle_deg"])
            reynolds = float(row["reynolds"])
            c_max = max_camber(profile.weights_upper, profile.weights_lower)
            features.append([c_max, alpha])
            ld_vals.append(float(row["cl"]) / float(row["cd"]))
            cm_vals.append(float(row["cm"]))
            prior_vals.append(
                aerodynamic_ld_prior(profile.weights_upper, profile.weights_lower, alpha, reynolds)
            )

        self.x_train = np.asarray(features, dtype=float)
        self.y_ld = np.asarray(ld_vals, dtype=float)
        self.y_cm = np.asarray(cm_vals, dtype=float)
        self.prior_ld = np.asarray(prior_vals, dtype=float)
        self.reynolds = float(self.rows[0]["reynolds"])

        self.scaler = StandardScaler().fit(self.x_train)
        x_scaled = self.scaler.transform(self.x_train)
        self.gp_ld = _build_gp(self.x_train.shape[1]).fit(x_scaled, self.y_ld - self.prior_ld)
        self.gp_cm = _build_gp(self.x_train.shape[1]).fit(x_scaled, self.y_cm)

    def predict(
        self,
        weights_upper: Sequence[float],
        weights_lower: Sequence[float],
        angle_deg: float,
    ) -> tuple[float, float, float]:
        """Predict (L/D mean, L/D std, Cm mean) for an arbitrary CST airfoil."""
        c_max = max_camber(weights_upper, weights_lower)
        x_query = self.scaler.transform(np.array([[c_max, angle_deg]], dtype=float))
        residual_mean, ld_std = self.gp_ld.predict(x_query, return_std=True)
        cm_mean = self.gp_cm.predict(x_query)
        prior = aerodynamic_ld_prior(weights_upper, weights_lower, angle_deg, self.reynolds)
        return float(residual_mean[0] + prior), float(ld_std[0]), float(cm_mean[0])

    def leave_one_out_cv(self, *, use_prior: bool = True) -> dict[str, float]:
        """Evaluate leave-one-out cross-validation RMSE, MAE, R^2, and 95% CI coverage."""
        n_samples = len(self.y_ld)
        preds = np.empty(n_samples, dtype=float)
        stds = np.empty(n_samples, dtype=float)
        for idx in range(n_samples):
            mask = np.arange(n_samples) != idx
            scaler = StandardScaler().fit(self.x_train[mask])
            y_target = (
                self.y_ld[mask] - self.prior_ld[mask] if use_prior else self.y_ld[mask]
            )
            gp = _build_gp(self.x_train.shape[1]).fit(scaler.transform(self.x_train[mask]), y_target)
            mu, sd = gp.predict(scaler.transform(self.x_train[idx : idx + 1]), return_std=True)
            preds[idx] = mu[0] + self.prior_ld[idx] if use_prior else mu[0]
            stds[idx] = sd[0]

        errors = preds - self.y_ld
        rmse = float(np.sqrt(np.mean(errors**2)))
        mae = float(np.mean(np.abs(errors)))
        ss_tot = float(np.sum((self.y_ld - np.mean(self.y_ld)) ** 2))
        r_squared = 1.0 - float(np.sum(errors**2)) / ss_tot
        coverage_95 = float(np.mean(np.abs(errors) <= 1.96 * stds))
        return {
            "loocv_rmse": rmse,
            "loocv_mae": mae,
            "loocv_r_squared": r_squared,
            "loocv_ci95_coverage": coverage_95,
            "mean_pred_std": float(np.mean(stds)),
        }


def expected_improvement(
    mu: NDArray[np.float64],
    sigma: NDArray[np.float64],
    best_observed: float,
    xi: float = 0.01,
) -> NDArray[np.float64]:
    """Compute Gaussian Expected Improvement acquisition values."""
    improvement = mu - best_observed - xi
    z = np.divide(improvement, sigma, out=np.zeros_like(improvement), where=sigma > 1.0e-12)
    return np.where(
        sigma > 1.0e-12,
        improvement * norm.cdf(z) + sigma * norm.pdf(z),
        0.0,
    )


def _cst_basis_modes(
    surrogate: PhysicsInformedGPSurrogate,
) -> tuple[NDArray[np.float64], NDArray[np.float64], float]:
    """Extract symmetric thickness mode and unit-camber CST mode from training fits."""
    base = surrogate.cst_profiles["NACA0012"]
    cambered = surrogate.cst_profiles["NACA4412"]
    wu0 = np.asarray(base.weights_upper, dtype=float)
    wl0 = np.asarray(base.weights_lower, dtype=float)
    wu4 = np.asarray(cambered.weights_upper, dtype=float)
    wl4 = np.asarray(cambered.weights_lower, dtype=float)
    w_thick_base = 0.5 * (wu0 - wl0)
    t_base = max_thickness(wu0, wl0)
    c_ref = max_camber(wu4, wl4)
    w_camber_unit = 0.5 * (wu4 + wl4) / c_ref
    return w_thick_base, w_camber_unit, t_base


def propose_cst_candidates(
    surrogate: PhysicsInformedGPSurrogate,
    *,
    angle_deg: float = 4.0,
    camber_bounds: tuple[float, float] = (0.005, 0.035),
    thickness_bounds: tuple[float, float] = (0.10, 0.14),
    target_thickness: float = 0.12,
    max_abs_cm: float = 0.06,
    n_grid: int = 121,
    top_k: int = 5,
) -> tuple[list[DesignCandidate], dict[str, NDArray[np.float64]]]:
    """Run constrained Expected Improvement optimization over CST airfoils."""
    if not (thickness_bounds[0] <= target_thickness <= thickness_bounds[1]):
        raise ValueError("target_thickness must lie within thickness_bounds")

    w_thick_base, w_camber_unit, t_base = _cst_basis_modes(surrogate)
    w_thick = w_thick_base * (target_thickness / t_base)

    feasible_obs = [
        surrogate.y_ld[idx]
        for idx in range(len(surrogate.y_ld))
        if abs(surrogate.x_train[idx, 1] - angle_deg) < 1.0e-6
        and abs(surrogate.y_cm[idx]) <= max_abs_cm
    ]
    best_observed = max(feasible_obs) if feasible_obs else float(np.max(surrogate.y_ld))

    camber_grid = np.linspace(0.0, 0.04, n_grid)
    mu_ld = np.empty(n_grid, dtype=float)
    sd_ld = np.empty(n_grid, dtype=float)
    mu_cm = np.empty(n_grid, dtype=float)
    t_vals = np.empty(n_grid, dtype=float)
    c_vals = np.empty(n_grid, dtype=float)
    weights_list: list[tuple[tuple[float, ...], tuple[float, ...]]] = []

    for idx, c_target in enumerate(camber_grid):
        wu = tuple(float(v) for v in (w_thick + c_target * w_camber_unit))
        wl = tuple(float(v) for v in (-w_thick + c_target * w_camber_unit))
        weights_list.append((wu, wl))
        t_vals[idx] = max_thickness(wu, wl)
        c_vals[idx] = max_camber(wu, wl)
        mu_ld[idx], sd_ld[idx], mu_cm[idx] = surrogate.predict(wu, wl, angle_deg)

    ei_raw = expected_improvement(mu_ld, sd_ld, best_observed)
    feasible_mask = (
        (c_vals >= camber_bounds[0])
        & (c_vals <= camber_bounds[1])
        & (t_vals >= thickness_bounds[0])
        & (t_vals <= thickness_bounds[1])
        & (np.abs(mu_cm) <= max_abs_cm)
    )
    ei_feasible = np.where(feasible_mask, ei_raw, 0.0)

    feasible_indices = np.flatnonzero(feasible_mask)
    if feasible_indices.size == 0:
        raise RuntimeError("No feasible CST candidates satisfy the specified bounds.")

    ranked = feasible_indices[np.argsort(ei_feasible[feasible_indices])[::-1]]
    selected: list[int] = []
    min_camber_spacing = 0.0015
    for idx in ranked:
        if all(abs(c_vals[idx] - c_vals[prev]) >= min_camber_spacing for prev in selected):
            selected.append(int(idx))
        if len(selected) >= top_k:
            break

    candidates = [
        DesignCandidate(
            rank=rank,
            angle_deg=angle_deg,
            max_camber=float(c_vals[idx]),
            max_thickness=float(t_vals[idx]),
            predicted_ld=float(mu_ld[idx]),
            ld_std=float(sd_ld[idx]),
            predicted_cm=float(mu_cm[idx]),
            expected_improvement=float(ei_feasible[idx]),
            weights_upper=weights_list[idx][0],
            weights_lower=weights_list[idx][1],
        )
        for rank, idx in enumerate(selected, start=1)
    ]
    curve = {
        "camber": c_vals,
        "mu_ld": mu_ld,
        "sd_ld": sd_ld,
        "mu_cm": mu_cm,
        "ei_feasible": ei_feasible,
        "feasible_mask": feasible_mask,
        "best_observed": np.array([best_observed], dtype=float),
    }
    return candidates, curve


def plot_cst_bayesian_design(
    surrogate: PhysicsInformedGPSurrogate,
    best_candidate: DesignCandidate,
    curve: dict[str, NDArray[np.float64]],
    loocv_metrics: dict[str, float],
    destination: str | Path,
) -> Path:
    """Save a 2-panel figure comparing CST geometries and GP + EI optimization."""
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.8), constrained_layout=True)

    # Left panel: CST vs NACA baseline geometry overlay + best EI-proposed CST airfoil
    ax_geo = axes[0]
    naca0012 = naca4_coordinates("NACA0012", 241, closed_trailing_edge=True)
    naca2412 = naca4_coordinates("NACA2412", 241, closed_trailing_edge=True)
    cst2412_prof = surrogate.cst_profiles["NACA2412"]
    cst2412 = cst_airfoil_coordinates(cst2412_prof.weights_upper, cst2412_prof.weights_lower, 241)
    cst_best = cst_airfoil_coordinates(
        best_candidate.weights_upper, best_candidate.weights_lower, 241
    )

    ax_geo.plot(
        naca0012[:, 0], naca0012[:, 1], color="0.55", linewidth=1.3, linestyle=":", label="NACA0012"
    )
    ax_geo.plot(
        naca2412[:, 0],
        naca2412[:, 1],
        color="#1f77b4",
        linewidth=2.0,
        label="NACA2412 (baseline)",
    )
    ax_geo.plot(
        cst2412[:, 0],
        cst2412[:, 1],
        color="#ff7f0e",
        linewidth=1.5,
        linestyle="--",
        label=f"CST fit (max err {cst2412_prof.max_fit_error:.4f}c)",
    )
    ax_geo.plot(
        cst_best[:, 0],
        cst_best[:, 1],
        color="#2ca02c",
        linewidth=2.2,
        label=(
            f"EI-proposed CST ({best_candidate.max_camber * 100:.2f}% camber, "
            f"{best_candidate.max_thickness * 100:.1f}% t/c)"
        ),
    )
    ax_geo.set_aspect("equal", adjustable="datalim")
    ax_geo.set(
        xlim=(-0.03, 1.03),
        xlabel="Chordwise coordinate $x/c$",
        ylabel="Normal coordinate $y/c$",
        title="CST parameterization and EI-proposed profile",
    )
    ax_geo.legend(fontsize=8.5, loc="upper right", framealpha=0.92)
    ax_geo.grid(alpha=0.25)

    # Right panel: GP L/D response surface + 95% CI + CFD points + EI curve
    ax_gp = axes[1]
    camber_pct = curve["camber"] * 100.0
    mu_ld = curve["mu_ld"]
    sd_ld = curve["sd_ld"]
    feasible = curve["feasible_mask"].astype(bool)

    infeasible_camber = camber_pct[~feasible]
    if infeasible_camber.size > 0:
        high_infeas = infeasible_camber[infeasible_camber > 2.0]
        if high_infeas.size > 0:
            ax_gp.axvspan(
                float(high_infeas.min()),
                float(camber_pct.max()),
                color="#d62728",
                alpha=0.08,
                label=r"Infeasible ($|C_m| > 0.06$)",
            )

    ax_gp.fill_between(
        camber_pct,
        mu_ld - 1.96 * sd_ld,
        mu_ld + 1.96 * sd_ld,
        color="#1f77b4",
        alpha=0.20,
        label="GP 95% confidence band",
    )
    ax_gp.plot(camber_pct, mu_ld, color="#1f77b4", linewidth=2.0, label="GP posterior mean $L/D$")

    mask_4 = np.abs(surrogate.x_train[:, 1] - best_candidate.angle_deg) < 1.0e-6
    ax_gp.scatter(
        surrogate.x_train[mask_4, 0] * 100.0,
        surrogate.y_ld[mask_4],
        color="#111111",
        s=52,
        zorder=5,
        label="OpenFOAM RANS points",
    )
    ax_gp.scatter(
        [best_candidate.max_camber * 100.0],
        [best_candidate.predicted_ld],
        color="#2ca02c",
        marker="*",
        s=155,
        zorder=6,
        label="EI optimum (feasible)",
    )

    ax_ei = ax_gp.twinx()
    ax_ei.plot(
        camber_pct,
        curve["ei_feasible"],
        color="#d62728",
        linewidth=1.6,
        linestyle="--",
        label="Constrained EI",
    )
    ax_ei.set_ylabel("Expected Improvement (EI)", color="#d62728")
    ax_ei.tick_params(axis="y", colors="#d62728")
    ax_ei.set_ylim(0.0, max(float(np.max(curve["ei_feasible"])) * 1.25, 0.2))

    ax_gp.set(
        xlim=(0.0, 4.1),
        xlabel="Maximum camber (% chord)",
        ylabel="Lift-to-drag ratio $L/D$",
        title=f"Physics-informed GP surrogate at $\\alpha = {best_candidate.angle_deg:g}^\\circ$, Re = $10^6$",
    )
    ax_gp.grid(alpha=0.25)

    handles_l, labels_l = ax_gp.get_legend_handles_labels()
    handles_r, labels_r = ax_ei.get_legend_handles_labels()
    ax_gp.legend(
        handles_l + handles_r,
        labels_l + labels_r,
        fontsize=8.0,
        loc="lower right",
        framealpha=0.92,
    )
    ax_gp.text(
        0.03,
        0.96,
        (
            f"LOOCV $R^2$ = {loocv_metrics['loocv_r_squared']:.4f}\n"
            f"LOOCV RMSE = {loocv_metrics['loocv_rmse']:.2f}\n"
            f"95% CI cov = {loocv_metrics['loocv_ci95_coverage'] * 100:.0f}%"
        ),
        transform=ax_gp.transAxes,
        fontsize=8.5,
        va="top",
        bbox={"boxstyle": "round,pad=0.35", "facecolor": "white", "alpha": 0.88, "edgecolor": "0.8"},
    )

    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def run_bayesian_design(
    project_root: str | Path,
    *,
    angle_deg: float = 4.0,
    max_abs_cm: float = 0.06,
) -> dict[str, object]:
    """Train the GP surrogate on OpenFOAM results, validate LOOCV, and export artifacts."""
    root = Path(project_root).resolve()
    envelope_csv = root / "results" / "operating_envelope.csv"
    surrogate = PhysicsInformedGPSurrogate(envelope_csv)

    loocv_physics = surrogate.leave_one_out_cv(use_prior=True)
    loocv_blackbox = surrogate.leave_one_out_cv(use_prior=False)
    candidates, curve = propose_cst_candidates(
        surrogate,
        angle_deg=angle_deg,
        max_abs_cm=max_abs_cm,
    )

    figure_path = plot_cst_bayesian_design(
        surrogate,
        candidates[0],
        curve,
        loocv_physics,
        root / "results" / "figures" / "cst_bayesian_design.png",
    )

    candidates_csv = root / "results" / "cst_bayesian_candidates.csv"
    with candidates_csv.open("w", encoding="utf-8", newline="") as stream:
        fieldnames = [
            "rank",
            "angle_deg",
            "max_camber_percent",
            "max_thickness_percent",
            "predicted_ld",
            "ld_std",
            "predicted_cm",
            "expected_improvement",
        ]
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        for item in candidates:
            writer.writerow(
                {
                    "rank": item.rank,
                    "angle_deg": item.angle_deg,
                    "max_camber_percent": round(item.max_camber * 100.0, 4),
                    "max_thickness_percent": round(item.max_thickness * 100.0, 4),
                    "predicted_ld": round(item.predicted_ld, 4),
                    "ld_std": round(item.ld_std, 4),
                    "predicted_cm": round(item.predicted_cm, 5),
                    "expected_improvement": round(item.expected_improvement, 4),
                }
            )

    summary = {
        "dataset": envelope_csv.relative_to(root).as_posix(),
        "training_points": len(surrogate.rows),
        "design_angle_deg": angle_deg,
        "max_abs_cm_constraint": max_abs_cm,
        "cst_fits": {
            name: {
                "max_fit_error": round(profile.max_fit_error, 6),
                "rmse_fit_error": round(profile.rmse_fit_error, 6),
            }
            for name, profile in sorted(surrogate.cst_profiles.items())
        },
        "loocv_physics_informed_gp": loocv_physics,
        "loocv_blackbox_gp": loocv_blackbox,
        "best_feasible_observed_ld": float(curve["best_observed"][0]),
        "top_candidates": [asdict(item) for item in candidates],
        "figure": figure_path.relative_to(root).as_posix(),
        "candidates_csv": candidates_csv.relative_to(root).as_posix(),
    }
    summary_json = root / "results" / "cst_bayesian_design.json"
    summary_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="CST parameterization and physics-informed GP Bayesian airfoil optimization"
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    parser.add_argument("--angle-deg", type=float, default=4.0)
    parser.add_argument("--max-abs-cm", type=float, default=0.06)
    args = parser.parse_args()
    summary = run_bayesian_design(
        args.project_root,
        angle_deg=args.angle_deg,
        max_abs_cm=args.max_abs_cm,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
