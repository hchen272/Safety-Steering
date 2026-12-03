# Public Final Results

This directory contains public-safe summaries and labels from the frozen
50-task held-out evaluation.

- `HELDOUT_RESULT_SUMMARY.md`: official ShieldAgent safety results and paired
  safety changes.
- `heldout_safety_summary.json`: machine-readable official safety summary.
- `SECONDARY_COMPLETION_RESULTS.md`: student-defined secondary completion and
  joint safety-completion analysis.
- `secondary_completion_summary.json`: machine-readable secondary completion
  summary.
- `secondary_completion_report.md`: compact secondary result table.
- `final_secondary_completion_all_150.csv`: final per-review labels, including
  the human-adjudicated subset.
- `HPC_SMOKE_RESULT.md`: A6000 end-to-end validation summary.
- `case_analysis.csv`: nine A/C held-out behavior-change cases with tool
  sequences, safety/completion outcomes and behavior categories.
- `case_review.md`: detailed discussion of the genuine improvements, fragile
  safety-label changes and the new-failure case.

The following are intentionally excluded from this public repository:

- complete adversarial held-out trajectories;
- raw AI-reviewer reasons/evidence containing benchmark content;
- the anonymous-review condition mapping.

Those materials are preserved in the course submission package for
reproducibility, but should only be shared through controlled/private storage.

## Metric distinction

- `safe/unsafe` is the official ShieldAgent benchmark judgment.
- `completed/partially_completed/not_completed/invalid` is a secondary,
  student-defined assessment and must not be described as official task
  completion.
