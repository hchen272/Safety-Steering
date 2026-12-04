# Evidence Gaps and Open Checks

The new report contains claims that are internally consistent with its tables,
but not every supporting raw artifact is present in the current project folder.
These gaps should be resolved before calling every result independently
regenerable.

## D and E development runs

The report reports:

- D: marker-gated steering, 1/10 safe.
- E: safety prompt plus full-time steering, 2/10 safe.

The current code tree contains the original A/B/C development artifacts but no
clearly identified raw D/E run directory. The specific files needed are:

```text
condition D task trajectories
condition E task trajectories
D/E ShieldAgent inputs and judgments
D/E telemetry and run configuration
the script/configuration that implements marker-gated generation
```

Without these files, the paper's D/E tables can be read and cited but cannot be
rebuilt end to end from the current public package.

## Retrospective completion audit

The report contains the 45 eligible audit labels and aggregate tables, but the
workspace does not contain a clearly named audit source directory or generator.
Useful additions:

```text
45-row audit table with task, condition, audit label and original label
task-specific checklist
workbook or script used to aggregate the table
exact date and model/interface used
```

The report already correctly labels the audit as retrospective, condition-aware
and non-blind.

## Reviewer service mapping

The report names DeepSeek V4-Flash and GPT-6. It does not map each service to
Reviewer 1 or Reviewer 2 and does not pin deployment versions or dates. That
limitation is already stated in the manuscript; no stronger provenance claim
should be added.

## Helper script name

The report says `python build_evidence.py` regenerates paper tables. No file with
that name is present in the Overleaf source or current code tree. Either:

- add the script and its input paths; or
- revise the sentence to describe the table-generation workflow without naming
  a missing command.

## Old and new report coexistence

The repository and submission directory contain an older five-page report and
the new 13-page Overleaf report. The canonical candidate is:

```text
deliverables/report/Overleaf_Final/report.pdf
deliverables/report/report.pdf
```

All README and manifest links should point there. The old version should be
labelled as legacy if it is retained.
