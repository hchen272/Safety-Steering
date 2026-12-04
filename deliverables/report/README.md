# Final Report

The canonical report candidate is the 13-page Overleaf revision.

- `report.tex`: canonical editable LaTeX entry point.
- `report.pdf`: canonical 13-page compiled report.
- `overleaf_source.zip`: upload-ready source archive.
- `sec/`, `tables/`, `appendices/`: report source.
- `figures/`: shared report and presentation figures.
- `legacy_5page/`: preserved earlier five-page report for provenance.

## Build

```powershell
latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex
```

The report distinguishes the official ShieldAgent safety result from the
student-defined secondary task-completion assessment. It reports original
completion as 9/10/11 and the later non-blind common audit as 6/6/7.
