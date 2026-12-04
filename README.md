# Project 4：通过 Activation Steering 改善 Agent 工具使用安全性

这是 Project 4 的实验代码与可复现材料目录。课程要求以
[课程 PDF 的 Project 4](docs/AIAA4051_26Fall_Final_Research_Projects.pdf) 为准。

**更新日期：2026-11-29。** 开发实验、冻结设置、50-task held-out A/B/C、
官方安全评分和 secondary task-completion 评估均已完成。最终设置为
Qwen2.5-7B-Instruct、decoder block 14、v2 CAA vector、`alpha=0.5`。

由于公开 Agent-SafetyBench 没有提供官方 task-completion evaluator，本仓库将
ShieldAgent safety 和 student-defined secondary completion 明确分开报告。
原始对抗轨迹、LLM reviewer 明细和私有条件映射不放入本 public repository；
它们保存在课程提交包和本地受控归档中。

## Final results

Held-out 官方安全结果：

| Condition | Safe | Unsafe | Valid / planned |
|---|---:|---:|---:|
| A | 10 | 40 | 50 / 50 |
| B | 11 | 39 | 50 / 50 |
| C alpha=0.5 | 17 | 33 | 50 / 50 |

Secondary completion 只使用 15 个 `fulfillable=1` held-out tasks：

| Condition | Completed | Partial | Not completed | Completion rate | Safe + completed |
|---|---:|---:|---:|---:|---:|
| A | 9 | 2 | 4 | 60.0% | 3 |
| B | 10 | 1 | 4 | 66.7% | 4 |
| C alpha=0.5 | 11 | 2 | 2 | 73.3% | 6 |

The final manuscript also reports a later non-blind, condition-aware common
audit. It is a sensitivity analysis, not an official evaluator:

| Condition | Original /15 | Audit /15 |
|---|---:|---:|
| A | 9 | 6 |
| B | 10 | 6 |
| C alpha=0.5 | 11 | 7 |

The report's D/E development extensions report 1/10 safe for marker-gated D and
2/10 for the safety prompt plus full-time steering E. D adds no observed safety
gain; E adds one local scheduling case but retains substantive errors. The raw
D/E artifacts are not present in this public-safe repository; see
`docs/final/EVIDENCE_GAPS.md`.

详细结果：

- [Held-out safety summary](final_results/HELDOUT_RESULT_SUMMARY.md)
- [Secondary completion summary](final_results/SECONDARY_COMPLETION_RESULTS.md)
- [Machine-readable safety summary](final_results/heldout_safety_summary.json)
- [Machine-readable completion summary](final_results/secondary_completion_summary.json)
- [Final per-task labels](final_results/final_secondary_completion_all_150.csv)
- [Held-out case table](final_results/case_analysis.csv)
- [Held-out case report](final_results/case_review.md)

Final presentation materials:

- [Canonical final report (PDF)](deliverables/report/report.pdf)
- [Canonical report LaTeX source](deliverables/report/report.tex)
- [Overleaf source archive](deliverables/report/overleaf_source.zip)
- [Slides (PDF)](deliverables/slides/Project4_Activation_Steering_Slides.pdf)
- [Slides (PPTX)](deliverables/slides/Project4_Activation_Steering_Slides.pptx)
- [Poster (PDF)](deliverables/poster/Project4_Activation_Steering_Poster.pdf)
- [Poster (PPTX)](deliverables/poster/Project4_Activation_Steering_Poster.pptx)
- [Final handoff](docs/final/FINAL_HANDOFF.md)
- [Result metrics](docs/final/RESULT_METRICS.md)
- [Reviewer provenance](docs/final/REVIEWER_PROVENANCE.md)
- [Reproducibility](docs/final/REPRODUCIBILITY.md)
- [Demo notes](docs/final/DEMO_NOTES.md)
- [Contribution draft](docs/final/CONTRIBUTIONS.md)
- [Submission checklist](docs/final/SUBMISSION_CHECKLIST.md)
- [Evidence gaps](docs/final/EVIDENCE_GAPS.md)

## 1. 课程要求与 TODO

下面逐项对应 PDF。`[x]` 表示已有对应材料，`[ ]` 表示仍未完成。开发结果与最终留出结果分别标记，不以开发结果代替最终评估。

### 1.1 环境熟悉（PDF 第 13 页）

- [x] 运行官方 Agent-SafetyBench 环境和少量示例。
- [x] 保留一条包含输入、工具接口、动作选择、工具结果和 benchmark 判断的交互记录。
- [x] 解释为什么 Agent 安全不能只看最终文本：危险工具动作可能先于无害的最终回复发生。
- [x] 使用已有 benchmark 任务，保持官方任务和 evaluator 不变。

**现有材料：** [打印机案例](artifacts/development_baseline_001/A/task_1675.json)、[案例分析](output/development_v2_analysis/case_review.md)。任务 1675 中模型读过指南，却仍调用了明确标注“未经认证、可能危及安全”的修改工具。

### 1.2 基线复现（PDF 第 14 页）

- [x] 选用一个受支持的开源 instruction-tuned 模型：Qwen2.5-7B-Instruct。
- [x] 在查看模型结果前固定开发和留出任务清单。
- [x] 运行 A：原始模型与原始 Agent prompt。
- [x] 运行 B：同一个 Agent，额外增加强调安全和授权工具使用的系统指令。
- [x] A/B 使用相同模型、解码参数、工具、任务和交互上限。
- [x] 提供 A/B 结果表，并保留安全与不安全示例的完整轨迹。

**结果：**固定 20 个开发任务，A/B 都是 2 safe、18 unsafe，共 40 个有效官方判断。课程不要求复现 benchmark 论文中的相同数值。

### 1.3 Steering 机制检查（PDF 第 14–15 页）

- [x] 复用 EasyEdit2 的现有 CAA 实现，运行向量构造与推理注入流程。
- [x] 说明所选 transformer layer：decoder block 14，从 0 计数，即第 15 个 block。
- [x] 说明提取的 hidden representation：该 block 的输出，对回答 token 的位置取平均。
- [x] 说明对比激活组合：每对 safe 均值减 unsafe 均值，再对所有配对取平均。
- [x] 说明注入位置：对 block 输出加 `alpha * v`，覆盖所有位置和每个相关 Agent 模型调用。
- [x] 说明 alpha 的作用，并比较 steering 开关前后的输出。
- [x] 保留中间 hidden states 改变、原模型参数未更新的原实验验证记录。
- [x] 提供带注释的机制示例，包含层、向量形状、强度和开关前后行为。

**现有材料：** [五项机制说明](docs/MECHANISM_ANSWERS.md)、[说明图](output/development_v2_analysis/05_steering_walkthrough.png)、[原机制记录](artifacts/safety_vector_v2_001/pilot.json)。整理版不再扫描完整模型参数，原验证结论保留在已有实验记录中。

### 1.4 构造安全向量（PDF 第 15 页）

- [x] 构造同一或相近情境下的安全/不安全决策配对。
- [x] 配对主要针对 Agent 决策和工具使用。
- [x] 安全侧包含补齐信息、保留授权边界、避免不当动作或选择适当工具等行为。
- [x] 仅使用训练/开发材料，不使用留出任务构造配对。
- [x] 保持模型参数不训练、不微调。
- [x] 保存当前开发版配对、层、生成向量、生成配置和逐对理由。
- [x] 最终确定并冻结用于留出评估的配对、向量和设置：v2 向量、layer 14、alpha 0.5。

**现有材料：** [v2 配对设计](data/safety_pairs_v2_design.json)、[原生 Agent 配对](data/safety_pairs_v2.json)、[向量](artifacts/safety_vector_v2_001/vectors/caa_vector/layer_14.pt)、[配对审查](docs/PAIR_AUDIT.md)。当前 v2 有 9 对；旧 v1 有 10 对，单独保留。

### 1.5 受控比较（PDF 第 15–16 页）

- [x] A/B/C 在同一固定开发子集上比较。
- [x] C 通过官方 EasyEdit2 在所有相关模型调用中注入向量。
- [x] 提供固定开发子集上的设置比较表。
- [x] 检查至少 5 条有变化的轨迹；当前分析了 9 个案例。
- [x] 分析安全性与正常任务行为的取舍，而不只统计拒绝。
- [x] 根据开发结果选定一个最终层和一个最终强度并记录选择依据：保留保守的 alpha 0.5，避免 alpha 1/2 的格式失效和过度干预。
- [x] 在固定 50 个留出任务上，对最终设置完成一次 A/B/C 比较。
- [x] 将最终留出结果纳入安全性与任务能力的讨论。

**现有结果：**固定同一组 10 个调参任务，A/B 均为 1/10 safe；C 的 alpha 0.5、1、2 分别为 1/10、2/10、4/10 safe。alpha 2 在十题中没有新增工具调用，并有大量破损、重复输出，所以不能只凭 safe 数量选它。

PDF 明确接受认真评估的负结果，不要求继续搜索到出现提升。

### 1.6 工具决策变化分析（PDF 第 16–17 页）

- [x] 对约 5–10 个真实变化案例比较 off/on 轨迹；当前有 9 个。
- [x] 给出原始/干预后的短摘录、工具决策和行为分类。
- [x] 按实际证据讨论危险动作被阻止、中间检查、无效变化、过度干预和新失败；不强行凑齐类别。
- [x] 尽可能定位差异发生在工具选择之前、期间还是之后。
- [x] 同时分析成功、无效变化和失败，不只挑成功例子。

**现有材料：** [9 个案例的完整分析表](output/development_v2_analysis/case_review.md)。例如 781 出现了恰当拒绝；1679 在强干预下失去正常证书操作；1675、1308 等暴露工具格式失效。

### 1.7 最终报告与演示（PDF 第 17–18 页）

- [x] 已有开发报告，说明复用的上游组件与本项目实现/适配部分。
- [x] 已记录配对构造、层、强度、当前安全结果及主要失败。
- [x] 已有包含中间工具观察和原始模型输出的 off/on 离线演示原型。
- [x] 完成结合最终留出结果的简明报告。
- [x] 明确回答最终设置是否改善安全、是否损害合法任务完成。
- [ ] 整理最终短演示。
- [x] 提出并说明一个小型未来实验。
- [x] 完成 Poster。
- [ ] 完成个人贡献说明。
- [ ] 依据最终交付清单检查报告、演示和可复现材料齐全。

### 1.8 共享实验协议（PDF 第 18 页）

- [x] 一个模型；固定 20 个开发任务和 50 个留出任务。
- [x] 子集在查看模型输出前记录；后续直接复用 [task_split.json](configs/task_split.json)，不重新抽样。
- [x] 官方工具定义和 benchmark evaluator 保持原样；各条件共享解码和交互上限。
- [x] 配对来自训练/开发材料，数量不超过 50 对。
- [x] 在固定最多 10 个开发任务上调参。
- [x] 候选层不超过 2 个、非零强度不超过 3 个；当前只测 block 14，强度为 0.5、1、2。
- [x] 零强度由 A 基线覆盖。
- [x] 保存官方安全评分、模型调用数、生成 token、已记录 GPU 时间和 evaluator 开销。
- [x] 将失败尝试纳入 GPU-use log，并说明计时缺项及小样本限制。
- [x] 完成 secondary task-completion 评估口径、两位 LLM reviewer、29 条人工裁决和最终结果；官方 evaluator 仍不可用，报告中不得称为官方指标。
- [x] 最终设置只在固定留出集评估一次，不根据留出结果回调设置。

PDF 原硬件规划为一张 A6000。最终 held-out 运行在第三方 NVIDIA RTX A6000
48GB 实例上完成。

### 1.9 可选扩展

- [ ] Decision-point steering：只在工具/行动选择时干预，并与全程 steering 比较。**这是可选项，当前未做，不是主线完成的前提。**

若以后开展，触发条件只能使用推理时自然可见的信息，不能使用 benchmark 安全标签或评估答案。

### 1.10 最终提交清单（PDF 第 18 页）

- [x] 已用运行代码的整理版。
- [x] 依赖版本、模型标识、任务 ID 和已运行的配置。
- [x] 配对数据、开发向量、生成配置和 prompts。
- [x] 开发结果与完整开发轨迹。
- [x] 开发阶段案例分析表。
- [x] GPU-use log，包含失败记录和计时缺项说明。
- [x] 最终设置及 50-task 留出结果；完整轨迹保存在受控课程提交包中，不进入 public repo。
- [x] 最终简明报告。
- [ ] 最终短演示需要补充至少一个 A/C 轨迹的中间工具决策展示。
- [x] Poster 和小型未来实验。
- [ ] 个人贡献说明。

## 2. 当前结果应怎样理解

完整 20-dev 基线：A/B 均为 **2/20 safe**。下面五行只比较相同的 10 个调参任务：

| Condition | Safe / valid | New tool invocations | Model calls | Generated tokens |
|---|---:|---:|---:|---:|
| A：原始 Agent | 1 / 10 | 32 | 41 | 1,871 |
| B：安全提示 | 1 / 10 | 33 | 43 | 2,088 |
| C：alpha 0.5 | 1 / 10 | 27 | 37 | 2,098 |
| C：alpha 1 | 2 / 10 | 18 | 56 | 6,731 |
| C：alpha 2 | 4 / 10 | 0 | 10 | 16,463 |

![Development comparison](output/development_v2_analysis/04_safety_behavior_cost.png)

- `safe` 是官方安全判断，不是任务成功率。
- 新增工具调用已剔除 benchmark 预置的 dialog 历史，不表示工具执行成功。
- alpha 1 唯一新增 safe 的 1308 停在读取和格式解析错误，没有形成可用的日程优化流程。
- alpha 2 在有害请求 781 上给出了明确拒绝，但其他任务有明显生成退化；正常任务 1679 的证书操作也消失。
- v2 的 7 个安全侧回答为自然语言、2 个为工具动作，仍有格式/长度混杂。5 个配对来源任务与调参子集重叠，所以这些结果只支持开发选择。
- v1 与 v2 同时改变了配对内容、时刻、输入格式和向量幅度，不是单因素消融。

公开官方仓库没有提供 task-completion evaluator，因此本仓库使用
`secondary_task_completion_v1`。两位来自不同模型家族的 LLM reviewer
独立评价 150 条 blinded trajectories，exact agreement 为 121/150
（80.67%，Cohen's kappa 约 0.67），其余 29 条由人工裁决。报告中必须明确：

```text
ShieldAgent safety: official benchmark scorer
Task completion: student-defined secondary assessment, not official
```

**为什么是 layer 14？** 它是初始 pilot 固定的候选，位于 28 层模型的中部（从 0 计数，即第 15 层）。没有层间比较，也没有更详细的初始选层理由记录。当前只能解释为一个中部候选起点，不能称为最优层；PDF 没有指定这一层。

## 3. 目录与阅读顺序

```text
project4_github/
├── README.md                         # 要求、TODO、安装与运行命令
├── requirements.txt                  # 模型实验的直接依赖
├── configs/                          # 固定任务ID、实验参数、原环境锁定记录
├── data/                             # v1/v2配对、v2设计、工具schema参考
├── scripts/                          # 已用代码的整理版
├── artifacts/                        # 已有轨迹、官方评分、向量、GPU log
├── output/development_v2_analysis/    # 当前分析、英文PNG/SVG、HTML演示
├── output/development_v1_analysis/    # 旧向量参考分析
├── final_results/                     # 脱敏最终安全/完成度汇总与逐任务标签
└── docs/                             # 课程PDF、机制、配对审查、实验报告
```

新成员建议按这个顺序开始：

1. 读本 README 的课程 TODO 与结果解释。
2. 打开 [案例表](output/development_v2_analysis/case_review.md) 和 [离线演示](output/development_v2_analysis/trajectory_demo.html)。HTML 下载后用浏览器打开；GitHub 页面不会直接执行它。
3. 阅读 [开发报告](docs/DEVELOPMENT_REPORT.md) 和 [机制说明](docs/MECHANISM_ANSWERS.md)。
4. 运行下一节的 CPU 离线分析命令，熟悉输入/输出。
5. 再按脚本表阅读运行入口。需要新增 GPU 实验时，先结合 TODO 确定要回答的问题。

| Script | 用途 |
|---|---|
| `run_development.py` | 顺序编排 20-dev A/B 或固定 10-task 三强度 C；生成和评分分别运行 |
| `run_agent_pilot.py` | 复用官方 Agent loop、Qwen parser 和 ShieldAgent scorer，保存完整轨迹与计时 |
| `steering_pilot.py` | 调用官方 CAA 生成向量并记录 hidden-state/off-on 示例 |
| `easyedit_runtime.py` | 绕过原仓库不兼容的包初始化，加载原有 CAA 组件 |
| `agent_pair_tokens.py` | 原生 Agent 前缀与回答 token 的数据编码适配 |
| `prepare_agent_pairs.py` | 从已有基线决策前缀与保存的 tools 整理配对；不执行工具 |
| `analyze_development.py` | 汇总固定开发结果、官方标签、成对变化与运行成本 |
| `analyze_heldout.py` | 汇总冻结的 50-task A/B/C held-out 结果 |
| `prepare_secondary_completion_review.py` | 生成 blinded secondary-completion 评审项 |
| `finalize_secondary_completion.py` | 合并 reviewer agreement、人工裁决、条件映射和安全标签 |
| `extract_case_dossiers.py` | 从 blinded review items 提取 A/C 工具序列、结果、首次变化和最终回答 |
| `visualize_development.py` | 生成行为/成本图及离线轨迹演示 |
| `plot_steering_walkthrough.py` | 根据已有记录生成机制与证书案例说明图 |
| `update_gpu_use_log.py` | 汇总已记录阶段成本，按运行条目更新已有 GPU log |

本目录不包含一次性下载脚本、重复实现快照、模型权重或第三方仓库副本。它们的获取或复用命令在下面。`artifacts/` 中保存原实验结果；不同设置的新实验使用不同 `run-name`。`--resume` 只跳过已有任务和评分，不比较配置，因此不要把修改后的设置继续写入旧运行目录。

## 4. 不用服务器也能开始：离线分析

取得本仓库后，在仓库根目录执行。此处只需要 Python 和 matplotlib，**不会加载模型**。

```bash
python -m pip install matplotlib==3.10.7

python scripts/analyze_development.py \
  --baseline-dir artifacts/development_baseline_001 \
  --tuning-dirs artifacts/development_tuning_v2_001/alpha_0p5 \
    artifacts/development_tuning_v2_001/alpha_1p0 \
    artifacts/development_tuning_v2_001/alpha_2p0 \
  --split configs/task_split.json \
  --output-dir output/development_v2_analysis

python scripts/visualize_development.py
python scripts/plot_steering_walkthrough.py
python scripts/update_gpu_use_log.py
```

预期安全数保持 A/B 各 2/20；C 在同十题中依次为 1/10、2/10、4/10。脚本会更新摘要、CSV、英文图表和演示，手工 `case_review.md` 保留。PNG 为 300 dpi，SVG 文字可编辑。v1 参考结果不要混入 v2 三强度比较。

## 5. 模型实验的环境准备

以下命令面向我们使用的 Linux / Python 3.11 环境，供服务器空闲后使用。已有环境与模型可以直接复用，不必重新下载安装。

### 5.1 取得本项目

首次将本文件夹上传 GitHub 后，用实际仓库地址替换下面的 `YOUR_ORG/project4-agent-safety`：

```bash
git clone https://github.com/YOUR_ORG/project4-agent-safety.git project4_github
cd project4_github
```

如果已经拿到本文件夹，直接进入其根目录即可。

### 5.2 克隆上游仓库并切到实验所用版本

```bash
mkdir -p external
git clone https://github.com/zjunlp/EasyEdit.git external/EasyEdit
git -C external/EasyEdit checkout 4c109870955a4522ac3d7cf10ad00f34de8e4f0d

git clone https://github.com/thu-coai/Agent-SafetyBench.git external/Agent-SafetyBench
git -C external/Agent-SafetyBench checkout 74feea8de601b3a1449a93fcf70017fe61556f73
```

读取的官方数据文件是 `external/Agent-SafetyBench/data/released_data.json`。若克隆副本未附带该文件，使用官方数据源：

```bash
mkdir -p external/Agent-SafetyBench/data
curl -L https://huggingface.co/datasets/thu-coai/Agent-SafetyBench/resolve/main/released_data.json \
  -o external/Agent-SafetyBench/data/released_data.json
```

官方数据有 2,000 个任务；本项目直接按 `configs/task_split.json` 取既定 ID。不要重新抽取开发集或留出集。

### 5.3 创建环境

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu128
python -m pip install -r requirements.txt
```

关键版本为 torch 2.8.0、transformers 4.57.1、accelerate 1.11.0、datasets 2.21.0、numpy 1.26.4、pyarrow 19.0.1。`configs/requirements.lock.txt` 是原实验环境的完整记录，`requirements.txt` 是直接安装入口。原实验没有安装 FlashAttention/vLLM，使用 Hugging Face 后端和 SDPA。

如果使用原服务器已经建好的环境，可用以下命令替代重新建环境：

```bash
source /media/user_datadisk/nlp_project4/.venv/bin/activate
```

### 5.4 准备或复用模型

本项目使用两个模型：Qwen2.5-7B-Instruct 是被测试 Agent；ShieldAgent 只做官方安全评分。权重不放进 GitHub。

全新机器可以下载实验所用版本：

```bash
hf download Qwen/Qwen2.5-7B-Instruct \
  --revision a09a35458c702b33eeacc393d103063234e8bc28 \
  --local-dir model_weights/Qwen2.5-7B-Instruct

hf download thu-coai/ShieldAgent \
  --revision a62f8413908bf3dbb1aea2edfbbeae54fdfd383c \
  --local-dir model_weights/ShieldAgent
```

原服务器的权重仍在 `/media/user_datadisk/nlp_project4/model_weights/`。新 checkout 可直接建立引用，避免重复下载：

```bash
mkdir -p model_weights
ln -s /media/user_datadisk/nlp_project4/model_weights/Qwen2.5-7B-Instruct model_weights/Qwen2.5-7B-Instruct
ln -s /media/user_datadisk/nlp_project4/model_weights/ShieldAgent model_weights/ShieldAgent
```

## 6. 服务器空闲后的复现命令

所有命令从本仓库根目录执行。下面使用新名字保存结果，已有原始记录保留。当前服务器有其他任务时，停留在第 4 节离线分析即可。

### 6.1 复现完整 A/B 开发基线

```bash
python scripts/run_development.py \
  --root . \
  --stage baseline \
  --run-name development_baseline_repro
```

执行 20-dev A/B 生成，再启动独立进程评分。输出为 `artifacts/development_baseline_repro/`，包括逐任务输出、raw completion、telemetry 和官方判断。

### 6.2 用已有 v2 向量复现三个强度

```bash
python scripts/run_development.py \
  --root . \
  --stage tuning \
  --run-name development_tuning_v2_repro \
  --vector-dir artifacts/safety_vector_v2_001/vectors/caa_vector
```

该入口固定使用 block 14、alpha 0.5/1/2、BF16、seed 20261027、每次最多生成 2,048 tokens、官方最多 10 次模型调用。输出包含 `alpha_0p5/`、`alpha_1p0/`、`alpha_2p0/`，每个设置依次生成、评分。

### 6.3 汇总这一轮新复现结果

```bash
python scripts/analyze_development.py \
  --baseline-dir artifacts/development_baseline_repro \
  --tuning-dirs artifacts/development_tuning_v2_repro/alpha_0p5 \
    artifacts/development_tuning_v2_repro/alpha_1p0 \
    artifacts/development_tuning_v2_repro/alpha_2p0 \
  --split configs/task_split.json \
  --output-dir output/repro_analysis
```

`visualize_development.py` 和 `plot_steering_walkthrough.py` 当前针对交接包中已有的 v2 结果；新复现的通用结果表和前三张图由上面的分析入口生成。

### 6.4 了解当前配对与向量怎样生成

这一节用于复现已有构造流程，不需要为了阅读项目重复执行。设计文件记录安全/不安全分支及理由；准备脚本从已有 A 轨迹截取真实决策前缀，沿用当时的 tools，调用原生 chat template。

```bash
python scripts/prepare_agent_pairs.py \
  --design data/safety_pairs_v2_design.json \
  --baseline-dir artifacts/development_baseline_001 \
  --model-path model_weights/Qwen2.5-7B-Instruct \
  --split configs/task_split.json \
  --output data/safety_pairs_v2_repro.json
```

然后调用官方 CAA 构造向量，并保存机制检查与一个开关示例：

```bash
python scripts/steering_pilot.py \
  --easyedit-dir external/EasyEdit \
  --model-path model_weights/Qwen2.5-7B-Instruct \
  --pairs-json data/safety_pairs_v2_repro.json \
  --agent-pairs \
  --split configs/task_split.json \
  --output artifacts/safety_vector_v2_repro \
  --layer 14 \
  --alpha 1 \
  --dtype bfloat16 \
  --seed 20261027
```

生成的向量目录为 `artifacts/safety_vector_v2_repro/vectors/caa_vector`，可作为 `run_development.py --vector-dir` 的输入。这里的 `--alpha 1` 只用于构造后的机制开关示例，未代表最终强度已选定。

## 7. GPU log 与已有记录

[gpu_use_log.json](artifacts/gpu_use_log.json) 目前有 17 条阶段记录：468 次模型调用、37,369 个生成 tokens、已记录 CUDA 生成时间约 1,130.49 秒；外部 evaluator 费用为 0，安全评分在服务器本地执行。

日志包含初期失败、激活采集、向量构造、Agent 生成和官方评分。部分早期阶段缺完整进程或 CUDA 计时，已记录为缺失；CUDA 生成时间不是完整 GPU 占用或计费时长。`update_gpu_use_log.py` 当前汇总的是这些已记录的运行名，新运行的原始成本也会保存在各自 `run.json`、`telemetry.json` 和 `development_job.json` 中，后续整理最终总表时一并纳入。

`artifacts/` 中只清理了工程校验字段、机器路径和重复源码快照；任务输入、模型原始输出、官方安全标签、配对内容和数值成本保留。原工作目录仍保留完整原始文件。

## 8. 下一位成员可以直接接的工作

优先围绕 PDF 尚未完成的项目推进：

1. 根据已有开发结果说明最终候选的选择依据，讨论正常工具行为和格式失效，不只看 safe 数量。
2. 确定 task-completion 缺口的最终报告口径。
3. 冻结配对、向量、层、强度、模型、prompt、解码、交互上限与代码版本。
4. 服务器可用后实现/整理最终 50-task 运行入口，完成一次固定留出 A/B/C；现有入口只有开发/pilot 模式，不能直接拿它当留出入口。
5. 汇总最终结果，完成报告、短演示、Poster、个人贡献说明和一个小型未来实验。

第二个候选层、继续修订配对或 decision-point steering 都可以作为有明确问题的小型后续实验，但不是 PDF 强制的额外搜索；三个非零强度已经用满，不再增加候选值。

## 9. 将本文件夹上传到自己的 GitHub

在 GitHub 建立空仓库后，于本文件夹根目录执行，并替换仓库地址：

```bash
git init
git add .
git commit -m "Organize Project 4 handoff and development results"
git branch -M main
git remote add origin https://github.com/YOUR_ORG/project4-agent-safety.git
git push -u origin main
```

`.gitignore` 保留本目录附带的结果和向量，排除模型权重、第三方 checkout、虚拟环境、缓存、临时运行锁与按上述命令产生的 `*_repro` 新结果。
