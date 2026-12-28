"""Paired evaluation over independent blocks and per-matrix sufficient statistics."""

import math
from typing import Annotated, Literal

import numpy as np
from pydantic import Field

from .common import Count, Inputs, Nonnegative, unique


class Sample(Inputs):
    name: str
    # Same token sequence, scored positions, tokenizer and masking in both arms.
    scored_tokens: Count
    baseline_nll_sum: Nonnegative
    candidate_nll_sum: Nonnegative


class Layer(Inputs):
    name: str
    signal_sq: Nonnegative
    error_sq: Nonnegative


class Quality(Inputs):
    blocks: list[Sample] = Field(min_length=2)
    layers: list[Layer] = Field(min_length=1)
    seed: Annotated[int, Field(ge=0)]
    draws: Annotated[int, Field(ge=100, le=100000)] = 10000

    def run(self):
        unique([b.name for b in self.blocks])
        unique([x.name for x in self.layers])
        data = np.array([(b.scored_tokens, b.baseline_nll_sum, b.candidate_nll_sum) for b in self.blocks], dtype=float)
        total = data.sum(axis=0)
        base, candidate = np.exp(total[1:] / total[0])
        # Resample entire pairs of matched workloads. Avoid a draws x tokens array.
        rng = np.random.default_rng(self.seed)
        deltas = np.empty(self.draws)
        for i in range(self.draws):
            part = data[rng.integers(len(data), size=len(data))].sum(axis=0)
            p, q = np.exp(part[1:] / part[0])
            deltas[i] = q - p
        error = sum(x.error_sq for x in self.layers)
        signal = sum(x.signal_sq for x in self.layers)
        if signal == 0:
            raise ValueError("Total signal energy is zero; use absolute error")
        per = {x.name: math.sqrt(x.error_sq / x.signal_sq) for x in self.layers if x.signal_sq}
        worst = max(per, key=per.get)
        return dict(
            scope="paired block sampling only; actual-input local error and language scores are separate",
            scored_tokens=int(total[0]),
            baseline_ppl=float(base),
            candidate_ppl=float(candidate),
            delta_ppl=float(candidate - base),
            delta_ppl_ci95=np.percentile(deltas, [2.5, 97.5]).tolist(),
            pooled_relative_rms=math.sqrt(error / signal),
            worst_layer=worst,
            worst_relative_rms=per[worst],
            layer_relative_rms=per,
            layer_p95=float(np.percentile(list(per.values()), 95)),
            zero_signal_layers=[x.name for x in self.layers if not x.signal_sq],
        )


class Step(Inputs):
    stream: str
    position: Annotated[int, Field(ge=0)]
    consumed: list[int] = Field(min_length=1)
    context: Count
    selected: int
    forced_next: int | None = None


class Feedback(Inputs):
    mode: Literal["free", "teacher"]
    eos_ids: list[int] = Field(min_length=1)
    steps: list[Step] = Field(min_length=1)

    def run(self):
        states = {}
        for frame in self.steps:
            key = frame.stream
            prev = states.get(key)
            if not key.strip():
                raise ValueError("Empty stream identifier")
            if self.mode == "free" and frame.forced_next is not None:
                raise ValueError("A free run cannot supply a forced token")
            if self.mode == "teacher" and frame.forced_next is None:
                raise ValueError("Each teacher step must record its reference token")
            if prev is None:
                if frame.position != 0 or frame.context != len(frame.consumed):
                    raise ValueError("Invalid prefill or initial context")
            else:
                if prev["ended"] or frame.position != prev["steps"]:
                    raise ValueError("Submission after EOS or out-of-order step")
                if frame.context != prev["context"] + 1 or frame.consumed != [prev["feedback"]]:
                    raise ValueError("Wrong feedback or cache length")
            next_id = frame.selected if self.mode == "free" else frame.forced_next
            states[key] = dict(
                context=frame.context, steps=frame.position + 1, feedback=next_id, ended=next_id in self.eos_ids
            )
        return dict(
            scope="token and length continuity only; audit cache ownership separately", streams=states, mode=self.mode
        )
