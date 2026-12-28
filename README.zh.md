# 光子集成电路仿真

[English](README.md) · [快速开始](#快速开始) · [器件仿真](#devices) · [光计算诊断](#compute) · [智能体接入](#agent) · [文档导航](#文档导航)

**用 COMSOL 或 Ansys Lumerical 仿真器件，提取复数 S 矩阵，再组合光子电路。** 这套智能体技能和 Python 工具还支持逆向设计、探测器标定与光计算系统评估。

| [2 套原生求解器](#devices) | [7 类器件](references/native-device-library.md) | [10 项离线诊断](#compute) | [18 个 MCP 工具 · 47 项资源](#agent) |
|:---:|:---:|:---:|:---:|
| Wave Optics · MODE/FDTD | 直波导、耦合器、微环等 | 相位、光量与服务延迟 | 智能体规划与结果分析 |

| COMSOL · Hadamard 器件 · 1550 nm | Lumerical · 双总线微环 · 1573.77 nm |
|:---:|:---:|
| [<img src="docs/showcases/hadamard-2d/figures/field-linear.png" width="420" alt="优化后的四端口 Hadamard 器件内的光场分布">](docs/showcases/hadamard-2d/README.md) | [<img src="docs/images/lumerical/ring_field.png" width="460" alt="微环与两条总线波导之间的光场分布">](docs/research/lumerical-device-workflow-2026-10-29.md) |
| [固定掩膜验证 **19/19** 通过](docs/showcases/hadamard-2d/README.md)。六态条件保真度最低 **99.953%**，目标端口吞吐率最低 **92.47%**。 | [全组器件 **16 次求解、51 次输入激励**](docs/research/lumerical-device-workflow-2026-10-29.md)。**15/16** 通过诊断，保留了粗网格微环的失败记录。 |

两图均为**二维仿真**，各自按峰值归一化。微环计算达到 3 ps 时间上限，单凭场图无法确定谐振波长或品质因数 Q。点击图片可查阅模型和验证记录。

## 快速开始

建议使用 **Python 3.11+** 的独立虚拟环境。下面的例子只依赖开源软件包，无需商业求解器或许可。十项诊断请使用[当前仓库源码](CHANGELOG.md#unreleased)。

```sh
git clone https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill.git
cd photonic-integrated-circuit-simulation-skill
python -m pip install -e .
python -B scripts/pic_compute.py suite examples/compute/synthetic.json
```

最后一条命令输出 JSON。先看 `results.receiver`，了解探测器能分辨哪些乘积。再看 `results.service`，查看每个合格输出词元的能耗。[示例输入](examples/compute/synthetic.json)均为合成数据。

<details>
<summary><strong>离线组合马赫–曾德尔干涉仪（MZI）</strong></summary>

先用内置解析器件检查电路连接和矩阵组合，再导入原生求解数据。重复运行时换用新的项目目录名。

```powershell
photonic init demo-mzi --device-family mzi --json
photonic check --project-root demo-mzi --json
photonic circuit validate demo-mzi/circuits/assembly.json --json
photonic circuit compose demo-mzi/circuits/assembly.json `
  --output demo-mzi/data/processed/circuit_sparameters.csv `
  --summary demo-mzi/verification/circuit_summary.json --json
photonic status --project-root demo-mzi --json
```

在 `circuit_sparameters.csv` 中查看复振幅，在 `circuit_summary.json` 中核对组合结果。

</details>

<details>
<summary><strong>复算公开的 Hadamard 器件验证数据</strong></summary>

```sh
python -m pip install -e ".[inverse-design]"
python -B docs/showcases/hadamard-2d/verify.py
```

脚本检查选定设计、19 次固定掩膜验证和 13 组收敛比较的数值自洽性。[七个采样波长](docs/showcases/hadamard-2d/figures/spectrum-source-data.csv)中有两个未参与优化。公开数据包省略了原生求解文件，重新执行这些仿真需要本地 COMSOL 许可。

</details>

<a id="devices"></a>
<a id="项目结构"></a>
<a id="实际仿真图样"></a>

## 从器件到电路

可从直波导、波导交叉、定向耦合器、多模干涉器（MMI）、Y 分支、微环或环调制器几何开始。逐个激励声明的输入端口，记录每个选定输出模式的幅度与相位。组合电路时同时保留端口顺序、参考面和波长网格。

| COMSOL · Euler 耦合器 · 1550 nm | Lumerical · 定向耦合器 · 1548.39 nm |
|:---:|:---:|
| [<img src="docs/images/showcase/soi-euler-50-50/field-linear.png" width="465" alt="光沿 Euler 耦合器在两臂之间转移">](docs/legacy-readme-zh.md#euler-splitter) | [<img src="docs/images/lumerical/coupler_field.png" width="401" alt="两条平行波导中的定向耦合光场">](docs/images/lumerical/coupler_field.png) |
| [收集到的输出功率比为 **48.58% / 51.42%**](docs/legacy-readme-zh.md#euler-splitter)。采用二维有效折射率模型，仅验证单输入、单波长。 | [端口功率最大变化 **2.12 个百分点**](docs/research/lumerical-device-workflow-2026-10-29.md)。网格设置从 3 调至 5 后仍有偏差，需要继续检查收敛性。 |

两种耦合器的几何和求解条件不同，图中颜色仅表示相对强度。若要对比两套求解器，应在运行前[匹配输入并规定容差](#optimization)。

<a id="原生-comsol-工作流"></a>

<details>
<summary><strong>COMSOL Wave Optics</strong> · 准备直波导、求解并导出复数 S 矩阵</summary>

`prepare` 生成 Java 模型，`verify` 离线检查输入。执行 `run` 前先替换安装路径，这一步才会在本机使用许可编译并运行模型。

```powershell
python -m pip install -e ".[comsol]"
photonic native list --json
photonic native prepare examples/native-devices/straight.json `
  --output runs/comsol-straight-001 --json
photonic native verify runs/comsol-straight-001 --json
photonic native run runs/comsol-straight-001 `
  --solver-root D:/Path/To/COMSOL/Multiphysics --cores 2 --timeout 600 --json
```

把 `COMSOL_RECEIPT.json` 替换为 `run` 返回的实际回执路径。

```powershell
photonic native calibrate COMSOL_RECEIPT.json `
  --output runs/comsol-straight-result-001.json `
  --csv-output runs/comsol-straight-s-001.csv --json
```

示例采用二维标量折射率模型。解释损耗前请核对几何、材料、端口模式、有符号通量和网格收敛性。[PN 示例](references/pn-ring-model.md)给定耗尽区电荷分布，载流子输运、射频响应与三维工艺结构还需另行建模。

[Java 运行器](scripts/invoke-waveguide-java-batch.ps1) · [逐源激励](references/frequency-domain-source-sweeps.md) · [场量核查](references/comsol-field-physical-audit.md) · [无源器件与 PN 基准](docs/research/native-library-v08.md)

</details>

<a id="原生-lumerical-工作流"></a>

<details>
<summary><strong>Ansys Lumerical</strong> · 规划四端口耦合器、检查 FDTD 结果并导出数据</summary>

使用与本机安装版本匹配的 Python API。请替换安装路径。以下安装命令只补充运行库依赖。

```powershell
python -m pip install -e ".[lumerical]"
photonic lumerical discover --install-root D:/Path/To/Lumerical --json
photonic lumerical plan examples/lumerical/device-coupler.json `
  --install-root D:/Path/To/Lumerical --json
```

运行需要本地许可。已有运行中的许可服务时可省略 `--local-license`。此选项允许临时使用本机现有的许可管理器，保留代理与许可配置。

```powershell
photonic lumerical run examples/lumerical/device-coupler.json `
  --output runs/coupler-001 --install-root D:/Path/To/Lumerical `
  --local-license --threads 2 --timeout 300 --json
photonic lumerical inspect-result runs/coupler-001/receipt.json --json
photonic lumerical device-export runs/coupler-001/receipt.json `
  --output coupler.csv --project-root runs/circuit-data-001 --json
```

每个源都保留原生 `.fsp`、原始数组、模场检查结果及文件哈希回执。导出时保留复数值、原始 JSON 和通道约定。几何单位为 µm，名称以 `_m` 结尾的请求字段使用米。

此例使用二维标量模型。另有独立的三维直波导对照。环调制器示例只建立光学几何，电驱动与热动态需单独验证。

[器件工作流](references/lumerical-device-workflow.md) · [建模能力范围](docs/research/lumerical-capability-matrix-2026-10.md) · [源码启动器](scripts/invoke-lumerical.ps1)

</details>

<a id="compute"></a>

## 光计算的离线诊断

[十项计算工具](references/compute-calculators.md)均可独立运行。合成示例展示输入格式，实际结论取决于使用者提供的物理参数和假设。

| 研究问题 | 调用工具 | 重点看什么 |
|---|---|---|
| 多路光能否共用一个探测器 | `phase`、`aperture` | 热历史、相位差、有限探测窗内的拍频 |
| 各个乘积能否独立读回 | `demodulate`、`calibrate`、`receiver` | 相关噪声、留出样本的标定误差、工艺偏差下的矩阵秩 |
| 算力受哪一环节限制 | `photons`、`budget` | 满足误差目标所需的光量、供权流量、转换器上限 |
| 完整任务能否达标 | `feedback`、`quality`、`service` | 多用户隔离、配对困惑度、尾延迟、每合格词元能耗 |

```sh
python -B scripts/pic_compute.py aperture --schema
python -B scripts/pic_compute.py receiver --schema
```

[物理假设与读出](references/compute-physical.md) · [整模回放与系统核算](references/compute-system.md) · [输入格式与单位](references/compute-calculators.md)

<a id="optimization"></a>

## 对照、优化与验证

| 目标 | 方法 | 可查阅的实例 |
|---|---|---|
| 设计新结构 | COMSOL 伴随梯度、滤波、投影与 MMA 优化 | [冻结二值掩膜并验证](examples/comsol-hadamard-inverse/README.md) |
| 调整器件参数 | 逐个评估 FDTD 候选，从历史记录续跑 | [两种耦合间隙与 114 项 CAD 属性核对](docs/research/lumerical-unified-tools-2026-10-30.md) |
| 比较两个求解器 | 固定几何、材料、通道、模型层级及波长网格 | [同条件下的功率对照](references/dual-solver-workflows.md) |

<details>
<summary><strong>生成逆向设计计划，或对比两个已有的求解结果</strong></summary>

```powershell
python -m pip install -e ".[inverse-design]"
python examples/comsol-hadamard-inverse/campaign.py --output runs/comsol-hadamard-plan-001
```

默认只生成计划。如需实际运行，按[原生示例](examples/comsol-hadamard-inverse/README.md)配置许可与路径后再加 `--execute`。

```powershell
photonic lumerical plan-benchmark straight --power-tolerance 0.03 --json
photonic lumerical compare-solvers COMSOL_RECEIPT.json LUMERICAL_RECEIPT.json `
  --power-tolerance 0.03 --json
photonic lumerical optimize-step examples/lumerical/device-optimization.json `
  --output runs/coupler-opt-plan-001 --json
```

请替换两份回执的路径。`0.03` 表示三个绝对功率百分点，相位需要另做对齐与检查。比较未通过时也要保留记录。最后一条命令仅规划候选，加入 `--execute` 才会消耗一次求解预算。

[预算内搜索](references/low-cost-optimization.md) · [工艺容差](references/adjoint-and-fabrication.md) · [误差预算](references/multifidelity-and-error-budgets.md) · [结果报告](references/optimization-and-reporting.md)

</details>

<a id="agent"></a>
<a id="用-mcp-消费同一份数据"></a>

## 智能体与 Python 接入

将仓库放入智能体可发现的技能目录。智能体从 [`SKILL.md`](SKILL.md) 读取名为 `photonic-integrated-circuit-simulation` 的技能。另行安装 Python 包后，可以使用 `photonic` 和 `photonic-mcp` 命令。

<details>
<summary><strong>连接 MCP 客户端</strong> · 主分支提供 18 个工具和 47 项资源</summary>

在客户端配置 stdio 启动命令和项目的读写路径。更新后重启服务即可刷新目录。若需发现 Lumerical 安装位置，请加上 `--read-root D:/Path/To/Lumerical`。

```powershell
photonic-mcp --read-root D:/Path/To/Project `
  --write-root D:/Path/To/Project/runs
```

| 任务 | 工具 |
|---|---|
| 创建与查看项目 | `list_allowed_roots`、`create_project_scaffold`、`inspect_project` |
| 复用几何 | `list_recipes`、`inspect_recipe`、`render_recipe` |
| 规划仿真 | `run_java_batch`、`discover_lumerical_install`、`plan_lumerical_run` |
| 核查与导出 | `inspect_lumerical_result`、`compare_lumerical_results`、`export_lumerical_result` |
| 处理数据与组合电路 | `parse_sweep_table`、`validate_contract`、`validate_circuit`、`compose_circuit` |
| 检查验证记录 | `audit_project_artifacts`、`gate_status` |

`run_java_batch` 仅生成计划。需要许可的求解请使用本地 CLI，光计算诊断通过 Python 脚本运行。[MCP 配置](references/comsol-mcp-evaluation.md) · [服务源码](src/photonic_workflow/mcp/server.py)

</details>

<a id="复用建模配方"></a>

<details>
<summary><strong>为 COMSOL 和 Lumerical 生成同一个 Euler 弯</strong></summary>

[六个版本化建模配方](references/modeling-recipes.md)都可以输出数值 JSON。受支持的几何还可以生成 Java 或 LSF 片段。

```powershell
photonic recipe list --json
photonic recipe inspect geometry.symmetric-euler-bend --json
photonic recipe render geometry.symmetric-euler-bend `
  --input examples/recipes/symmetric-euler-bend.json `
  --renderer canonical-json --json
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

输出路径相对于 `demo-recipes`。这些片段只提供几何。求解前要在各自的软件中设置包层、边界、端口和网格。

</details>

## 文档导航

| 需要做什么 | 从这里开始 |
|---|---|
| 仿真与计算工具总览 | [求解器索引](references/solver-and-runtime-index.md) · [光计算工具](references/compute-calculators.md) · [验收检查](references/verification-gates.md) |
| 智能体路由与工具选择 | [SKILL.md](SKILL.md) · [工具选择](references/tool-selection.md) |
| 共同工程流程 | [工程工作流](references/engineering-workflow.md) · [双求解器对应](references/dual-solver-workflows.md) |
| COMSOL 运行和器件 | [环境与运行器](references/environment-and-runner.md) · [原生器件库](references/native-device-library.md) · [端口与波动光学](references/wave-optics-port-models.md) |
| Lumerical 运行和器件 | [安装与诊断](references/lumerical-workflows.md) · [完整器件](references/lumerical-device-workflow.md) |
| 可复用数值工具 | [建模配方](references/modeling-recipes.md) · [可执行器件模型](references/executable-device-models.md) |
| 电路与量子光子学 | [层次组合](references/hierarchical-device-workflow.md) · [量子知识库](references/quantum-photonic-knowledge-base.md) |
| PN 与逆向设计 | [PN 环模型](references/pn-ring-model.md) · [COMSOL 伴随](references/comsol-adjoint-inverse-design.md) |
| 其他工具集成 | [MATLAB](docs/architecture/matlab-integration.md) · [PDK 模型](docs/architecture/pdk-model.md) · [适配器合同](docs/architecture/adapter-contract.md) |
| 复现、维护与历史 | [维护说明](docs/maintenance.md) · [CHANGELOG](CHANGELOG.md) · [历史 README](docs/legacy-readme-zh.md) |

<a id="版本与兼容性"></a>
<a id="updates"></a>
<a id="版本记录"></a>

<details>
<summary><strong>版本、兼容性与开发检查</strong></summary>

[![Version: 0.9.0 alpha](https://img.shields.io/badge/0.9.0-alpha-71866b)](CHANGELOG.md)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-9a765a?logo=python&logoColor=white)](pyproject.toml)
[![Python compatibility](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/python-compat.yml/badge.svg)](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/python-compat.yml)
[![Platform compatibility](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/platform-compat.yml/badge.svg)](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/platform-compat.yml)
[![Agent compatibility](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/agent-compat.yml/badge.svg)](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/actions/workflows/agent-compat.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

源码包版本为 [0.9.0 alpha](src/photonic_workflow/_version.py)。十项光计算诊断和四份新增只读资料属于[尚未单独发版的更新](CHANGELOG.md#unreleased)。请用当前源码获取上面列出的完整功能。

| 接口 | 覆盖范围 |
|---|---|
| Python | Windows 持续集成覆盖 3.11–3.14，Ubuntu 和 macOS 验证 3.11 与 3.14 的可移植核心 |
| MCP | 协议 `2025-06-18` |
| [API、默认数据格式与适配器 SPI](src/photonic_workflow/compatibility.py) | 1.0，各类数据可另行声明版本 |
| [建模配方](references/modeling-recipes.md) | 请求格式 1.0，六个配方的版本均为 1.0.0 |

```powershell
python -m pip install -e ".[dev,comsol,lumerical]"
python -m pytest -q
python -m ruff check src tests scripts
python scripts/test_skill_metadata.py
./scripts/sync-packaged-skill-resources.ps1
```

持续集成检查软件、打包和智能体发现机制。原生求解的验证结果见对应案例报告。

[更新记录](CHANGELOG.md) · [已发布版本](https://github.com/Bian-M-X/photonic-integrated-circuit-simulation-skill/releases) · [迁移说明](docs/migration.md) · [维护说明](docs/maintenance.md)

</details>

**参与贡献**　请附最小复现案例、模型假设、预期输出与实际结果。请勿在公开讨论中提交凭据、许可文件、私有 PDK 或专有模型。

[MIT 许可](LICENSE) · [来源说明](references/source-notes.md) · [法律与商标说明](references/legal-and-trademark-notes.md)

本项目独立开发，不含商业求解器及其许可。产品名称仅用于标识可选集成。
