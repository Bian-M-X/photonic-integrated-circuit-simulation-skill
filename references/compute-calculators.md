# Solver-free photonic compute calculators

From the skill root, with the runtime's Python dependencies available, run:

```sh
python -B scripts/pic_compute.py suite examples/compute/synthetic.json
python -B scripts/pic_compute.py receiver --schema
python -B scripts/pic_compute.py receiver my_receiver.json
python -B -m photonic_workflow.compute photons --schema
```

The module form requires the updated package or its src directory on PYTHONPATH.
An older installed photonic-workflow can coexist with a new source checkout.
Prefer the wrapper from the intended checkout to avoid version ambiguity.
The wrapper imports the adjacent source, writes JSON only to stdout, and needs
no project setup or solver. Use trusted local JSON, never a solver file.
The suite accepts an object keyed by any subset of the operations below.
A single operation accepts just the corresponding inner object. Use - as
the input path to read stdin. Exit 2 signals an invalid request. Save stderr
and avoid using partial results. Input SHA-256 identifies the original bytes.
Record the code revision and data source too. A suite is a set of diagnostics.
It does not automatically feed outputs across cases or certify a design.

| Operation | Input and output interpretation |
|---|---|
| phase | Per-path length in µm, modal phase constant rad/µm, power loss dB/cm, static phase, initial phase and one-pole time constant. Rows of target phases and dwell times yield the final state of each command, propagated into the next. Field transmission is amplitude, phase wraps relative to path zero. |
| aperture | Tone offsets in GHz, per-tone mW and radians. For rectangular gates in ns, integrates beats with sinc(Δf T) evaluated at the gate center. Default full coherence. Pass a real coherence matrix, e.g. identity for mutually incoherent sources. No filter, saturation, envelope or phase evolution model. |
| demodulate | Pass expected electrons [frames, detectors], independent read variances in electrons squared for each detector, optional joint additive covariance and linear masks on frame-major flattened samples. Output mean and covariance include shot noise. Reuse columns when a sample participates in two differences. |
| calibrate | Matched rows of known pilot products and raw observations. Fits an affine forward map, checks rank, then tests a frozen least-squares inverse on held-out named sweeps. The caller is responsible for true split independence. |
| receiver | Each corner has a name, detector-by-product linear response and detector offset. Supply a fixed analog projection and raw covariance. Inspect rank, singular values, condition and refit noise. Held errors use the original decoder and offset. Rank loss suppresses the affected refit. The threshold is relative to the largest singular value. |
| photons | Supply signal and deterministic residual sums of squares on the same restored output basis. Each independent group's shot variance contributes V_i/N_i to total squared error. See below. |
| budget | Supply a batch of ready independent positions. Outputs are ideal throughput ceilings and resource lower bounds for that batch. See below. |
| feedback | One event per forward pass with stream, zero-based position, consumed token IDs, post-consumption context length and selected ID. Start each stream at its entire unpadded prompt. Provide forced_next only in teacher mode. After EOS, omit the idle lane. Truncation remains open. This check assumes untruncated causal history and cannot verify cache contents. |
| quality | Supply same-position paired blocks with scored token counts and sums of NLL in nats, plus named layer sums of squared reference and residual. Reports paired token-weighted PPL difference, block bootstrap, pooled RMS and tails. Zero-signal layers remain in the numerator and are listed separately. |
| service | Supply elapsed window in ms, integrated joules, common-clock arrival and genuine visible token times, completion and quality flags, and latency limits. Every request enters the success denominator. Gaps and tails are observed samples only. One-token completions have no per-token spacing test. An optional max_gap_ms imposes an additional per-request hard cap. |

## Photon floor

For target relative RMS e, signal sum S and deterministic error D, let
B = e² S − D. B ≤ 0 leaves no margin for positive noise. Equal allocation
among m groups requires total incident photons m ΣV_i / B. Relative positive
allocation weights w require Σw_i Σ(V_i/w_i) / B. The unconstrained optimum
is (Σ√V_i)² / B. The last value assumes advance knowledge of variance.
Convert photons to joules at the declared wavelength and divide by useful
real MACs once. For different photon energies keep spectra separate.
Source cost includes the declared wall-to-chip efficiency only. Variable
allocation requires source modulation or reuse of redirected energy. A lossy
attenuator after a fixed source does not save wall energy.

Derive V_i from the physical decoder, not from a fitted total RMS. In the
pure shot case if the detector means are N_i p and the recovered vector is
L q / N_i, the coefficient equals trace(L diag(p) L^T). Apply output scale
before taking the trace. For a joint detector model include covariance before
linear decoding. Static residuals add coherently before squaring. Exposure-
independent voltage noise, clipping, gain drift and saturation require a
different law or full replay. Do not hide them inside a shot-noise coefficient.

## Batch ceiling

A physical site delivers independent_outputs real dot products per independent
wavelength group. terms_per_dot already counts the contributions from all
wavelengths_per_dot, symbols and frames in a dot. The total wavelengths must
partition into disjoint groups. Count reset and polarity frames. Converter
samples and control cycles are totals for an issued group across the mapped
hardware. Optical real MACs are mapped products per user before unused space.
Use mapped_groups to charge incomplete groups or serialized remapping.
Electronic MACs include redundant work while required real MACs count each
model operation once. Use sustained, aggregate resource rates. Each link
has bytes per batch and per user and uses decimal GB/s. Group limits, link
times and electronic time overlap ideally. Only serialized_ms is added.
Total traffic and counts must already include protection, calibration and
retry as appropriate. Check dependencies with a separate event trace.

## Synthetic checks

In the example the two differential outputs share a detector. Their noise
covariance has off-diagonal 1 in receiver and 9 in the two-frame count example.
The collapsed corner has rank one. Equal lengths still yield different phases.
A short optical gate exhibits beats. The photon bound falls from 100 to 80
total photons with ideal allocation. Four wavelengths produce only two independent
groups. The array peak is 1.024 TOPS while the shared link limits useful work to
0.064 TOPS. Only one of three offered requests meets the synthetic deadline.
These small numbers validate bookkeeping. They are not hardware results.
