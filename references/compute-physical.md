# From a driven PIC to quantities a receiver can recover

Use this route for optical arithmetic, split and coherent arrays, feedback,
multi-exposure encoding, calibration, WDM and process shifts. Component-only
questions can stop at their own evidence boundary. The offline commands use
`references/compute-calculators.md`. They do not start native tools.

## Begin with one computation and one falsifier

Write the actual operands, units, accepted independent outputs, sequencing,
power reference plane and a control implementation. For two independent inputs
and shared real weights, a complex field can represent two dot products. A
single real power measurement cannot recover two unconstrained real values.
Count real dimensions *after* nuisance removal. If the same activation is
broadcast instead, rederive the background and calibration for that role.
Choose a cheap first test that could invalidate the mechanism.

| Observed failure | Next discriminating check |
|---|---|
| Error vanishes at a matched source plane | Reconnect the actual source, splitter, load and return path with consistent modal bases |
| Shorter arm looks better | Compare at fixed launched energy, then at matched detected charge. Price the difference |
| Nominal shapes match but signs differ | Compare port order, column permutations, reference-plane offsets and phase gauge before retuning |
| A static fit passes but stream order matters | Replay the preceding commands, real sampling instants, residue and reset timing |
| Mean accuracy passes but weak outputs collapse | Inspect cancellation, smallest singular value, clipping and correlated noise for the affected rows |
| More colors increase nominal MACs | Demonstrate independent demultiplexing or count colors as terms of one result |
| Calibration removes a process shift | Replay the old calibration, observable update and per-device refit separately on unused signals |

## Geometry to field

1. Read back the material domains, silicon slab, contact openings and layer
   polarities from the saved model. A plan-view XOR cannot detect residual
   slab thickness, incorrect doping or material assignment. Verify the
   propagation direction, source polarization and control electrodes.
2. Freeze port center, transverse axes, modal phase, wavelength, temperature,
   normalization, orientation and reference planes. Check every incident
   column and its outgoing power balance. Keep reflections in the network
   when testing a return path or capacitive termination. Use
   `references/hierarchical-device-workflow.md` for the linear network.
3. Independent path phase is the integral of propagation constant over
   arc length plus component phases at the same reference planes. Avoid
   counting taper length twice. A geometric length match cannot bound phase
   if modal index, temperature, bends or component delay differ. Check the
   full band and finite symbol bandwidth. For adjacent fanout routes carry
   coupling along the actual separation history and flag extrapolated gaps.
4. Start with an isolated straight reference and mesh refinement. Check the
   quantities driving the decision, including weak complex terms, port phase
   and absorption. For a large cascade, propagate both nominal and refined
   responses to the final observable. Do not infer accuracy from solver exit
   status, geometric roundoff or agreement of one scalar.
5. For light reuse conserve optical power at each node, count every recirculation
   delay, and test stability with reflection and loss. A complementary port
   carries a signal with its own phase, spectrum, load and history.

## Modulation and acquisition

Use measured or modeled voltage-to-field transfer, including common mode,
bias, power-dependent phase and extinction. Distinguish static heaters, slow
bias updates and per-symbol modulators. A folded heater can multiply phase
per footprint. It also changes loss, adjacent-arm coupling, hot resistance and
settling. Derive the modal temperature from the optical-field weighting.
Carry the previous state across symbols and reset slots. Use a passive step
test, alternating extremes, random histories and real operand traces. Compare
a low-order thermal surrogate against independent native or measured histories.
Report chip heater power and driver/supply losses separately.

For coherent mixing, square *after* summing fields. Integrate the detector
transfer over the sample interval. Resolve beat terms, phase noise, source
coherence, leakage between colors, dispersion, nonuniform spectral responsivity,
and the electrical filter. A missing beat at one exactly aligned rectangular
window is sensitive to clock error and edge shape. Verify staggered windows,
off-grid wavelengths and correlated sources. A wavelength assigned to another
entry of the same dot product cannot also stand for an independent user.

Use per-frame generated and collected charge, not a total excess-loss
estimate. Include carriers surviving into the next frame, electrode polarity,
finite ADC aperture, saturation, dark samples and full well. For masks acting
on the same acquired samples, compute joint noise as M C M^T. Sample a shared
detector once. For sequential samples update the physical state after the first
conversion, including kickback, leakage and hold noise. Distinct exposures of
the same detector can share low-frequency drift.

## Calibration without answer leakage

For raw measurements q = A y + B z + b + noise, y holds the desired independent
real products. Subtract only nuisance terms z available to actual hardware.
After analog projection P, test rank and conditioning of P A in declared units.
A stable inverse must retain all needed directions. Count calibration reads,
memory, update frequency, bit widths, residual covariance and loss of lock.

* Use dark, each input alone, independent signed basis vectors, both operands,
  swapped assignments and held-out mixtures. Normalize the drive range. Fit an
  intercept and gains from observable pilots, reserve new samples for validation.
* Compare unmodified nominal coefficients with a deployable pilot update
  and a full recalibration. A refit using a hidden transfer matrix is an oracle.
  Validate a recovered mapping on a second device or unseen process draw.
* Distinguish narrowing a quantizer range from a physical signal-to-noise gain.
  Fix range selection before test. Archive overflows and retries, including
  failures hidden by saturation. Invalidate calibration when changing a port
  basis, readout selection, codebook, electrical load or symbol timing.

## Process and prototype

Keep mask contour erosion/dilation separate from vertical etch depth, residual
silicon, overetch into oxide and SOI thickness. For edges moving outward by d
on both sides of an isolated strip, width changes by 2d and the neighboring
gap can shrink by 2d. State which variable is swept. Partition variation into
wafer, die, spatially correlated and independent components. Separate room,
hot steady state and transients. Use the foundry model when available. Without
it, a sensitivity exercise cannot establish yield. See
`references/fabrication-aware-robust-design.md`.

Read back flattened geometry and hierarchy, units, layer map, cross-format
differences, ports, nets, opens, shorts, mirrored bump coordinates and keepouts.
Budget probes, fiber access, power delivery, control, SRAM, ADC, seal ring and
packaging before multiplying tile count. A small board coupon should expose
the spare output, dark references and independent control points needed to
falsify the readout. A slow coupon can validate the transfer and noise model.
Any fast variant still needs its own modulator, receiver and control evidence.
