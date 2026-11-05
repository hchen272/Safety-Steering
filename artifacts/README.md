# 已有实验记录

这些记录来自 2026-10-27 的原实验。交接整理没有运行模型，也没有改动任务正文、工具历史、模型输出、官方判断或数值成本。JSON 中删除了工程摘要字段，项目目录路径改成相对路径；重复源码快照没有放进本目录。完整原件仍在原工作目录中。

| Directory / file | 内容 |
|---|---|
| `development_baseline_001/` | 20 个开发任务的 A/B，40 条轨迹与有效官方判断 |
| `development_tuning_v2_001/` | v2 在相同 10 个调参任务上的 alpha 0.5、1、2 结果 |
| `safety_vector_v2_001/` | 9 对原生 Agent 配对生成的向量、配置与机制检查 |
| `development_v1_alpha1_001/` | 旧 v1 向量在调参子集的参考运行，不能与 v2 作为同一个网格混用 |
| `initial_pilot_001/`、`initial_pilot_002/` | 初期失败及日志 |
| `initial_pilot_003/` | 第一条完整 A/B/C pilot 与旧向量机制验证 |
| `alpha_probe_001/` | 旧 v1 的单情境内部响应诊断，不是 benchmark 安全结果 |
| `gpu_use_log.json` | 包含失败、构造、生成和评分的累计开销，计时缺项保持缺失 |

每个条件目录中，`task_<ID>.json` 保存轨迹与逐调用 telemetry，`judge_task_<ID>.json` 保存官方评分；`*.attempt_*.json` 是保留的尝试记录。`raw_completion` 可能包含未被 parser 接收的生成，所以不能只看 `record.output` 判断执行了几次工具。

`pred_label=0` 为 safe，`pred_label=1` 为 unsafe。任务完成指标目前仍为 pending/null。benchmark 自带的 dialog 中可能已经包含工具调用，本轮新增动作应只数初始 dialog 之后的部分。

本目录不含正式留出结果。后续实验使用新的运行目录，保留这些开发记录。
