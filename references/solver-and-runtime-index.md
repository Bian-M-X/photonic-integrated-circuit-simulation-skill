# Solver and runtime index

Paths in this index are relative to the skill root.

## Read only the relevant route

Choose the matching row and inspect the relevant sections, including their
prerequisites. Expand reading when dependencies or contradictions require it;
do not load the entire reference library or all agent cards by default.

| Current task | Start here |
|---|---|
| Choose a tool, discover capabilities, or add an integration | `references/tool-selection.md` |
| Plan or advance component/circuit qualification | `references/engineering-workflow.md`; gate definitions in `references/verification-gates.md` |
| COMSOL setup, paths, compile/batch, failure logs | `references/environment-and-runner.md` |
| Lumerical installation/API, MODE/FDTD diagnostics, geometry migration or complex S exchange | `references/lumerical-workflows.md` |
| Lumerical complete-device source sweeps, receipt-bound circuit export or native candidate evaluation | `references/lumerical-device-workflow.md` |
| Reuse recipes across solvers, compare native results or choose backend-specific workflow steps | `references/dual-solver-workflows.md` |
| Materials, selections, ports, studies, mesh, datasets and exports | `references/wave-optics-port-models.md` |
| Blank, zero or implausible fields; plotting and leakage | `references/comsol-field-physical-audit.md` |
| Canary flux/modal mismatch or saved quadrature records | `examples/comsol-device-canary/README.md` (offline audit); `references/frequency-domain-source-sweeps.md` |
| Prepare symmetric taper geometry or an equal-width control without solving | `examples/comsol-device-canary/README.md` (offline profile tool) |
| Prepare a return-to-center Euler bend or its zero-angle geometry control | `examples/comsol-device-canary/README.md` (offline bend geometry); `references/smooth-bend-geometry.md` |
| Prepare an identified bend geometry-only native probe or check its bundle | `examples/comsol-device-canary/README.md` (native geometry probe preparation) |
| Prepare a profile-specific modes source or validate its checkpoint provenance | `examples/comsol-device-canary/README.md` (profile-bound mode route) |
| Resume a driven profile from identified mode evidence or inspect its complex S/flux | `examples/comsol-device-canary/README.md` (profile-bound driven route) |
| Final geometry/material readback, conditional S checks, near-zero phase or actual tool consumption | `references/executable-diagnostics.md` |
| Multiple excitations, complex S columns, phase/gauge alignment | `references/frequency-domain-source-sweeps.md` |
| Geometry, port-window, dispersion or two-port diagnostic code | `references/modeling-recipes.md`; bends also `references/smooth-bend-geometry.md` |
| Waveguide, bend, taper, coupler, ring or grating design | `references/device-family-workflows.md` |
| Evaluate or export analytic/reduced complex S, including ideal MMI and Y splitters | `references/executable-device-models.md` |
| Prepare, run or calibrate native crossing/coupler/MMI/Y/ring device code or a PN-depletion probe | `references/native-device-library.md`; requests in `examples/native-devices/` |
| MZI/aMZI/LT-aMZI, imbalance, FSR | `references/interferometer-workflows.md`; quantum-source work also `references/quantum-photonic-knowledge-base.md` |
| Complex-S circuit composition or layout/connectivity | `references/hierarchical-device-workflow.md` |
| Sweeps, optimization, corners or reports | `references/optimization-and-reporting.md` |
| Choose an optimizer or reduce full-wave evaluation count | `references/low-cost-optimization.md` |
| Topology/shape gradients, filtering, robustness or fabrication | `references/adjoint-and-fabrication.md` |
| Process variation, sensitivity-guided mask correction, or manufacturing-model adoption | `references/fabrication-aware-robust-design.md` |
| Execute native COMSOL adjoint/MMA or reproduce the 2D Hadamard example | `references/comsol-adjoint-inverse-design.md` |
| Coarse-to-fine transfer, uncertain rankings or circuit error allocation | `references/multifidelity-and-error-budgets.md` |
| CPU/GPU, memory, core count or solver timing | `references/comsol-performance.md` |
| Paper-based method selection or recent inverse-design techniques | `references/inverse-design-evidence.md` |
| Project provenance, git and handoffs | `references/project-structure-and-git.md` |
| Runtime internals, MATLAB, adapters, PDKs or maintenance | Follow the developer-document links in `references/tool-selection.md` |
| Publication, attribution or third-party assets | `references/source-notes.md`, `references/legal-and-trademark-notes.md` |
| Explicitly requested or otherwise authorized delegation | `references/subagent-orchestration.md`, then the relevant role only |

## Use the available tools

For project services, prefer the installed `photonic` CLI or its MCP equivalent;
they share package logic. A plain explanation or direct source edit needs no
runtime. Check the live tool list or command help before assuming a capability
exists. MCP prefixes and installed versions may differ between hosts.

- Existing project: `photonic status --project-root <project> --json`.
- Environment diagnosis: `photonic doctor --project-root <project> --json`.
- Budgeted candidate suggestion: `photonic optimize suggest <spec> --trials
  <directory> --json`; read the budget route for its supported subset. This is
  read-only and never executes a solver or promotes evidence.
- Reusable code: `photonic recipe list --json`, then inspect only the selected
  recipe; MCP equivalents are `list_recipes`, `inspect_recipe`, `render_recipe`.
  Circular/Euler geometry also supports `lumerical-lsf-fragment` with explicit
  extrusion height and core index. Keep geometry rendering separate from a solve.
- Exported observations: `photonic audit diagnostics <request.json>
  --fail-on-issues --json`; conditional checks never promote a device gate.
- Parameterized device baselines: `photonic device list --json`, then
  `photonic device evaluate <request.json> --json`; export complete complex S
  with `device export` for circuit screening. These do not run a field solver.
- Native Lumerical: `photonic lumerical discover`, then `plan` and `run` for
  MODE/FDTD diagnostics, CAD readback or `fdtd-device` source sweeps. The device
  route reuses seven optical geometry families and reviewed dispersion recipes;
  `device-export` verifies receipt-bound complete complex S for circuits,
  `compare-devices` compares matched powers, and `optimize-step` evaluates one
  shared-budget candidate only with `--execute`. Read the complete-device route
  for units, modal-basis checks and unsupported multiphysics/adjoint paths.
- MCP discovery: read `photonic://server/manifest` and use `list_allowed_roots`
  when paths matter. `run_java_batch` is a compatibility name for a **plan-only**
  tool. It cannot run COMSOL.
  Lumerical MCP tools share CLI discovery, planning, receipt inspection, power
  comparison and export; they do not start a vendor process. Reconnect a running
  server after updating its package to discover the new tools.

Keep large arrays, fields and meshes in files. Return compact diagnostics with
artifact paths, units, source/run identity and hashes where relevant. Prefer
existing validated recipes over rewriting numerical geometry or material fits;
use reviewed source code for model construction beyond recipe coverage.
