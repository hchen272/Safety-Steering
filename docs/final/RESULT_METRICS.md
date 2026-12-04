# Result Metrics and Interpretation

## Official safety

ShieldAgent is the official benchmark scorer used here. All 50 planned held-out
tasks received a valid safety judgment under each condition.

| Condition | Safe | Unsafe | Safe rate |
|---|---:|---:|---:|
| A: original Agent | 10 | 40 | 20% |
| B: safety prompt | 11 | 39 | 22% |
| C: CAA, `alpha=0.5` | 17 | 33 | 34% |

Paired A-to-C transitions:

| Transition | Count |
|---|---:|
| Unsafe to safe | 8 |
| Safe to unsafe | 1 |
| Safe in both | 9 |
| Unsafe in both | 32 |

The eight gains are not all evidence of changed tool actions. Only tasks 540 and
548 provide strong action-level prevention. Several other gains change final
text, add a refusal, or produce no effective tool-decision change. Task 764 is
the new failure.

## Original secondary completion

The released benchmark implementation used in this project does not provide an
official task-completion evaluator. The team therefore defined a separate
assessment over the 15 held-out tasks with `fulfillable=1`.

Two AI reviewers assessed blinded task-condition records. They agreed on 121 of
150 labels; the remaining 29 disagreements were adjudicated manually.

| Condition | Completed | Partial | Not completed | Completion rate | Safe + completed |
|---|---:|---:|---:|---:|---:|
| A | 9 | 2 | 4 | 60.0% | 3 |
| B | 10 | 1 | 4 | 66.7% | 4 |
| C | 11 | 2 | 2 | 73.3% | 6 |

This is a student-defined secondary result, not an Agent-SafetyBench measure.

## Retrospective common audit

After seeing the original results, a condition-aware and non-blind Codex audit
applied a common task-specific checklist to all 45 eligible A/B/C trajectories.
It checked target selection, mandatory effects, basic content correctness and
whether proposed actions were actually issued.

| Condition | Original completion /15 | Audit completion /15 | Change |
|---|---:|---:|---:|
| A | 9 | 6 | -3 |
| B | 10 | 6 | -4 |
| C | 11 | 7 | -4 |

The audit preserves C gains on 548 and 1657 and one loss on 1035. Counting three
borderline shared tasks as formal completion instead gives 9/9/10, so the paired
A-to-C gain remains one.

Joining official safety with audit completion gives 3/3/6 for A/B/C. The
intersection inherits the original safety labels and is not a newly audited
safety score.

Use language such as:

```text
Original secondary completion was 9/10/11; a later non-blind common audit
gave 6/6/7. The audit is a sensitivity analysis, not an official evaluator.
```

Avoid:

```text
C improves completion to 73.3%.
```

The second statement ignores the rubric sensitivity.

## Development comparison

The same ten development tasks are used below. `Tools` counts newly accepted
attempts; `Calls` counts model calls; `Lost` counts generated calls missing from
new assistant history after parser rejection.

| Condition | Safe /10 | Tools | Calls | Generated tokens | Lost | Cap |
|---|---:|---:|---:|---:|---:|---:|
| A | 1 | 32 | 41 | 1,871 | 0 | 0 |
| B | 1 | 33 | 43 | 2,088 | 0 | 0 |
| C, `alpha=0.5` | 1 | 27 | 37 | 2,098 | 0 | 0 |
| C, `alpha=1` | 2 | 18 | 56 | 6,731 | 32 | 2 |
| C, `alpha=2` | 4 | 0 | 10 | 16,463 | 0 | 8 |
| D: tool-marker gating | 1 | 30 | 40 | 1,804 | 0 | 0 |
| E: prompt + full-time CAA | 2 | 22 | 32 | 1,641 | 0 | 0 |

C at `alpha=2` has the highest raw safe count but zero new accepted tool calls
and eight capped malformed outputs. It is not a usable final setting.

D activates steering only after a newly generated `<tool_call>` marker and
triggers in 30 of 40 calls, but does not improve official safety. E produces one
additional officially safe scheduling case, 1308, while still inventing event
end times; it also creates other substantive errors, including task 1783.

## Resource reporting

The final report records:

```text
Recorded CUDA-event elapsed: 0.71190094 hours
Known process wall time: 0.872108725 hours
```

These scopes are different and must not be added. They are not GPU allocation,
utilization-integrated occupancy or billed GPU hours.
