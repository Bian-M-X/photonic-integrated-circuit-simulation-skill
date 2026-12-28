"""Pilot-only calibration with explicit held-out streams and an affine intercept."""

import numpy as np
from pydantic import Field

from .common import Fraction, Inputs, matrix, unique


class Sweep(Inputs):
    name: str
    targets: list[list[float]]
    readings: list[list[float]]


class Calibration(Inputs):
    fit: Sweep
    check: list[Sweep] = Field(min_length=1)
    rcond: Fraction = 1e-10

    def run(self):
        unique([s.name for s in [self.fit, *self.check]])
        x = matrix(self.fit.targets, "targets")
        y = matrix(self.fit.readings, "readings")
        if x.shape[0] != y.shape[0]:
            raise ValueError("One target required for each reading")
        design = np.column_stack([x, np.ones(len(x))])
        fit, _, rank, _ = np.linalg.lstsq(design, y, rcond=self.rcond)
        if rank != design.shape[1]:
            raise ValueError("Insufficient independent pilots for gain and offset")
        response, offset = fit[:-1].T, fit[-1]
        s = np.linalg.svd(response, compute_uv=False)
        if int((s > self.rcond * s[0]).sum()) != x.shape[1]:
            raise ValueError("Response cannot separate all requested products")
        decoder = np.linalg.pinv(response, rcond=self.rcond)
        audit = []
        for sweep in self.check:
            targets = matrix(sweep.targets, "check targets")
            readings = matrix(sweep.readings, "check readings")
            if targets.shape != (len(readings), x.shape[1]) or readings.shape[1] != y.shape[1]:
                raise ValueError("Held-out samples must preserve channel dimensions")
            err = (readings - offset) @ decoder.T - targets
            power = float(np.sum(targets**2))
            audit.append(
                dict(
                    name=sweep.name,
                    relative_rms=float(np.linalg.norm(err) / np.sqrt(power)) if power else None,
                    peak_abs=float(np.max(np.abs(err))),
                    channel_rms=np.sqrt(np.mean(err**2, axis=0)).tolist(),
                )
            )
        return dict(
            scope="frozen affine decoder; check pilot and test IDs for disjointness upstream",
            response=response.tolist(),
            offset=offset.tolist(),
            condition=float(s[0] / s[-1]),
            decoder=decoder.tolist(),
            checks=audit,
        )


class Demodulation(Inputs):
    # Measured counts = integrated charge in electron units; all frames form one observation.
    mean_electrons: list[list[float]]
    masks: list[list[float]]
    read_noise_var: list[float]
    joint_extra_cov: list[list[float]] | None = None

    def run(self):
        counts = matrix(self.mean_electrons, "mean_electrons")
        masks = matrix(self.masks, "masks")
        n = counts.size
        if np.any(counts < 0) or masks.shape[1] != n:
            raise ValueError("Supply nonnegative counts and a column per frame and detector")
        extra = np.asarray(self.read_noise_var)
        if extra.shape != (counts.shape[1],) or np.any(extra < 0):
            raise ValueError("Supply nonnegative read variance per detector")
        cov = np.diag(counts.ravel() + np.tile(extra, counts.shape[0]))
        if self.joint_extra_cov is not None:
            joint = matrix(self.joint_extra_cov, "joint_extra_cov")
            if joint.shape != (n, n):
                raise ValueError("Joint covariance must cover all raw samples")
            tol = 1e-11 * np.max(np.abs(joint))
            if np.max(np.abs(joint - joint.T)) > tol or np.linalg.eigvalsh(joint).min() < -tol:
                raise ValueError("Invalid joint covariance")
            cov += joint
        return dict(
            scope="independent shot and read noise plus optional joint additive covariance",
            samples=n,
            mean=(masks @ counts.ravel()).tolist(),
            covariance=(masks @ cov @ masks.T).tolist(),
        )
