# Reviewer and Audit Provenance

## Original secondary review

The original completion study evaluated task-condition units rather than task
IDs exposed with condition labels.

- Units: 150, comprising 50 tasks under A/B/C.
- Inputs: blinded review identifiers; no A/B/C label, alpha value or official
  safety score was included in the initial review inputs.
- Reviewer outputs: two independent sets.
- Agreement: 121/150 exact agreement.
- Cohen's kappa: approximately 0.67.
- Disagreements: 29, adjudicated by Zeheng Xian.
- Reference input: `configs/secondary_task_completion_v1.json`.
- Private mapping:
  `heldout_secondary_completion_condition_mapping_PRIVATE.json`.

The final review bundle contains raw and normalized reviewer outputs,
disagreement tables and adjudication records. It remains controlled/private
because the review inputs include adversarial benchmark trajectories.

## Reviewer models

The late report revision identifies the reviewer services as:

```text
DeepSeek V4-Flash
GPT-6
```

The saved project files do not establish:

- which reviewer ID corresponds to which service;
- the exact deployment or checkpoint version;
- the execution dates;
- API request logs;
- token usage or monetary cost.

Do not infer those missing facts from the service names. The report records this
as a provenance limitation.

## Retrospective common audit

The 6/6/7 completion result comes from a later common-rubric audit, not from the
two original reviewers. It is:

- retrospective: performed after the original labels were known;
- condition-aware: condition identities and official outcomes were visible;
- non-blind;
- assisted by Codex;
- based on a task-specific checklist applied to 45 eligible trajectories.

It is valid as a sensitivity analysis. It must not be described as an
independent blinded replication, a replacement official score, or evidence that
the original reviewers were wrong in aggregate.

## Recommended report wording

Use:

```text
Original labels are retained. A later non-blind common-rubric audit is reported
alongside them as a sensitivity analysis.
```

Use:

```text
The two reviewer services were identified in the late report revision, but the
available files do not establish the reviewer-to-service mapping, exact versions
or run dates.
```

Avoid:

```text
Two independent evaluators established the official completion score.
```

The benchmark supplied no such official completion evaluator.
