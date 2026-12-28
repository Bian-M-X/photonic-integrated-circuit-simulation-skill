# Photonic Integrated Circuit Simulation

[简体中文](README.zh.md) · [Quick start](#quick-start) · [Device simulations](#devices) · [Optical computing](#compute) · [Agent setup](#agent) · [Reference](#documentation)

**Simulate devices in COMSOL or Ansys Lumerical and use their complex S matrices in circuits.** This agent skill and Python toolkit also support inverse design, detector calibration and optical computing experiments.

| [2 native solvers](#devices) | [7 device families](references/native-device-library.md) | [10 offline diagnostics](#compute) | [18 MCP tools · 47 resources](#agent) |
|:---:|:---:|:---:|:---:|
| Wave Optics · MODE/FDTD | Waveguides to rings | Phase to latency | Planning and analysis |

| COMSOL · Hadamard · 1550 nm | Lumerical · Add-drop ring · 1573.77 nm |
|:---:|:---:|
| [<img src="docs/showcases/hadamard-2d/figures/field-linear.png" width="420" alt="Light propagating through the optimized four-port Hadamard device">](docs/showcases/hadamard-2d/README.md) | [<img src="docs/images/lumerical/ring_field.png" width="460" alt="Field intensity in a ring coupled to two bus waveguides">](docs/research/lumerical-device-workflow-2026-10-29.md) |
| [**19/19** fixed-mask checks passed](docs/showcases/hadamard-2d/README.md) · Worst six-state conditional fidelity **99.953%**, minimum target throughput **92.47%**. | [**16** device runs · **51** input excitations](docs/research/lumerical-device-workflow-2026-10-29.md) across the suite. **15/16** passed. One coarse ring model failed diagnostics. |

Both images show **2D simulations** with independent peak normalization. The ring reached its 3 ps time limit. Its field does not establish resonance or Q. Select either image for the model and checks.

## Quick start

Use **Python 3.11+** in a fresh virtual environment. The first example needs only the open-source dependencies. The ten diagnostics are available in the [current source tree](CHANGELOG.md#unreleased).

```sh
git clone https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill.git
cd photonic-integrated-circuit-simulation-skill
python -m pip install -e .
python -B scripts/pic_compute.py suite examples/compute/synthetic.json
```

The last command prints JSON. Look for `results.receiver` to check which products the detectors can distinguish and `results.service` for the energy per accepted output token. All inputs in [this example](examples/compute/synthetic.json) are synthetic.

<details>
<summary><strong>Compose a Mach–Zehnder interferometer without a solver</strong></summary>

Run this once in a fresh project directory. The built-in analytical components let you test circuit composition before importing native data.

```powershell
photonic init demo-mzi --device-family mzi --json
photonic check --project-root demo-mzi --json
photonic circuit validate demo-mzi/circuits/assembly.json --json
photonic circuit compose demo-mzi/circuits/assembly.json `
  --output demo-mzi/data/processed/circuit_sparameters.csv `
  --summary demo-mzi/verification/circuit_summary.json --json
photonic status --project-root demo-mzi --json
```

Inspect `circuit_sparameters.csv` for complex amplitudes and `circuit_summary.json` for the composition report. Use a new directory name for another run.

</details>

<details>
<summary><strong>Recompute the published Hadamard checks</strong></summary>

```sh
python -m pip install -e ".[inverse-design]"
python -B docs/showcases/hadamard-2d/verify.py
```

The verifier checks the exported numerical data for the selected design, 19 fixed-mask validations and 13 convergence comparisons. The [seven sampled wavelengths](docs/showcases/hadamard-2d/figures/spectrum-source-data.csv) include two held out during optimization. The public bundle omits native solver files. Reproducing those runs requires a licensed installation.

</details>

<a id="devices"></a>
<a id="project-structure"></a>
<a id="real-simulation-examples"></a>

## From a device to a circuit

Start with a straight, crossing, directional coupler, multimode interferometer (MMI), Y branch, ring or ring-modulator geometry. Excite each declared input separately. Keep the complex amplitude and phase for every selected output mode, together with the port order, reference planes and wavelength grid.

| COMSOL · Euler coupler · 1550 nm | Lumerical · Directional coupler · 1548.39 nm |
|:---:|:---:|
| [<img src="docs/images/showcase/soi-euler-50-50/field-linear.png" width="465" alt="Power transfer along an Euler coupler">](docs/legacy-readme-en.md#euler-splitter) | [<img src="docs/images/lumerical/coupler_field.png" width="401" alt="Field transfer between two coupled waveguides">](docs/images/lumerical/coupler_field.png) |
| [**48.58% / 51.42%** collected power split](docs/legacy-readme-en.md#euler-splitter). One input and wavelength in a 2D effective-index model. | [**2.12 percentage points**](docs/research/lumerical-device-workflow-2026-10-29.md) maximum change in port power between mesh settings 3 and 5. Further refinement is needed. |

The couplers use different geometries and conditions. Both plots show relative intensity. For a cross-solver comparison, [match inputs and declare a tolerance](#optimization) before running either model.

<a id="comsol-subproject"></a>

<details>
<summary><strong>COMSOL Wave Optics</strong> · Prepare a straight waveguide, solve and export complex S</summary>

`prepare` generates Java and `verify` checks the inputs offline. Replace the installation path before `run`, which compiles and executes the model locally with a license.

```powershell
python -m pip install -e ".[comsol]"
photonic native list --json
photonic native prepare examples/native-devices/straight.json `
  --output runs/comsol-straight-001 --json
photonic native verify runs/comsol-straight-001 --json
photonic native run runs/comsol-straight-001 `
  --solver-root D:/Path/To/COMSOL/Multiphysics --cores 2 --timeout 600 --json
```

Replace `COMSOL_RECEIPT.json` with the receipt path returned by `run`.

```powershell
photonic native calibrate COMSOL_RECEIPT.json `
  --output runs/comsol-straight-result-001.json `
  --csv-output runs/comsol-straight-s-001.csv --json
```

The example uses a 2D scalar-index model. Check geometry, materials, mode selection, signed flux and mesh convergence before interpreting loss. The [PN example](references/pn-ring-model.md) uses prescribed depletion charge. Transport, RF response and a calibrated 3D stack require additional modeling.

[Java runner](scripts/invoke-waveguide-java-batch.ps1) · [Modal sources](references/frequency-domain-source-sweeps.md) · [Field audit](references/comsol-field-physical-audit.md) · [Passive and PN benchmarks](docs/research/native-library-v08.md)

</details>

<a id="native-lumerical"></a>
<a id="lumerical-subproject"></a>

<details>
<summary><strong>Ansys Lumerical</strong> · Plan a four-port coupler, inspect the FDTD run and export complex S</summary>

Use the installation-matched Python API. Replace the installation path. The extra below installs runtime dependencies only.

```powershell
python -m pip install -e ".[lumerical]"
photonic lumerical discover --install-root D:/Path/To/Lumerical --json
photonic lumerical plan examples/lumerical/device-coupler.json `
  --install-root D:/Path/To/Lumerical --json
```

Run with a local license. Omit `--local-license` for an already running license service. The flag allows temporary use of the existing local manager. The workflow leaves proxy and license configuration unchanged.

```powershell
photonic lumerical run examples/lumerical/device-coupler.json `
  --output runs/coupler-001 --install-root D:/Path/To/Lumerical `
  --local-license --threads 2 --timeout 300 --json
photonic lumerical inspect-result runs/coupler-001/receipt.json --json
photonic lumerical device-export runs/coupler-001/receipt.json `
  --output coupler.csv --project-root runs/circuit-data-001 --json
```

The runner retains each native `.fsp`, raw source arrays, modal checks and a receipt with file hashes. The export preserves complex values, original JSON and channel conventions. Geometry uses µm. Request fields ending in `_m` use metres.

The example uses a 2D scalar model. A separate 3D straight control has been exercised. The ring-modulator family models its optical geometry. Electrical drive and thermal dynamics need separate validation.

[Device workflow](references/lumerical-device-workflow.md) · [Backend coverage](docs/research/lumerical-capability-matrix-2026-10.md) · [Checkout launcher](scripts/invoke-lumerical.ps1)

</details>

<a id="compute"></a>

## Optical computing diagnostics

Use the [ten calculators](references/compute-calculators.md) independently. The synthetic suite demonstrates their input formats. Each calculation uses the physical assumptions supplied by the caller.

| Decision | Operations | What to inspect |
|---|---|---|
| Can the optical signals share a detector? | `phase`, `aperture` | Thermal history, phase differences and beating over the detection window |
| Can the receiver recover each product? | `demodulate`, `calibrate`, `receiver` | Correlated noise, held-out calibration error and rank loss at process corners |
| What limits throughput? | `photons`, `budget` | Optical energy for a target error, weight traffic and converter limits |
| Does the workload meet its targets? | `feedback`, `quality`, `service` | Stream isolation, paired perplexity, tail latency and joules per accepted token |

```sh
python -B scripts/pic_compute.py aperture --schema
python -B scripts/pic_compute.py receiver --schema
```

[Physical assumptions](references/compute-physical.md) · [Workload and system accounting](references/compute-system.md) · [Input conventions](references/compute-calculators.md)

<a id="optimization"></a>
<a id="compare-optimize-and-verify"></a>

## Optimization and verification

| Goal | Method | Example |
|---|---|---|
| Design a new structure | COMSOL adjoint gradients, filtering, projection and MMA | [Freeze a binary mask and validate it](examples/comsol-hadamard-inverse/README.md) |
| Tune an existing device | Evaluate one FDTD candidate at a time and resume from saved history | [Two coupler gaps and 114 CAD property checks](docs/research/lumerical-unified-tools-2026-10-30.md) |
| Compare solver outputs | Freeze geometry, materials, channels, model level and wavelength grid | [Matched power comparisons](references/dual-solver-workflows.md) |

<details>
<summary><strong>Plan inverse design or compare two existing runs</strong></summary>

```powershell
python -m pip install -e ".[inverse-design]"
python examples/comsol-hadamard-inverse/campaign.py --output runs/comsol-hadamard-plan-001
```

The campaign writes a plan by default. Follow the [licensed execution instructions](examples/comsol-hadamard-inverse/README.md) to run with `--execute`.

```powershell
photonic lumerical plan-benchmark straight --power-tolerance 0.03 --json
photonic lumerical compare-solvers COMSOL_RECEIPT.json LUMERICAL_RECEIPT.json `
  --power-tolerance 0.03 --json
photonic lumerical optimize-step examples/lumerical/device-optimization.json `
  --output runs/coupler-opt-plan-001 --json
```

Replace the two receipt paths with actual files. A tolerance of `0.03` means three absolute power percentage points. Phase needs its own alignment and checks. Keep failed comparisons. The last command plans a candidate. Adding `--execute` spends one evaluation from the budget.

[Budgeted search](references/low-cost-optimization.md) · [Fabrication](references/adjoint-and-fabrication.md) · [Error budgets](references/multifidelity-and-error-budgets.md) · [Reporting](references/optimization-and-reporting.md)

</details>

<a id="agent"></a>
<a id="use-mcp-with-the-same-data"></a>

## Agent and Python integration

To use the skill, place the checkout in your agent’s skills directory. The agent reads [`SKILL.md`](SKILL.md) under `photonic-integrated-circuit-simulation`. Installing the Python package separately provides the `photonic` and `photonic-mcp` commands.

<details>
<summary><strong>Connect an MCP client</strong> · 18 tools and 47 resources on main</summary>

Configure a stdio client with explicit project paths. Restart the server after upgrading. For Lumerical discovery, also grant `--read-root D:/Path/To/Lumerical`.

```powershell
photonic-mcp --read-root D:/Path/To/Project `
  --write-root D:/Path/To/Project/runs
```

| Task | Tools |
|---|---|
| Start a project | `list_allowed_roots`, `create_project_scaffold`, `inspect_project` |
| Reuse geometry | `list_recipes`, `inspect_recipe`, `render_recipe` |
| Plan a simulation | `run_java_batch`, `discover_lumerical_install`, `plan_lumerical_run` |
| Check and export | `inspect_lumerical_result`, `compare_lumerical_results`, `export_lumerical_result` |
| Work with data | `parse_sweep_table`, `validate_contract`, `validate_circuit`, `compose_circuit` |
| Check evidence | `audit_project_artifacts`, `gate_status` |

`run_java_batch` only produces a plan. Use the local CLI for licensed execution and the Python launcher for compute diagnostics. [MCP configuration](references/comsol-mcp-evaluation.md) · [Server source](src/photonic_workflow/mcp/server.py)

</details>

<a id="reuse-a-recipe"></a>

<details>
<summary><strong>Reuse one Euler bend across COMSOL and Lumerical</strong></summary>

The [six versioned recipes](references/modeling-recipes.md) return numeric JSON. Supported geometry can also be rendered as Java or LSF.

```powershell
photonic recipe list --json
photonic recipe inspect geometry.symmetric-euler-bend --json
photonic recipe render geometry.symmetric-euler-bend `
  --input examples/recipes/symmetric-euler-bend.json --json
```

```powershell
photonic init demo-recipes --device-family mzi --json
photonic recipe render geometry.symmetric-euler-bend `
  --input examples/recipes/symmetric-euler-bend.json `
  --renderer comsol-java-fragment --instance-id euler_main `
  --output generated/euler-main.java --project-root demo-recipes --json
photonic recipe render geometry.symmetric-euler-bend `
  --input examples/recipes/symmetric-euler-bend.json `
  --renderer lumerical-lsf-fragment --instance-id euler_main `
  --height-um 0.22 --core-index 3.476 `
  --output generated/euler-main.lsf --project-root demo-recipes --json
```

Output paths are relative to `demo-recipes`. The fragments supply geometry. Set cladding, boundaries, ports and mesh in each solver before solving.

</details>

## Documentation

| Need | Start here |
|---|---|
| Simulation and computing | [Solver index](references/solver-and-runtime-index.md) · [Diagnostics](references/compute-calculators.md) · [Verification](references/verification-gates.md) |
| Agent routing and tool selection | [Skill entrypoint](SKILL.md) · [Tool selection](references/tool-selection.md) |
| Shared engineering process | [Engineering workflow](references/engineering-workflow.md) · [Dual-solver mapping](references/dual-solver-workflows.md) |
| COMSOL execution and physics | [Environment / runner](references/environment-and-runner.md) · [Ports and wave optics](references/wave-optics-port-models.md) · [Native devices](references/native-device-library.md) |
| Lumerical execution and devices | [Installation / diagnostics](references/lumerical-workflows.md) · [Complete devices](references/lumerical-device-workflow.md) |
| Reusable numeric building blocks | [Modeling recipes](references/modeling-recipes.md) · [Executable device models](references/executable-device-models.md) |
| Circuits and quantum photonics | [Hierarchy](references/hierarchical-device-workflow.md) · [Quantum knowledge base](references/quantum-photonic-knowledge-base.md) |
| PN and inverse design | [PN ring model](references/pn-ring-model.md) · [COMSOL adjoint](references/comsol-adjoint-inverse-design.md) |
| Advanced integrations | [MATLAB](docs/architecture/matlab-integration.md) · [PDK models](docs/architecture/pdk-model.md) · [Adapter contracts](docs/architecture/adapter-contract.md) |
| Reproducibility and changes | [Maintenance](docs/maintenance.md) · [Changelog](CHANGELOG.md) · [Historical README](docs/legacy-readme-en.md) |

<a id="version-and-compatibility"></a>
<a id="updates"></a>
<a id="version-history"></a>

<details>
<summary><strong>Versions, compatibility and developer checks</strong></summary>

[![Version: 0.9.0 alpha](https://img.shields.io/badge/0.9.0-alpha-71866b)](CHANGELOG.md)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-9a765a?logo=python&logoColor=white)](pyproject.toml)
[![Python compatibility](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/python-compat.yml/badge.svg)](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/python-compat.yml)
[![Platform compatibility](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/platform-compat.yml/badge.svg)](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/platform-compat.yml)
[![Agent compatibility](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/agent-compat.yml/badge.svg)](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/agent-compat.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

The source package is [0.9.0 alpha](src/photonic_workflow/_version.py). The ten compute diagnostics and four new read-only references are [unreleased additions](CHANGELOG.md#unreleased). Use this checkout for the catalog above.

| Interface | Coverage |
|---|---|
| Python | Windows CI 3.11–3.14, portable core on Ubuntu and macOS 3.11 and 3.14 |
| MCP | Protocol `2025-06-18` |
| [API, default contract and adapter SPI](src/photonic_workflow/compatibility.py) | 1.0, individual contracts declare their schema |
| [Modeling recipes](references/modeling-recipes.md) | Request schema 1.0, six recipes at 1.0.0 |

```powershell
python -m pip install -e ".[dev,comsol,lumerical]"
python -m pytest -q
python -m ruff check src tests scripts
python scripts/test_skill_metadata.py
./scripts/sync-packaged-skill-resources.ps1
```

CI checks software, packaging and agent discovery. See the case reports for native evidence.

[Changelog](CHANGELOG.md) · [Published releases](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/releases) · [Migration](docs/migration.md) · [Maintenance](docs/maintenance.md)

</details>

**Contributing.** Include a small reproducible case, model assumptions, expected output and observed result. Keep credentials, license files, private PDKs and proprietary models out of public issues.

[MIT license](LICENSE) · [Source notes](references/source-notes.md) · [Legal and trademark notes](references/legal-and-trademark-notes.md)
This independent project includes no commercial solver or license. Product names identify optional integrations.
