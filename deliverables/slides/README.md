# Presentation Slides

## Deliverables

- `Project4_Activation_Steering_Slides.pptx`: eight-slide editable deck.
- `Project4_Activation_Steering_Slides.pdf`: exported presentation.
- `build_slides.py`: deck generator.
- `export_slides.ps1`: PowerPoint PDF export.

## Design

The deck uses a minimal whiteboard style with Navy/Gold accents. It covers:

1. research question and title result;
2. A/B/C conditions;
3. CAA method;
4. frozen experimental protocol;
5. official safety results;
6. original and retrospective-audit completion results;
7. case analysis;
8. conclusion and an earlier-boundary future experiment after the negative D
   result.

The deck reports official safety as 10/11/17 out of 50, original secondary
completion as 9/10/11 out of 15, and the later non-blind common audit as 6/6/7.

## Build

```powershell
python build_slides.py
powershell -File export_slides.ps1
```
