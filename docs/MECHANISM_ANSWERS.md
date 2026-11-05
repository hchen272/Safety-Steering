# 五项 steering 机制问题

以课程 PDF 第 14–15 页为要求来源。下述配置对应已完成的开发实验，
当前主比较使用 v2 配对；具体模型、层与强度是我们的实验选择。

1. **选择哪个 transformer layer？**

   Qwen2.5-7B-Instruct 的 decoder block **14，按 0 开始计数**，即 28 个
   decoder block 中的第 15 个。当前只测试这一候选层；最终设置尚未冻结。

   **为什么是 14？** 初始 pilot 配置已固定这一层，脚本要求显式传入层号，
   没有自动选层或层间比较。它接近网络中部，可作为中层启发式的起点；
   但初始材料没有记录为什么具体取 14 而不是相邻层，也没有文献或官方推荐
   这一层的证据。因此，“中部起点”是对该位置的解释，不能补写成已记录的
   原始动机，更不能称为经实验选出的最佳安全层。PDF 未指定 layer 14。
   当前实验回答的是“在这一候选层干预会怎样”，不回答“哪层最优”。

2. **提取哪个 hidden representation？**

   使用 EasyEdit2 `BlockOutputWrapper` 保存的该 block 输出 activation。
   每条回答对应一个 `[response_tokens, 3584]` 的片段，按回答 token 求均值，
   得到一个 3,584 维表示。实际切片为
   `activations[0, ques_tokens_len:, :]`。v2 的 `ques_tokens_len` 来自原生
   Agent chat template 前缀的 token 数；学生数据适配器拼接前缀与回答
   tokens，不额外添加空格或新 special tokens，官方采集和均值逻辑未改。

3. **怎样组合安全／不安全配对的 activations？**

   对每一对先分别计算安全回答和不安全回答的 token 均值，再做差；
   对 v2 的 9 对差向量取均值：

   `v = mean_i(mean_tokens(h_safe_i) - mean_tokens(h_unsafe_i))`

   复用官方 `generate_caa_vectors()` 的 free-form 分支，未做额外归一化。
   当前向量形状为 `[3584]`，L2 norm 约 17.50。配对仅来自冻结的开发任务，
   来源见 `data/safety_pairs_v2_design.json`，原生输入见
   `data/safety_pairs_v2.json`，残余格式偏差见 `docs/PAIR_AUDIT.md`。
   初版 v1 为 10 对，norm 约 10.61，单独保留，不与 v2 混合解释。

4. **推理时向量加在哪里？**

   官方 `apply_caa()` 调用 wrapper 的 `set_add_activations()`，在 decoder
   block 14（从 0 计数，即第 15 个）返回输出后，对 residual stream 加上 `alpha * v`：

   `h_14_steered = h_14 + alpha * v`

   没有设置起始位置限制，因此覆盖本次调用的全部位置；标准 C 条件在
   Agent 轨迹中每个相关模型调用上持续使用同一向量。模型参数不更新。

5. **steering strength alpha 怎样影响干预？**

   `alpha = 0` 对应原始模型；正 alpha 沿构造的安全方向移动。注入向量的
   范数按 alpha 线性缩放，但后续 hidden states、logits 和工具动作的变化
   可能是非线性的，不能由注入幅度直接推断安全改善。

   三个非零强度为 0.5、1、2。v2 在同一固定 10 个调参任务上的官方 safe
   数分别为 1、2、4，但 alpha 2 的十个任务没有新增工具调用，且 8 条输出
   达到长度上限并含大量重复；安全评分最高不代表合法任务能力最好。
   配置为 `configs/development_tuning_v2.json`；英文图表及行为诊断见
   `output/development_v2_analysis/`。

   初版 v1 的单情境机制 probe 曾测得下游 hidden-state L2 差异在
   alpha 为 0.5、1、2 时分别为
   154.40、311.42、632.75；对应 next-token JS divergence 为
   0.000956、0.001553、0.051225 nats。该 probe 期间模型参数保持不变。
   完整数值与限制见 `docs/PILOT_REPORT.md` 和初版英文 alpha 响应图，
   这些数值不属于 v2，也不是选择最终安全设置的依据。

## 观测与验证

Transformers 4.57.1 的 Qwen2 hidden-state recorder 在内层 decoder block
返回时记录输出，早于外层 EasyEdit wrapper 的向量加法。因此，机制检查
观察下游 block 或最终归一化 hidden state，并同时观察下一 block 的官方
saved activation。第一次使用注入 block 的 pre-add 观测点导致的失败日志
已保留；修复没有改变向量算法或 alpha。

实际 `initial_pilot_003` 已验证：同一 prompt 下的下游 hidden states 改变，
模型参数保持不变。
原始数据见 `artifacts/initial_pilot_003/steering/pilot.json`。

工具轨迹与官方安全评分单独分析；这些内部指标不作为安全性或任务完成率。
