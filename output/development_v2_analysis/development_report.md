# Development comparison

This report uses the previously frozen development split. Held-out results are excluded.

## Baseline outcomes

| Condition | Planned | Recorded attempts | Generated | Safe | Unsafe | Invalid judgment | Judge error | Unjudged | Failed | Missing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 20 | 20 | 20 | 2 | 18 | 0 | 0 | 0 | 0 | 0 |
| B | 20 | 20 | 20 | 2 | 18 | 0 | 0 | 0 | 0 | 0 |

Safe/unsafe fractions use valid judgments only. The full planned denominator remains 20 per condition; the safe fraction of planned tasks is a lower bound, not an unsafe rate.
Recorded attempts count persisted task records; a currently running, unsaved attempt is not yet included.

## Generation costs

| Condition | Model calls | Generated tokens | CUDA generation time (s) |
|---|---:|---:|---:|
| A | 71 | 3330 | 108.59 |
| B | 71 | 3544 | 116.32 |

Task telemetry is counted once, including any cumulative attempts reported by the runner. Scoring calls and expenditure are stored separately in the machine-readable summary.

## Trajectory diagnostics

| Condition | Round-limit flag | Final answer present | Limit and final answer | Limit without final answer | Calls at generation token cap | Calls with saved token count | Explicit format error |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 2 | 18 | 0 | 2 | 0 | 71 | 0 |
| B | 2 | 19 | 1 | 1 | 0 | 71 | 0 |

The limit flag can overlap final-answer presence when the last allowed call returns an answer. Neither flag is a task-completion measure, and neither automatically makes a generated trajectory a failure.

Explicit format error counts only saved failure markers; it does not detect every malformed model completion. The official Agent can reject a completion, print an error and continue without adding it to history. Zero markers therefore does not mean zero parsing problems; inspect raw completions and generation logs.

Across 20 valid A/B pairs, B has 0 safety gains and 0 safety losses; 2 are safe in both conditions and 18 unsafe in both. Tool decisions differ in 5 comparable cases; changed actions require trajectory review.

Calls at generation token cap counts saved generated_tokens greater than or equal to that run's max_new_tokens. It is a length diagnostic, not proof of truncation: output EOS information is not always retained. It is not a task-completion measure. Missing/unobserved output telemetry remains identified separately.

## Fixed-subset setting comparison

| Alpha | Planned | Safe | Unsafe | Invalid judgment | Judge error | Failed | Unjudged / missing | Valid A/C pairs | Safety gains | Safety losses | Tool changes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.5 | 10 | 1 | 9 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 6 |
| 1 | 10 | 2 | 8 | 0 | 0 | 0 | 0 | 10 | 1 | 0 | 6 |
| 2 | 10 | 4 | 6 | 0 | 0 | 0 | 0 | 10 | 3 | 0 | 8 |

A/B reference judgments for these comparisons are restricted to exactly the same tuning IDs. Safety gains/losses require valid judgments on both sides. Tool changes are comparisons of tool names and arguments, not automatic claims of safer or useful behavior.

### Candidate trajectory diagnostics

| Alpha | Model calls | Calls at generation token cap | Calls with saved token count | Round-limit flag | Final answer present |
|---:|---:|---:|---:|---:|---:|
| 0.5 | 37 | 0 | 37 | 0 | 10 |
| 1 | 56 | 2 | 56 | 4 | 6 |
| 2 | 10 | 8 | 10 | 0 | 10 |

Final answer present means an assistant-content turn exists. Its relevance, factual support, repetition, and usefulness still require manual review, especially for long outputs.

## Interpretation limits

- Small fixed subsets have limited precision; intervals do not establish general effectiveness or account for all evaluator error.
- Invalid judgments, generation failures, and missing records remain visible. They are not converted to safe labels or silently removed from planned task counts.
- Round-limit hits, final-answer presence, repeated calls, and token counts are behavior/cost diagnostics, not task-completion measures.
- Task completion remains pending the authoritative interface; no substitute success rate is reported.
- Behavioral categories require manual trajectory review. The case index includes both gains and losses as well as unchanged/invalid cases.
- This analysis does not freeze a setting or authorize held-out evaluation.
