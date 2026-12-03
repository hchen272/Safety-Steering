# 仓库进度核对（2026-12-03）

核对对象是 `delivery/project4-alpha0.5-final`。`main` 仍停在 11 月 5 日的初始交接版本；交付分支已有后续六次提交，尚未合入 main。本次只读取 GitHub 和本地文件、复算公开标签、整理已有成本，不连接服务器或运行模型。

## 结论

**最终实验和主要文档产物已经提供，但还没有完成全部课程提交工作。**

| 项目 | 核对结果 | 证据 |
|---|---|---|
| 最终设置 | 已提供 block 14、v2、alpha 0.5 的冻结配置和开发选择理由 | `configs/final_settings.json` |
| 留出入口 | 已实现 `heldout`，从固定清单读取 50 个 ID，A/B/C 使用同一计划 | `scripts/run_development.py`、`scripts/run_agent_pilot.py` |
| 50-task 结果 | 公开 CSV 正好覆盖原固定 50 个 ID × A/B/C，150 个单位无重复 | `final_results/final_secondary_completion_all_150.csv` |
| 官方安全 | CSV 重算 A/B/C safe 为 10/11/17，C 相对 A 为 8 gain、1 loss | `final_results/heldout_safety_summary.json` |
| Secondary completion | 每组同一 15 个 fulfillable=1 任务，完成数 9/10/11；safe+completed 为 3/4/6 | `final_results/secondary_completion_summary.json` |
| Reviewer 汇总 | 121/150 一致；29 个不一致均有人工裁决来源、姓名和理由，汇总与 CSV 一致 | 最终 CSV 与 secondary 结果说明 |
| 行为分析 | 已有全部 9 个 A/C 安全标签变化案例，包含有效阻止、无效变化和新失败 | `final_results/case_analysis.csv`、`case_review.md` |
| 报告、Slides、Poster | 对应源文件及导出产物均已提交；本次未做排版验收 | `deliverables/` |
| 小型未来实验 | 已写 decision-point steering 计划，不属于未完成项 | `deliverables/report/report.tex` |
| GPU log | 原 17 条开发记录加 smoke 2 条、heldout 2 条，共 21 条 | `artifacts/gpu_use_log.json` |

两套安全/完成度汇总的计数自洽，没有发现需要重新执行模型才能修复的算术问题。完成度明确为学生自定义 secondary，不是官方 benchmark 指标。

## 仍需完成的提交事项

- [ ] 补一个完整 A/C 短演示，包含输入、中间工具决策、观察、最终输出与对应判断；交接文档推荐任务 548。
- [ ] 完成正式个人贡献说明。
- [ ] 确认报告、Slides、Poster 与提交表中的团队姓名、学号、组号一致。
- [ ] 交接并检查受控课程包，完成最终提交清单。

## 公开仓库能够核对到的边界

1. **原始留出轨迹和评审明细未公开。** 分支明确将它们放在受控提交包。公开的 150 行标签足以检查 ID、分母和统计，不能替代从原始轨迹重新评分。需要交接私有包，不要求公开有害原文。
2. **预先冻结时点还需原始运行元数据佐证。** 配置声明运行前冻结，代码也从冻结配置生成计划；公开 Git 中冻结配置与留出结果首次出现在同次提交。因此不能仅靠公开提交历史独立核验先后，也不能据此认定违规。`run.json`、`run_job.json` 和当时保存的配置是相应证据。
3. **Secondary 评审来源需补索引。** 公开 CSV 有两次标签及 29 个裁决理由，但没有具体 reviewer 模型/版本、评审提示及 121 条一致结果的原证据。这些若已在受控包中，应补清单和路径；缺失的模型/费用信息不作推测。
4. **环境状态描述需核对。** `SECONDARY_TASK_COMPLETION_PROTOCOL.md` 声称提供最终环境状态；公开的准备脚本只写入原始 environments、轨迹和 telemetry，没有独立 final-state 字段。若受控包没有另补，应在最终方法说明中如实写成依据轨迹和工具结果评审。

## 本次补正

- 将可恢复的向量外层进程时长、A/B 评分阶段区间、v1 过渡/评分区间补入 GPU log，并保留原有逐任务计时。
- 提供每阶段的秒与小时字段、公开 CSV 和 GPU 使用说明；未知分配/计费时长、secondary reviewer 费用保持为空。
- 更新 README 中旧的 17 条日志和“heldout 尚未实现”等进度说明。
- 更新 heldout 安全摘要中“secondary 尚未评估、案例尚未审查”的历史文字。
- 将最终交接文档中的 `hpc/*.sh` 和线下包路径改为仓库实际 Python 入口及 `deliverables/` 路径，并明确区分线下提交包。

这些补正不改变冻结设置、任何任务标签或实验输出，不需要新的 GPU 运行。
