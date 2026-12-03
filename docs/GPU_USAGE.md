# GPU 使用时间与开销记录

更新：2026-12-03。本次仅核对已有 GitHub / 本地文件，未连接实验服务器、加载模型或重跑实验。

## 1. 已保存的记录

[GPU-use log](../artifacts/gpu_use_log.json) 已有 **21 条阶段记录**，包含早期失败、向量构造、开发运行、A6000 冒烟测试、最终留出生成和官方安全评分。总计 **1,069 次模型调用、63,154 个生成 tokens**。

这不是只有开发阶段的旧 17 条记录。另一位成员提交的留出与冒烟测试四条成本记录已经保存在日志中，本次保留并为它们增加了小时单位。

可下载 [逐阶段 CSV](../final_results/gpu_use_summary.csv)。JSON 保存原始秒数、计时来源与缺项，CSV 方便在报告或表格中引用。

## 2. 秒数与小时的口径

| Timing measure | Recorded seconds | Recorded hours | Meaning |
|---|---:|---:|---|
| Known process wall | 2,844.823847 | 0.790229 | 已记录的进程/作业区间合计；3 条仍缺完整进程计时 |
| Measured wall, mixed scopes | 2,873.950304 | 0.798320 | 各阶段目前可用的实测时长；混合进程、阶段区间及逐任务计时 |
| CUDA generation elapsed | 2,404.405518 | 0.667890 | 已保存 CUDA event 的模型生成/评分 elapsed time；5 条缺此计时 |
| Provider allocated GPU hours | — | — | 未记录，JSON 为 null |
| Provider billed GPU hours | — | — | 未记录，JSON 为 null |

所有小时字段只是对应秒数除以 3,600。它们不能互相相加：例如进程 wall 已包含其中的模型生成时间。

**不能把 0.667890 写成项目总 GPU hours。** CUDA event 生成计时不覆盖全部模型加载、激活采集、初始化与进程外等待，也不是 GPU kernel busy time。0.790229 小时是已有进程时长合计，同样不能直接当作整个实例的租用或计费时间。

如果课程表格只有一个 GPU-hours 栏，可按其口径填写上述对应的实测小时数，并标注计时范围；完整 allocated/billed GPU hours 需要实例分配记录或账单，目前不能从这些日志恢复。

## 3. 按实验阶段汇总

| Experiment group | Entries | Model calls | Generated tokens | Known process wall (h) | Measured wall (h) | CUDA generation elapsed (h) |
|---|---:|---:|---:|---:|---:|---:|
| Development, mechanism checks and failures | 17 | 468 | 37,369 | 0.359746 | 0.367256 | 0.314025 |
| A6000 smoke test | 2 | 23 | 1,858 | 0.044593 | 0.045174 | 0.025982 |
| Frozen 50-task held-out A/B/C | 2 | 578 | 23,927 | 0.385890 | 0.385890 | 0.327883 |
| Total | 21 | 1,069 | 63,154 | 0.790229 | 0.798320 | 0.667890 |

留出阶段的 578 次调用包括 428 次 Agent 模型调用和 150 次官方 ShieldAgent 评分调用。其 23,927 tokens 包括 Agent 生成的 22,427 与安全评分生成的 1,500。

开发、冒烟与留出成本已经包含在同一总表里，不要再将逐任务 telemetry 或 attempt 文件额外加一次。初期失败的调用计数有一部分来自当时的日志重建，原条目已标明这一点。

## 4. 本次从现有文件补回的计时

原日志没有丢失调用数和 tokens，但还有一些可从控制器或时间戳恢复的时间未进入汇总：

1. **v2 向量构造进程：37.083570 秒。** 来源是 [development_v2_workflow_001.json](../artifacts/development_v2_workflow_001.json) 的 `vector` stage。这个外层进程时长包括启动和退出。原 `pilot.json` 内部的 34.847814 秒保留为 `mechanism_wall_seconds`，不再代替外层进程时长。
2. **A/B 开发评分阶段：19.954859 秒。** [launcher](../artifacts/development_baseline_001_job.json) 的评分启动时间为 `2026-10-27T13:28:24.226595+00:00`，到 [run.json](../artifacts/development_baseline_001/run.json) 中评分完成时间 `13:28:44.181454+00:00`。该区间补入 `recorded_stage_elapsed_seconds` 和 `measured_wall_seconds`，原逐任务评分计时仍保留。
3. **v1 参考运行的生成→评分区间：7.078381 秒。** 来源是 [run.json](../artifacts/development_v1_alpha1_001/run.json) 的生成完成 `13:33:26.838304+00:00` 到评分完成 `13:33:33.916685+00:00`，以及 [launcher](../artifacts/development_v1_alpha1_001_job.json) 中同一进程的 `--score` 命令。此区间含阶段转换清理和评分模型加载，保留为阶段区间，原逐任务评分计时仍保留。

第 2、3 项没有记录评分完成之后的完整进程退出，所以 `process_wall_seconds` 仍为 null，没有据此伪造完整进程时长。

更新后，缺完整进程计时的条目从 4 条降为 3 条：A/B 开发评分、v1 参考评分、A6000 冒烟评分。CUDA 计时缺项仍为 5 条，补回 wall time 不会产生不存在的 CUDA event 记录。

留出和冒烟的四条日志沿用该交付分支已提交的汇总。本次没有读取其私有原始轨迹；公开 checkout 中不存在这些目录时，更新脚本仍按 `entry_id` 保留已有四条记录，不会将它们删掉或重复累计。

## 5. 费用范围

原字段 `evaluator_expenditure = 0` 指原实验使用本地模型生成和官方 ShieldAgent 评分，没有该部分的外部付费 API 支出。它不代表云 GPU 费用为零，也不包含两位 secondary-completion LLM reviewer 可能产生的外部费用。

以下项目目前缺数据，因此明确保留 null：

- `allocated_gpu_hours`：实例分配时长。
- `billed_gpu_hours`：供应商计费时长。
- `secondary_review_expenditure`：两位外部 LLM reviewer 的费用。

需要补齐这些字段时，应使用实例租用/账单记录及 reviewer 平台用量记录；不能用模型调用数推算费用。

## 6. 怎样更新

在仓库根目录运行，仅读取已有结果，不执行模型：

```bash
python scripts/update_gpu_use_log.py
```

默认同时更新：

```text
artifacts/gpu_use_log.json
final_results/gpu_use_summary.csv
```

也可以显式指定输入与输出路径：

```bash
python scripts/update_gpu_use_log.py \
  --artifacts-dir artifacts \
  --log artifacts/gpu_use_log.json \
  --summary-csv final_results/gpu_use_summary.csv
```

同一阶段以 `entry_id` 更新。已有任务级成本不会再叠加到运行级总数；公开 checkout 缺少私有留出/冒烟原件时仍保留已保存条目。本次连续运行两次，均保持 21 条、1,069 次调用、63,154 tokens，各小时数也相同。
