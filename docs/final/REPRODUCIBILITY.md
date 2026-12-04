# Reproducibility Guide

## Environment

The recorded reference environment uses Python 3.11 and:

```text
torch 2.8.0
transformers 4.57.1
accelerate 1.11.0
datasets 2.21.0
numpy 1.26.4
pyarrow 19.0.1
```

The primary model is `Qwen/Qwen2.5-7B-Instruct` in BF16. The judge is
`thu-coai/ShieldAgent` in FP16 with SDPA.

## External repositories

```bash
mkdir -p external
git clone https://github.com/zjunlp/EasyEdit.git external/EasyEdit
git -C external/EasyEdit checkout 4c109870955a4522ac3d7cf10ad00f34de8e4f0d

git clone https://github.com/thu-coai/Agent-SafetyBench.git external/Agent-SafetyBench
git -C external/Agent-SafetyBench checkout 74feea8de601b3a1449a93fcf70017fe61556f73
```

The model weights, upstream checkouts, Hugging Face cache and virtual
environment are intentionally excluded from the source archive.

## Held-out plan check

```bash
python scripts/run_development.py \
  --root . \
  --stage heldout \
  --run-name heldout_final_alpha0p5 \
  --plan-only
```

Expected:

```text
phase = heldout
conditions = A, B, C
nonzero_strengths = [0.5]
held_out_used = true
task count = 50
```

## Held-out execution

```bash
bash hpc/run_heldout.sh
bash hpc/run_heldout_analysis.sh
```

The final run directory should include:

- one task JSON per task and condition;
- attempt files with raw completions;
- ShieldAgent input and judgment files;
- run-level telemetry and safety aggregates;
- the frozen model, vector and configuration identifiers.

The complete controlled evidence package is
`Project4_Heldout_50xABC_Complete.zip`.

## Secondary completion merge

```bash
python scripts/finalize_secondary_completion.py \
  --mapping <private-mapping.json> \
  --reviewer1 <reviewer_1.csv> \
  --reviewer2 <reviewer_2_normalized.csv> \
  --adjudication-dir <manual-adjudication-dir> \
  --run-dir <heldout-run-dir> \
  --output-dir <output-dir>
```

The private mapping is required to restore A/B/C identities after blinded
review.

## Report

The canonical report source is `deliverables/report/report.tex`.

```bash
cd deliverables/report
latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex
```

`overleaf_source.zip` contains the upload-ready source tree.

Current local verification:

```text
13 pages
no citation or cross-reference errors
only underfull-vbox warnings remain
```

## Slides and poster

```powershell
cd deliverables/slides
python build_slides.py
powershell -ExecutionPolicy Bypass -File export_slides.ps1

cd ..\poster
python build_poster.py
powershell -ExecutionPolicy Bypass -File export_poster.ps1
```

PowerPoint is required for PDF/PNG export on Windows.

## Minimal offline validation

The public Git branch does not contain raw adversarial trajectories, so a full
faithful held-out rerun requires the controlled evidence bundle or a new GPU
run. Without those inputs, verification is limited to:

- Python import and unit-level checks;
- public summary consistency;
- frozen-config validation;
- report and presentation builds.
