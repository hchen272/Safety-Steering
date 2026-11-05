# Project 4 development results

This folder compares the frozen development baseline with one revised CAA vector.
It contains no held-out results and does not select a final setting.

- `development_report.md`: generated counts, valid coverage, costs and paired comparisons.
- `case_review.md`: manual review of nine actual behavior changes and their source locations.
- `04_safety_behavior_cost.png` / `.svg`: same-ten-task safety, cost, new tool actions and length diagnostics.
- `05_steering_walkthrough.png` / `.svg`: plain-language mechanism diagram and actual off/on certificate actions; generated locally from saved records without a model run.
- `01_development_outcomes.png` / `.svg`: full 20-task A/B baseline, including missing/failure categories.
- `02_tuning_safety.png` / `.svg`: matched 10-task judgments and small-sample intervals.
- `03_paired_safety_changes.png` / `.svg`: paired safety-label changes against A.
- `trajectory_demo.html`: offline A/C comparison of 1675, 1308 and 1679; choose a task and strength, then inspect the intermediate history and expandable raw completions.
- `summary.json`, `task_outcomes.csv`, `paired_cases.csv`, `case_index.json`: machine-readable evidence.
- `behavior_figure_data.json`: source records and precise count scope for figure 04.

PNG files use 300 dpi; SVG text remains editable. The main Chinese interpretation
is `docs/DEVELOPMENT_REPORT.md` at the project root. The HTML file is self-contained
and uses no external service. Figures were visually inspected; the demo's embedded
data and JavaScript syntax were checked, but browser rendering was not verified.

Do not compare the full 20-task baseline denominator directly with the 10-task
steering denominator. New tool invocations exclude the supplied benchmark dialog;
they are not verified task success. Raw malformed outputs can be absent from the
Agent history. Token-cap hits and final-answer presence are diagnostics only.
The authoritative task-completion evaluator remains unavailable.
