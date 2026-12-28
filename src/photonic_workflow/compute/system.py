"""Dimensioned service ceilings and event-observed service levels."""

import itertools
import math
from typing import Annotated

import numpy as np
from pydantic import Field

from .common import Count, Inputs, Nonnegative, Positive, unique


class Resource(Inputs):
    name: str
    bytes_per_batch: Annotated[int, Field(ge=0)]
    bytes_per_user: Annotated[int, Field(ge=0)]
    sustained_gb_s: Positive

    def time_ms(self, batch):
        return (self.bytes_per_batch + batch * self.bytes_per_user) / (self.sustained_gb_s * 1e6)


class Budget(Inputs):
    ready: Count
    sites: Count
    independent_outputs: Count
    wavelengths: Count
    wavelengths_per_dot: Count
    terms_per_dot: Count
    frames_per_group: Count
    symbols_per_frame: Count
    baud_gbd: Positive
    required_real_macs_per_user: Count
    optical_real_macs_per_user: Count
    electronic_macs_per_user: Annotated[int, Field(ge=0)]
    electronic_tmac_s: Positive
    conversions_per_group: Count
    converters: Count
    sustained_gs_s_each: Positive
    control_cycles_per_group: Count
    sustained_control_mhz: Positive
    resources: list[Resource] = Field(min_length=1)
    # Measured or mapped group count including partial occupancy and padding.
    mapped_groups: Count | None = None
    serialized_ms: Nonnegative = 0.0

    def run(self):
        unique([r.name for r in self.resources])
        if self.wavelengths % self.wavelengths_per_dot:
            raise ValueError("Partition wavelengths into complete disjoint groups")
        if self.required_real_macs_per_user > self.optical_real_macs_per_user + self.electronic_macs_per_user:
            raise ValueError("Mapped work must cover required real MACs")
        groups = self.wavelengths // self.wavelengths_per_dot
        macs = self.sites * self.independent_outputs * groups * self.terms_per_dot
        work = self.ready * self.optical_real_macs_per_user
        minimum_groups = (work + macs - 1) // macs
        issued = self.mapped_groups if self.mapped_groups is not None else minimum_groups
        if issued < minimum_groups:
            raise ValueError("Mapped groups cannot accommodate the work")
        optical_ns = self.frames_per_group * self.symbols_per_frame / self.baud_gbd
        limits = {
            "optical": issued * optical_ns / 1e6,
            "converters": issued * self.conversions_per_group / (self.converters * self.sustained_gs_s_each * 1e6),
            "control": issued * self.control_cycles_per_group / (self.sustained_control_mhz * 1e3),
            "electronic": self.ready * self.electronic_macs_per_user / (self.electronic_tmac_s * 1e9),
        }
        limits.update({"link/" + r.name: r.time_ms(self.ready) for r in self.resources})
        critical = max(limits.values())
        floor = critical + self.serialized_ms
        return dict(
            scope="perfect overlap lower bound, no queueing or dependency simulation",
            array_peak_tops=2 * macs / (optical_ns * 1e3),
            macs_per_group=macs,
            independent_wavelength_groups=groups,
            minimum_groups=minimum_groups,
            issued_groups=issued,
            occupancy=work / (issued * macs),
            resource_ms=limits,
            limiting_resources=[k for k, v in limits.items() if math.isclose(v, critical)],
            batch_floor_ms=floor,
            positions_per_s_ceiling=1000 * self.ready / floor,
            useful_tops_ceiling=2 * self.ready * self.required_real_macs_per_user / (1e9 * floor),
        )


class Request(Inputs):
    name: str
    arrival_ms: Nonnegative
    token_times_ms: list[Nonnegative]
    completed: bool
    valid: bool


def percentiles(values):
    if not values:
        return None
    return dict(
        zip(("p50", "p95", "p99"), np.percentile(values, [50, 95, 99], method="inverted_cdf").tolist(), strict=False)
    )


class Service(Inputs):
    window_ms: Positive
    energy_j: Nonnegative
    ttft_limit_ms: Positive
    tpot_limit_ms: Positive
    max_gap_ms: Positive | None = None
    requests: list[Request] = Field(min_length=1)

    def run(self):
        unique([r.name for r in self.requests])
        first, between, per_request = [], [], []
        accepted = tokens = 0
        for r in self.requests:
            times = r.token_times_ms
            if r.arrival_ms > self.window_ms or (
                times
                and (
                    times[0] < r.arrival_ms
                    or times[-1] > self.window_ms
                    or any(x > y for x, y in itertools.pairwise(times))
                )
            ):
                raise ValueError("All arrivals and ordered emissions must be inside the window")
            if not times:
                continue
            ttft = times[0] - r.arrival_ms
            first.append(ttft)
            gaps = [y - x for x, y in itertools.pairwise(times)]
            between.extend(gaps)
            if gaps:
                per_request.append(sum(gaps) / len(gaps))
            if (
                r.valid
                and r.completed
                and ttft <= self.ttft_limit_ms
                and (
                    not gaps
                    or (
                        per_request[-1] <= self.tpot_limit_ms
                        and (self.max_gap_ms is None or max(gaps) <= self.max_gap_ms)
                    )
                )
            ):
                accepted += 1
                tokens += len(times)
        return dict(
            scope="observed emissions; all offered requests remain in success denominator",
            requests=len(self.requests),
            admitted=accepted,
            success=accepted / len(self.requests),
            first_count=len(first),
            multi_token_count=len(per_request),
            gap_count=len(between),
            ttft_ms=percentiles(first),
            tpot_ms=percentiles(per_request),
            gap_ms=percentiles(between),
            good_requests_s=1000 * accepted / self.window_ms,
            good_tokens_s=1000 * tokens / self.window_ms,
            joules_per_good_token=self.energy_j / tokens if tokens else None,
        )
