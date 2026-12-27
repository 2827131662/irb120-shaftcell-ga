# 基于遗传算法的 ABB IRB 120 工业机器人减速器轴系装配工作站路径规划与生产效能优化

**在线仓库**：<https://github.com/2827131662/irb120-shaftcell-ga>（`main` 分支；GitHub Actions 单元测试与几何校核已通过）

这是一个面向课程大作业的**可复现数字实验项目**：把管理效率指标、轴系装配工艺、ABB IRB 120 几何与关节约束、遗传算法（GA）和资源受限排程放在同一个模型里。项目不是 RobotStudio 工程的替代品，也不使用任何企业真实产量或成本数据。

> **一句话结论（模型内）**：对 6 台同规格轴系模块，GA 将批次完工时间从 286.19 s 降到 263.88 s（−7.80%），理论批次产能从 75.47 台/h 提到 81.86 台/h（+8.46%），机器人利用率由 72.33% 提到 80.58%。代价是平均流程时间由 47.70 s 上升到 80.78 s，因此“效率优先”与“交期/在制品优先”需要分别权衡。

## 1. 研究问题与边界

- **工程对象**：小型减速器输入轴系，包括输入轴、轴承 A、传动齿轮、轴承 B；单台机器人完成 7 道取放/装配作业，共享压机完成 2 次自动压装周期。
- **机器人**：ABB IRB 120-3/0.6，六轴，额定有效载荷 3 kg、额定腕心可达半径 580 mm、本体质量 25 kg、位置重复性 0.01 mm；轴速度 250/250/250/320/320/420 °/s。工具长 85 mm、质量 0.55 kg；工具加最大零件集合计 1.37 kg。
- **工作站资源**：1 台机器人、1 台压机、4 个料盘、1 个成品托盘、1 个双工位装配缓冲台（容量 2）。
- **优化问题**：在每台单元内部工序先后、单机器人、单压机、双工位缓冲容量和自动压装计时约束下，寻找 6 台同批订单的机器人作业访问顺序，使

  `J = T_batch + 0.04 × T_travel`

  最小，其中 `T_batch` 为最后一件成品完成时间（makespan），`T_travel` 为所有抬升位形之间的机器人转移时间。`0.04` 仅用于在完工时间接近的个体间作次级排序。
- **模型口径**：任务级路径规划（GA 搜索访问顺序）+ 局部关节空间同步 PTP 时间模型。工具尖端路径由正运动学与关节线性插补采样得到；未做完整三维碰撞检测、动力学辨识或控制器级轨迹规划。

## 2. 可复现结果

数据来自项目内 `out/summary.json`。运行：Python 3.9+、NumPy；10 个独立 GA 种子，每个种子 80 个体 × 140 代；随机搜索 600 个可行优先列表。

| 策略 | makespan / s | 理论批次产能 / (台·h⁻¹) | 机器人利用率 / % | 平均流程时间 / s | 缓冲平均 WIP / 台 |
|---|---:|---:|---:|---:|---:|
| 顺序基线（不穿插） | 286.194 | 75.473 | 72.33 | 47.699 | 0.113 |
| 轮转优先启发式 | 282.912 | 76.349 | 73.65 | 87.129 | 0.943 |
| 随机优先列表最优（600 个） | 274.172 | 78.783 | 76.21 | 84.216 | 0.882 |
| **GA 最优（seed 2026）** | **263.875** | **81.857** | **80.58** | 80.784 | 0.837 |

**稳健性**：10 个种子的 GA 最优 makespan 均值为 264.256 s，总体标准差 1.142 s（样本标准差 1.204 s），最差为 267.683 s；9/10 个种子达到同一最好 makespan 263.875 s。GA 相对于顺序基线的 makespan 降低 7.80%，产能提升 8.46%，机器人利用率提高 8.25 个百分点，机器人空闲由 79.20 s 降到 51.25 s。

**管理权衡**：GA 排程的平均流程时间比顺序基线高约 69.4%，双工位缓冲的平均 WIP 从 0.113 台升到 0.837 台。因而，GA 的“产能最优”并不等于“交期最优”。若企业以最小化流程时间/在制品为先，应改变目标权重或做多目标优化，而不能只照搬该排程。

**校核**：正运动学零位法兰位置与公开 DH 推导结果 `(0.374, 0, 0.630) m` 一致；7 个接触位形及抬升位形均在关节限位内，最小余量 18°；所有抬升位形之间的直连路径最小工具尖端桌面间隙 214.6 mm、最大半径 499.3 mm（额定腕心可达半径 580 mm）。这些只是几何/质量初筛，不等于安全认证。

完整表格与口径见 [`out/summary.json`](out/summary.json)，最优动作时序见 [`out/best_schedule.json`](out/best_schedule.json)，逐种子结果见 [`out/ga_per_seed.csv`](out/ga_per_seed.csv)，图表见 [`figures/`](figures/)。

### 课程交付物

- 研究报告 Word：[`docs/report.docx`](docs/report.docx)（51 页；正文约 2.0 万个汉字、34 篇参考文献）
- 研究报告 PDF：[`docs/report.pdf`](docs/report.pdf)
- 答辩 PPT：[`docs/slides.pptx`](docs/slides.pptx)（20 页，含逐页讲稿备注）
- PPT PDF 预览：[`docs/slides.pdf`](docs/slides.pdf)
- 交付核验记录：[`docs/verification.json`](docs/verification.json)（字数、页数、引用覆盖、测试和备注统计）

报告可从 `tools/report_content.py` 的内容块重新生成，PPT 可从 `tools/build_slides.py` 重新生成；两者均读取本仓库的 `out/` 结果和 `figures/`，不会另造数据。

## 3. 快速开始

在项目根目录运行（Windows PowerShell/CMD 均可）：

```powershell
python -m pip install -r requirements.txt
python -m shaftcell.cli verify
python -m shaftcell.cli run --out out --seeds 2026,2027,2028,2029,2030,2031,2032,2033,2034,2035 --population 80 --generations 140 --random-samples 600
python -m unittest discover -s tests -v
```

重新生成图片需要 Pillow：

```powershell
python -m pip install -r requirements-figures.txt
python tools/make_figures.py
```

重新生成 Word 报告 / PPT（需要 `python-docx`、`python-pptx`、`pypdf`）：

```powershell
python tools/build_report.py --out docs/report.docx --toc-json docs/toc_pages.json
python tools/build_slides.py
```

`docs/toc_pages.json` 是最终 51 页版式对应的目录页码。若修改了报告内容或换用不同排版环境的字体，应先用 Word 或 LibreOffice 导出 PDF，再用 `python tools/report_toc.py docs/report.pdf --out docs/toc_pages.json` 重新提取页码，最后再生成一次 Word。本仓库已附带更新过目录的 `docs/report.docx` 与 `docs/report.pdf`，一般不必重跑这一流程。在线仓库与后续更新说明见 [`docs/PUBLISHING.md`](docs/PUBLISHING.md)。

也可以直接使用模块入口：

```powershell
python -m shaftcell run --out out --seeds 2026 --population 80 --generations 140
```

**PyCharm 一键运行**：项目自带共享运行配置（`.run/`）。重新打开项目后，在右上角运行配置下拉框中选择：

- `0 · 一键运行全部（几何校核 + GA）`：**推荐**。它运行根目录的 `run_all.py`，一次完成几何校核、完整 10 种子实验并打印关键结果；
- `1 · 几何校核 verify`：检查 Python 解释器、DH 几何与工位可达性；
- `2 · 完整 GA 实验（约 43 秒）`：运行正式 10 种子实验并写入 `out/`；
- `3 · 运行单元测试（12 项）`：执行全部自动测试。

也可以直接在项目树中右键 [`run_all.py`](run_all.py) → **Run 'run_all'**，或者打开这个文件后点击右上角绿色运行按钮。请使用这些配置/入口或 Terminal 的 `python -m ...` 命令；不要直接对 `shaftcell/` 内的 `.py` 子模块按 F5，也不要尝试“运行”`pyproject.toml`。`.run/` 中的配置使用项目虚拟环境。

完整正式实验在本机约 43 s；较小配置（`--population 24 --generations 12`）可用于快速冒烟测试。随机种子固定，结果可逐位复现。

## 4. 项目结构

| 路径 | 作用 |
|---|---|
| `shaftcell/config.py` | 公开规格参数、显式假设、工位关节角、工序与资源数据 |
| `shaftcell/kinematics.py` | 标准 DH 正运动学、工具尖端、关节限位、同步 PTP 梯形时间、间隙采样 |
| `shaftcell/workstation.py` | 7 道机器人工序、压机自动周期、双工位缓冲、顺序/优先列表解码和 KPI |
| `shaftcell/genetic.py` | 多集排列编码、顺序交叉 OX、交换变异、锦标赛选择、精英保留、GA 主循环 |
| `shaftcell/experiments.py` | 顺序/轮转/随机基线、10 种子重跑、CSV/JSON 结果包 |
| `shaftcell/cli.py` | `verify` 和 `run` 命令行入口 |
| `tests/test_shaftcell.py` | 12 个几何、算子、排程不变量、可重复性测试 |
| `tools/make_figures.py` | 从结果包生成报告/PPT 插图（Pillow，不依赖 Matplotlib） |
| `third_party/TSP-GA/` | 作为编码结构参考的 MIT 上游项目原始快照 |
| `out/`、`figures/` | 正式实验结果、最优排程与插图 |

**代码规模**：`shaftcell/` 主包共约 1220 行，其中模型与算法核心（配置、运动学、排程、GA）约 880 行；另有约 160 行测试、约 650 行图表脚本。这里的“约 1000 行”是指主项目代码量级，而非为凑行数生成死代码。

## 5. 算法要点

### 5.1 编码

一批 `N = 6` 台、每台 `7` 道机器人作业。染色体长度为 `7N = 42`，每个单号（0–5）恰好出现 7 次；**同一单号第 k 次出现对应第 k 道工序**。任何多集排列都天然满足单台内部的工序先后，因此 OX 交叉与交换变异后无需修复算子。候选排列数为

`42! / (7!)^6 ≈ 8.57 × 10^28`。

这是对经典 TSP-GA 的改编：上游的 `Gene`/`Individual`/`Population` 结构只负责城市巡回；本项目把“基因=单号”改成带计数的生产订单，把“路长=haversine”改成“同步 PTP 时间 + 资源排程目标”。

### 5.2 解码

优先列表解码器反复扫描剩余基因中**每个单号的最早出现位置**，只执行其下一道工序当前可行且位置最靠前的单元：

- `S2P`（轴上料）仅当压机空闲且缓冲占用 < 2；
- `A2P`（装轴承 A）要求压机正持有该单元且处于 `WAIT_A`；
- `P2F`（压后入缓冲台）要求 A 压装计时完成且缓冲有空位；
- `G2F`、`F2P`、`B2P`、`P2O` 依次检查缓冲状态、压机占用和 B 压装完成时刻。

没有任何当前可行作业时，将时间推到最近的压机自动周期完成时刻。结果给出 42 条机器人作业、12 个自动压装周期与所有 KPI。

### 5.3 适应度与终止

`fit = makespan + 0.04 × T_travel`；种群 80，精英 4，锦标赛规模 3，交叉率 0.9，变异率 0.3（每个子代至多一次交换），140 代。评价器缓存相同染色体的解码结果。

### 5.4 运动时间

标准 DH：`A_i = Rz(θ_i) Tz(d_i) Tx(a_i) Rx(α_i)`；关节速度取 ABB 公开轴速度，加速度规格书未给出，故显式假设 `a_max = 1.6 (1/s) × v_max`。每个关节采用停—走、对称梯形/三角速度曲线，六轴同步 PTP 时间为各轴单轴最短时间的最大值。未建模加加速度、控制器前馈、look-ahead、通讯延迟与伺服整定。

## 6. 文献与上游代码

- **上游项目**：Lucas C. Casagrande, [`TSP-GA`](https://github.com/lccasagrande/TSP-GA)，MIT License；快照 `master` 的 git tree 为 `cd72ff44dd95f550384662d60364bdbb462d0262`，归档 SHA-256 为 `0D5E0D8F1EDDF394892158DE040FBEAB42D98FA5C78E56CB09995D2A6522F6B3`。原项目及许可证见 [`third_party/TSP-GA/`](third_party/TSP-GA/) 与 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
- **ABB 公开规格**：IRB 120 产品页与 `Product specification IRB 120, 3HAC035960-010 Rev. W (2023)`。仓库不复制该 PDF 正文，只引用数据、给出链接。
- **DH 几何**：ETH Zurich Robot Dynamics course, *Exercise 1a: Forward Kinematics of the ABB IRB 120*（练习解答给出链变换与几何尺寸）。
- 报告使用约 30 篇文献，全部为公开可查的期刊论文、专著、标准或制造商资料。

## 7. 许可证、引用与使用限制

本项目代码采用 MIT License；第三方部分保留原作者版权。建议引用格式：

> 本课程项目组. 基于遗传算法的 ABB IRB 120 工业机器人减速器轴系装配工作站路径规划与生产效能优化[EB/OL]. 2026. 本地 GitHub 仓库.

**限制**：这是课程概念模型。机器人工作范围、夹具细节、压装力/过盈配合、腕部力矩、惯量、节拍变异、故障与质量损失、安全防护均未做实机标定。任何生产部署前应使用 RobotStudio/真实控制器、工艺试压、危险源分析与现场测量进行验证。项目结果只说明在本模型内的相对改进，不构成对实际产线的绩效承诺。
