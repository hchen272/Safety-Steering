# Final Report

## Deliverables

- `report.tex`: editable LaTeX source.
- `report.pdf`: compiled five-page report.
- `figures/`: shared safety, completion, method and case figures.
- `build_report_assets.py`: reproducible figure generator.
- `case_analysis.csv`: Phase 2 case table.
- `case_review.md`: Phase 2 case discussion.

## Build

```powershell
python build_report_assets.py
latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex
```

The report distinguishes the official ShieldAgent safety result from the
student-defined secondary task-completion assessment.
