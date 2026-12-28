"""Local port, calibration, process and conditional shot-noise calculations."""

import math

import numpy as np
from pydantic import Field

from .common import Count, Fraction, Inputs, Nonnegative, Positive, matrix, unique


class Corner(Inputs):
    name: str
    response: list[list[float]]
    offset: list[float]


class Receiver(Inputs):
    nominal: Corner
    corners: list[Corner] = Field(default_factory=list)
    projection: list[list[float]]
    raw_covariance: list[list[float]]
    rcond: Fraction = 1e-10

    def run(self):
        """Evaluate in a fixed, dimensionless output basis, before clipping."""
        unique([c.name for c in [self.nominal, *self.corners]])
        p = matrix(self.projection, "projection")
        a = matrix(self.nominal.response, "response")
        c = matrix(self.raw_covariance, "raw_covariance")
        m, n = a.shape
        if p.shape[1] != m or c.shape != (m, m):
            raise ValueError("Inconsistent detector dimensions")
        tol = 1e-11 * float(np.max(np.abs(c)))
        if np.max(np.abs(c - c.T)) > tol or np.linalg.eigvalsh(c).min() < -tol:
            raise ValueError("raw_covariance must be symmetric positive semidefinite")
        diff_cov = p @ c @ p.T
        first = None
        results = []
        for index, corner in enumerate([self.nominal, *self.corners]):
            response = matrix(corner.response, "response")
            if response.shape != a.shape or len(corner.offset) != m:
                raise ValueError("Every corner must preserve detector and output order")
            h = p @ response
            s = np.linalg.svd(h, compute_uv=False)
            rank = int(np.sum(s > self.rcond * s[0]))
            item = dict(
                name=corner.name, rank=rank, required_rank=n, singular_values=s.tolist(), identifiable=rank == n
            )
            if first is not None:
                delta = np.subtract(corner.offset, self.nominal.offset)
                item["held_gain_error_2norm"] = float(np.linalg.norm(first @ h - np.eye(n), 2))
                item["held_offset_error_2norm"] = float(np.linalg.norm(first @ p @ delta))
            if rank == n:
                decoder = np.linalg.pinv(h, rcond=self.rcond)
                if index == 0:
                    first = decoder
                out_cov = decoder @ diff_cov @ decoder.T
                item.update(
                    condition=float(s[0] / s[-1]),
                    refit_decoder=decoder.tolist(),
                    refit_covariance=out_cov.tolist(),
                    refit_noise_rms=np.sqrt(np.maximum(0, np.diag(out_cov))).tolist(),
                )
            results.append(item)
        return dict(
            projected_covariance=diff_cov.tolist(),
            corners=results,
            scope="linearized, unchanged detector covariance, ideal refit at each corner",
        )


class Photons(Inputs):
    signal_sq: Positive
    deterministic_error_sq: Nonnegative
    variance_coefficients: list[Nonnegative] = Field(min_length=1)
    allocation_weights: list[Positive] | None = None
    target_rms: Fraction
    wavelength_nm: Positive
    wall_to_chip: Fraction
    useful_macs: Count

    def run(self):
        """Each independent group contributes V_i / N_i to aggregate SSE."""
        v = np.asarray(self.variance_coefficients)
        margin = self.signal_sq * self.target_rms**2 - self.deterministic_error_sq
        out = dict(
            error_floor=math.sqrt(self.deterministic_error_sq / self.signal_sq),
            residual_budget_sq=margin,
            scope="conditional source only, continuous allocation",
        )
        if self.allocation_weights is not None and len(self.allocation_weights) != v.size:
            raise ValueError("Need one weight per variance coefficient")
        if margin <= 0:
            return {**out, "status": "no_positive_noise_margin"}
        if not np.any(v):
            return {**out, "status": "no_shot_noise_information"}
        factor = 6.62607015e-34 * 299792458 / (self.wavelength_nm * 1e-9)

        def budget(total):
            optical = float(total) * factor * 1e15 / self.useful_macs
            return dict(
                total_photons=float(total), input_fj_per_mac=optical, source_fj_per_mac=optical / self.wall_to_chip
            )

        out["uniform"] = budget(v.size * v.sum() / margin)
        out["oracle_lower_bound"] = budget(np.sqrt(v).sum() ** 2 / margin)
        if self.allocation_weights is not None:
            w = np.asarray(self.allocation_weights)
            out["weighted"] = budget(w.sum() * (v / w).sum() / margin)
        return {**out, "status": "conditional_bound"}


class Phase(Inputs):
    # Each column is a path, all rows are successive commands.
    path_um: list[Nonnegative] = Field(min_length=1)
    beta_rad_per_um: list[Positive]
    loss_db_per_cm: Nonnegative
    static_rad: list[float]
    command_rad: list[list[float]]
    initial_rad: list[float]
    dwell_us: list[Positive]
    tau_us: list[Positive]

    def run(self):
        commands = matrix(self.command_rad, "command_rad")
        steps, channels = commands.shape
        vectors = [self.path_um, self.beta_rad_per_um, self.static_rad, self.initial_rad, self.tau_us]
        if any(len(x) != channels for x in vectors) or len(self.dwell_us) != steps:
            raise ValueError("Need per-path parameters and per-frame dwell times")
        lengths = np.asarray(self.path_um)
        phase0 = lengths * self.beta_rad_per_um + self.static_rad
        field = 10.0 ** (-self.loss_db_per_cm * lengths / 1e4 / 20.0)
        state = np.array(self.initial_rad)
        frames = []
        for target, dwell in zip(commands, self.dwell_us, strict=True):
            state = target + (state - target) * np.exp(-dwell / np.asarray(self.tau_us))
            angle = phase0 + state
            relative = np.angle(np.exp(1j * (angle - angle[0])))
            frames.append(
                dict(
                    state_rad=state.tolist(),
                    relative_rad=relative.tolist(),
                    settling_error_rad=(state - target).tolist(),
                )
            )
        return dict(
            field_transmission=field.tolist(),
            length_span_um=float(np.ptp(lengths)),
            frames=frames,
            scope="endpoint sample, diagonal single-pole model, phase relative to path 0",
        )
