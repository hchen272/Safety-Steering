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
6. secondary completion results;
7. case analysis;
8. conclusion and decision-point-steering future experiment.

## Build

```powershell
python build_slides.py
powershell -File export_slides.ps1
```
