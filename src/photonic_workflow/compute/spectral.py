"""Finite-aperture power on one square-law detector for discrete tones."""

import numpy as np
from pydantic import Field

from .common import Inputs, Nonnegative, Positive


class Aperture(Inputs):
    offsets_ghz: list[float] = Field(min_length=1)
    power_mw: list[Nonnegative]
    phase_rad: list[float]
    starts_ns: list[float] = Field(min_length=1)
    width_ns: Positive
    coherence: list[list[float]] | None = None

    def run(self):
        """Real mutual coherence, fixed phases and envelopes for each rectangular gate."""
        n = len(self.offsets_ghz)
        if len(self.phase_rad) != n or len(self.power_mw) != n:
            raise ValueError("Need one power and phase per tone")
        gamma = np.ones((n, n)) if self.coherence is None else np.asarray(self.coherence)
        if (
            gamma.shape != (n, n)
            or not np.allclose(gamma, gamma.T, atol=1e-12, rtol=0)
            or not np.allclose(np.diag(gamma), 1, atol=1e-12, rtol=0)
            or np.linalg.eigvalsh(gamma).min() < -1e-11
        ):
            raise ValueError("Expected a real positive semidefinite unit-diagonal coherence matrix")
        tones = np.asarray(self.offsets_ghz)
        spacing = tones[:, None] - tones[None, :]
        envelope = gamma * np.sinc(spacing * self.width_ns)
        amplitudes = np.sqrt(self.power_mw)
        fields = amplitudes * np.exp(1j * np.array(self.phase_rad))
        reference = sum(self.power_mw)
        values = []
        for start in self.starts_ns:
            phasor = fields * np.exp(2j * np.pi * tones * (start + self.width_ns / 2))
            values.append(float(np.vdot(phasor, envelope @ phasor).real))
        return dict(
            scope="one detector, constant envelope per gate, no detector transfer or saturation",
            incoherent_sum_mw=reference,
            mean_power_mw=values,
            peak_beat_deviation_mw=max(abs(v - reference) for v in values),
            worst_phase_bound_mw=float(amplitudes @ np.abs(envelope - np.eye(n)) @ amplitudes),
        )
