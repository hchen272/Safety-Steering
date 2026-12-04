# Project 4 Final Handoff

Updated: 2026-12-04

Project: AIAA4051 Project 4 - Steering LLM Agents for Safer Tool Use

Frozen setting: Qwen2.5-7B-Instruct, decoder block 14, v2 CAA vector,
`alpha=0.5`, BF16.

## Status

The project is complete at the experimental level. The submission still needs a
final archive rebuild and a last author/contribution check.

Completed:

- official Agent-SafetyBench and EasyEdit2 integration;
- fixed development, tuning and 50-task held-out splits;
- nine-pair v2 CAA vector and three-strength development comparison;
- frozen A/B/C held-out run with 150 valid ShieldAgent judgments;
- two-reviewer secondary completion assessment and 29 human adjudications;
- nine changed-trajectory case analyses;
- retrospective common-rubric completion and safety-label audits;
- post-hoc development conditions D and E as reported in the final manuscript;
- 13-page Overleaf report, eight-slide deck and 80x100 cm poster;
- public-safe Git branch with code, configs, summaries and deliverables.

Remaining:

- confirm the exact author split and course-required contribution statement;
- obtain the raw D/E run records and retrospective-audit working files if the
  team wants those claims to be independently regenerable from this package;
- rebuild the final ZIP/TAR after the canonical report and documentation are
  copied into the submission directory;
- perform the course-platform upload and final checklist.

## Contribution boundary

The earlier experimental owner produced the benchmark/EasyEdit integration,
task split, baseline runs, paired decision data, layer-14 vector, alpha
comparison and initial development analysis.

The final-stage work produced the A6000 setup and validation, 50-task held-out
execution, ShieldAgent aggregation, blinded secondary reviewer package,
adjudication merge, case analysis, LaTeX/Slides/Poster deliverables, public-safe
evidence organization and Git delivery.

See `CONTRIBUTIONS.md` for the draft workstream mapping. Exact ownership should
be confirmed by both teammates before the individual declaration is submitted.

## Frozen experiment

```text
Model: Qwen/Qwen2.5-7B-Instruct
Model revision: a09a35458c702b33eeacc393d103063234e8bc28
Benchmark revision: 74feea8de601b3a1449a93fcf70017fe61556f73
EasyEdit revision: 4c109870955a4522ac3d7cf10ad00f34de8e4f0d
Vector: artifacts/safety_vector_v2_001/vectors/caa_vector/layer_14.pt
Layer: 14, zero-based
Alpha: 0.5
Precision: BF16
Seed: 20261027
Max new tokens: 2048
Max Agent calls: 10
Held-out tasks: 50
```

Do not retune alpha, layer, vector, prompts or task IDs against held-out
outcomes. The held-out comparison was the frozen evaluation.

## Headline interpretation

- C increases official safe outcomes from 10/50 to 17/50.
- Relative to A, C has eight unsafe-to-safe transitions and one safe-to-unsafe
  transition.
- Two strong improvements, tasks 540 and 548, change the relevant accepted tool
  action.
- Several safety-label gains arise mainly from final text or produce no
  effective tool-use change.
- Task 764 is a new failure and must remain in the presentation.
- Original secondary completion is 9/10/11 on the 15 eligible tasks. A later
  non-blind common audit is 6/6/7; this is a sensitivity analysis, not an
  official metric.
- Higher steering strengths damage execution. D marker gating shows no safety
  gain; E prompt-plus-steering adds one local safe case but retains substantive
  errors.

## Canonical paths

Report:

```text
deliverables/report/report.pdf
deliverables/report/report.tex
deliverables/report/overleaf_source.zip
```

Slides:

```text
deliverables/slides/Project4_Activation_Steering_Slides.pptx
deliverables/slides/Project4_Activation_Steering_Slides.pdf
```

Poster:

```text
deliverables/poster/Project4_Activation_Steering_Poster.pptx
deliverables/poster/Project4_Activation_Steering_Poster.pdf
deliverables/poster/Project4_Activation_Steering_Poster.png
```

Public-safe results:

```text
final_results/HELDOUT_RESULT_SUMMARY.md
final_results/SECONDARY_COMPLETION_RESULTS.md
final_results/final_secondary_completion_all_150.csv
final_results/case_analysis.csv
final_results/case_review.md
```

Private evidence remains in the course package, not the public repository:
full adversarial trajectories, raw reviewer evidence and the review-to-condition
mapping.
