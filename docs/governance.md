# Reporting agreement and operating procedure

## Decision and responsibilities

This is a fictional maintenance closeout process for an energy operator. The reporting analyst needs a unique, traceable list of completed work. The shift coordinator needs a list of submissions awaiting action. A record represents a submission, not necessarily a distinct job. These requirements are design assumptions.

| Role | Responsibility | Evidence to check |
|---|---|---|
| Field lead | Completion, submission timing, crew effort and missing details | Signed work ticket and crew sheet |
| Planner | Order identity, approved asset, category and disputes | Dispatch order and competing versions |
| Asset steward | Master data and site assignment | Equipment register |
| Coordinator | Repeat submissions and delays | Shift log and intake timestamp |
| Reporting analyst | Reconcile totals and disclose outstanding coverage | SQL views, queue and inputs.json |

1. Retain the received files in a read-only batch archive. The demo reads its supplied copies without changing them. Pair the source locator with the file digest in output/inputs.json. Preserve the code version alongside the archive.
2. A missing file, empty feed, schema mismatch, duplicate master key or unregistered dispatch asset stops the batch. Investigate the upstream export. Do not distribute a previous snapshot as current.
3. Inspect output/queue.csv at handover. The first owner comes from a blocking rule before a review rule, then alphabetically by rule. The dashboard owner filter matches any flagged action. Consult every event for the source. Multiple submissions can concern one work order.
4. Keep both versions if any valid order ID has conflicting field values. For exact repeats of a valid key and all seven values, retain the first candidate in field-then-office order. The retained row must still pass all checks. A suppressed row keeps its flags. Malformed keys cannot establish identity.
5. The owner checks evidence, records the decision and supporting reference in the upstream system and sends a corrected snapshot. Compare the new run by order ID and source evidence. Close only after verifying the exception is resolved. Genuine delays remain historical facts. An approved exception would need a separate signed override process outside this demo. There is no automatic waiver.
6. Confirm the unreconciled view is empty. Use released.csv for reporting. Rejected contains Hold and Suppress. Queue contains Hold and Review. These files overlap. Use records.csv to reconcile the four exclusive outcomes. The dashboard is a read-only snapshot.

## Scorecard

Each dimension equals eligible submissions with no flag in that dimension divided by eligible submissions. The composite is the unweighted mean of the seven unrounded rates. Recompute both passes over the entire intake before any exclusions. This score summarizes controls and is distinct from release coverage. A row may fail multiple dimensions.

| Dimension | Failure condition | Raw pass/base | Normalized pass/base |
|---|---|---:|---:|
| Completeness | Any blank after whitespace check | 3006/3120 | 3006/3120 |
| Validity | Malformed ID, invalid ISO date, nonfinite or nonpositive hours, unknown category | 2280/3120 | 2744/3120 |
| Consistency | Unknown reference, site mismatch on known asset, reversed dates | 2375/3120 | 2854/3120 |
| Accuracy | Asset differs from pre-existing dispatch assignment on a linked order | 2609/2898 | 2944/3080 |
| Timeliness | Submission more than two calendar days after completion | 2897/3120 | 2897/3120 |
| Plausibility | Hours above the upper quartile plus 1.5 times the interquartile range | 3046/3120 | 3046/3120 |
| Uniqueness | Nonfirst exact repeat or any member of a conflicting valid key | 2968/3120 | 2962/3120 |

Accuracy is restricted to one field. Normalization links 182 more rows, so the two accuracy populations differ. Dispatch comes from the pre-corruption simulation and cannot serve as independent real-world evidence. The engine never consults truth.csv. The tests compare released orders to it after processing.

The rate for each check measures absence of its specific failure. An invalid date may pass the delay check while failing validity. Missing benchmarks are not evidence of punctuality. Channel delay rates exclude suppressed rows, retain disputed versions and divide late flags by all remaining submissions in that channel. This explains the difference between 223 late flags and 220 counted for the channel comparison. The pooled hours threshold uses positive finite observations, including repeated submissions, on each pass. Review the threshold by work type on larger, representative data.

## Implementation limits

Rule logic lives in engine.py. Parameters and routing metadata live in rules.json. Hold, Review and Suppress are the supported exception severities. Keep duplicate suppression restricted to identical repeats. Change tests and published numbers when changing the scenario. The register contains all normalized values and the audit contains original values for changed fields. No missing values are imputed. Numeric and date checks parse temporary values while preserving source strings.

The workbook includes frozen headers, filters, a summary chart and cached formulas. Treat it as a snapshot. Rebuild after source changes. The dashboard filters the register only. Summary metrics remain batch-wide. A production deployment would need access controls, persistent case history, explicit sign-off, retention rules, source-specific validation and secure export controls. Use only trusted synthetic CSV inputs in this demonstration.
