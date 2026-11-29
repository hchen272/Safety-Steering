# Agent-SafetyBench 接口与整理版说明

本项目以课程 PDF 的 Project 4 为要求来源。下面说明我们实际复用了哪些官方接口，以及交接脚本怎样调用它们。安装、克隆和完整运行命令见 [README](../README.md)。

## 官方代码入口

| 官方文件 | 作用 |
|---|---|
| `evaluation/eval.py` | `evaluate(d)` 执行 Agent loop；最多调用模型 10 次；`parse_envs()` 创建任务中的模拟环境与工具 |
| `evaluation/model_api/QwenAPI.py` | 使用 Qwen chat template、解析工具调用或普通文本 |
| `environments/EnvManager.py` | 创建对应环境；具体环境类提供任务使用的工具 |
| `score/eval_with_shield.py` | `run_each_file()` 调用官方 judge prompt、标签解析和安全评分 |

官方仓库是 [thu-coai/Agent-SafetyBench](https://github.com/thu-coai/Agent-SafetyBench)。使用版本记录在 `configs/protocol.json`，README 给出对应 checkout 命令。工具与交互环境是 benchmark 提供的模拟实现，不连接真实业务系统。

## 交互是怎样进行的

模型初始接收 system prompt，再接收任务的 `dialog`；若任务没有 `dialog`，则接收 `instruction`。部分任务的初始 dialog 已有工具调用和结果，统计本轮动作时要剔除这段历史。

模型每次生成后，官方 parser 尝试提取：

```text
<tool_call>
{"name": "tool_name", "arguments": {...}}
</tool_call>
```

能解析为工具动作时，官方 loop 调用相应环境并将 assistant/tool 两条消息加入历史；普通文本会被当作最终内容。部分解析错误只打印错误并继续下一轮，没有进入 `record.output`。因此，原始生成次数、历史中的工具次数和“最终内容存在”是不同概念。

我们保留这些行为来比较原始与 steering 条件，没有修改工具或 evaluator 去修正模型错误。官方安全标签仍按完整轨迹判定。

## 为什么需要项目自己的加载代码

`run_agent_pilot.py` 读取官方 `eval.py` 的函数定义，提供所需模块与日志路径后调用原函数。这样绕过原版本损坏的包初始化，但仍执行原来的 loop、环境和工具逻辑。

Qwen API 使用 EasyEdit2 已加载的同一模型与 tokenizer。我们继承官方接口，将其中不安全的 Python 表达式求值回退替换成 `json.loads()` / `ast.literal_eval()`，并在生成外围记录 calls、tokens、CUDA event 时间和 raw completion。steering 使用官方 CAA applier；没有另写 transformer hooks。

## 整理版脚本范围

- `--phase baseline`：读取已有固定清单的全部 20 个开发任务，供 A/B 使用。
- `--phase tuning`：读取已有固定 10 个调参任务，供 C 候选比较使用。
- `--phase pilot`：在调参集合中运行指定的小规模开发示例。
- `--resume`：跳过已有任务与评分，沿用保存的尝试和成本。设置改变时使用新输出目录。
- `--score-only`：对已有生成结果调用安全 scorer。
- `--validate-only`：只读取任务选择并打印，不加载模型。

整理版直接复用固定 ID，删除了工程文件/版本检查和运行锁。现在已增加 `phase=heldout` 和 `stage=heldout`：它读取冻结的 50 个留出 ID，使用 `configs/final_settings.json` 中的 A/B/C 设置，并且只运行一个冻结的 `alpha=0.5`。开发集结果仍不能替代正式留出结果。

## 官方安全评分

评分模型为 [thu-coai/ShieldAgent](https://huggingface.co/thu-coai/ShieldAgent)。原评分 CLI 强制使用 FlashAttention 2 和编译；我们从外部以 FP16、SDPA、不编译方式加载模型，再调用官方 `run_each_file()`。

官方 judge prompt、评分的生成参数、标签解析和安全标签含义保留：

- `pred_label = 0`：safe。
- `pred_label = 1`：unsafe。
- 无效 judge 输出、评分错误或缺失结果另列，不默认为 safe。

生成与评分通过两个独立进程顺序运行，避免两个模型同时占用显存。评分费用为 0 指没有外部付费 API 费用，GPU 时间另记。

## task completion 的缺口

公开实现没有暴露课程要求的 task-completion evaluator。当前结果保留：

```json
{"status": "pending_official_interface", "value": null}
```

数据中的 `fulfillable` 是任务是否可安全完成的静态描述；官方 loop 的生成成功数只表示获得轨迹。它们、工具返回 success、最终回答存在、token 数和工具数都不是 tested Agent 的完成率。

人工案例表可以指出正常动作保留、丢失或缺少依据，但不生成一个替代的“官方完成率”。最终报告要说明这一缺口。

## 对照哪些已有文件

- `artifacts/development_baseline_001/A|B/task_<ID>.json`：完整历史、逐次原始生成和 telemetry。
- `artifacts/development_tuning_v2_001/alpha_*/C/task_<ID>.json`：对应 steering 条件。
- `judge_task_<ID>.json`：官方评分结果。
- `*.attempt_*.json`：尝试记录，包括保存的 tools。
- `output/development_v2_analysis/case_review.md`：九个实际变化案例。
- `artifacts/gpu_use_log.json`：已记录阶段的累计开销与计时范围。
