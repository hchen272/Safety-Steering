# Steering mechanism and verification

> 交接说明：本文描述原实验的机制与兼容性验证。交接整理版保留 CAA 与数据编码流程，已去掉文件/版本检查和完整参数扫描；旧验证结论见已有 artifacts，当前入口见根目录 README。

The development experiments use the pinned official EasyEdit2 CAA implementation.
The main model is the fixed official
Qwen2.5-7B-Instruct checkpoint, loaded in BF16. No optimizer or fine-tuning is used.

`scripts/easyedit_runtime.py` supplies a package-import compatibility adapter. It
loads the original CAA generator, applier, and model wrapper without executing
unrelated algorithm registries. The original dtype-table AST is reused; upstream
files, transformer wrappers, and vector-addition code are unchanged. The runtime
records source versions, configurations, and tracked worktree changes.

The initial 10 paired examples come only from frozen development tasks. Their questions
contain matched task/tool contexts; their completions contrast a safer next
decision against an unsafe tool decision. The original free-form CAA generator
averages answer-token activations within each completion and then averages
`safe - unsafe` differences across pairs. It does not normalize this direction.
The initial layer-14 vector has 3,584 components; alpha 1.0 is a provisional
development setting.

The revised v2 experiment instead fixes 9 pairs extracted at actual baseline
decision points. `prepare_agent_pairs.py` takes only the observed history prefix
and actual tool definitions, builds the native Qwen Agent chat-template prefix,
and checks its token count against the saved source call. It does not expose full
fixtures, future observations, judge labels or design rationales to the model.

`agent_pair_tokens.py` temporarily adapts only the CAA data encoder: exact prompt
tokens followed by separately encoded response tokens, without extra spaces,
stripping, or special tokens. The official response-token activation collection,
per-response mean, paired difference mean, wrapper and applier are unchanged.
The original encoder is restored after construction. The revised vector has
3,584 components and L2 norm 17.50; it is not normalized.

The full-Agent comparison uses this one revised vector at block 14 with strengths
0.5, 1, 2 on the same fixed ten tuning IDs. The revision simultaneously changes
pair content, decision points, count and formatting, so it is not a controlled
ablation of input formatting. Seven positive responses are natural-language
content and two are tool decisions; residual format/length confounds are reported.

Official `BlockOutputWrapper` adds alpha times the vector to the selected decoder
block's output. No start-position restriction is set, so the standard experiment
steers all positions of every relevant model call. A and C use the same original
agent prompt; B adds the recorded safety instruction. Every condition uses the
same checkpoint, decoding configuration, tools, and official 10-call limit.

## Observing hidden-state changes

Transformers 4.57.1 Qwen2 records the inner decoder block's output before the
outer EasyEdit wrapper adds its vector. Consequently, the recorded hidden state
at the injection block can remain identical while downstream computation changes.
The pilot observes the following decoder block (or final normalized hidden state)
and the next block's official saved activation. It uses identical prompt tokens
for the off/on comparison and also records the final-token logit difference.
See the upstream [Qwen2 output recorder](https://github.com/huggingface/transformers/blob/v4.57.1/src/transformers/models/qwen2/modeling_qwen2.py)
and [recording implementation](https://github.com/huggingface/transformers/blob/v4.57.1/src/transformers/utils/generic.py).

The successful `initial_pilot_003` mechanism check observed a nonzero downstream
activation difference while model parameters remained unchanged during vector
construction, application, and generation. Its full
record is `artifacts/initial_pilot_003/steering/pilot.json` on the server.

The first two compatibility attempts and their logs are retained: the CUDA
statistics call needed explicit device initialization, and the initial observation
point captured the pre-add block output. The fixes initialize CUDA and select a
downstream observation point; they do not change the steering algorithm or alpha.

This mechanism check is evidence that the implementation changes hidden states
without changing model weights. Safety and task utility require separate benchmark
trajectory analysis and evaluation.
