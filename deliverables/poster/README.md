# Poster

## Deliverables

- `Project4_Activation_Steering_Poster.pptx`: editable 80x100 cm poster.
- `Project4_Activation_Steering_Poster.pdf`: print-ready PDF.
- `Project4_Activation_Steering_Poster.png`: 3000x3750 preview/export.
- `build_poster.py`: poster build script.
- `export_poster.ps1`: PowerPoint PDF/PNG export.

## Template

The poster preserves the Navy/Gold layout of:

```text
AIAA3111_Poster_Template_D_NavyGold.pptx
```

The six content areas are:

- problem statement;
- held-out data and evaluation design;
- CAA methodology;
- official safety and rubric-sensitive completion results;
- key findings;
- references and Agent trajectory.

The poster reports official safety as 10/11/17 out of 50. Completion is shown
as original 9/10/11 and later non-blind audit 6/6/7.

## Build

```powershell
python build_poster.py
powershell -File export_poster.ps1
```
