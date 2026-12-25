# Work order quality | Maintenance reporting

**Which maintenance submissions can enter the monthly report?** This Python and SQLite pipeline reconciles field tickets with dispatch assignments, preserves the original values and routes unresolved work to named roles. It runs locally and includes a browser-based exception register.

[Executive brief](output/brief.pdf) · [Excel workbook](output/quality.xlsx) · [Governance and metrics](docs/governance.md) · [SQL checks](sql/review.sql) · [Test suite](test_quality.py)

![Dashboard with quality scores and filterable register](docs/preview.png)

## Try a disputed order

Download and unzip the repository. Open **output/index.html** in a browser. No server or sign-in is needed. Search for **WO-00048**. Open each row. The field entry reports 3 crew hours and the office copy reports 12. Both versions are withheld. The planner must check the ticket before either can enter labour totals. Select **Conflict** and clear the search to export all disputed versions with valid identifiers.

## Pilot results

The scenario uses entirely simulated inputs. No employer, client or commercial records were used.

| Decision | Rows | Reporting treatment |
|---|---:|---|
| Release | 2,125 | Eligible for reporting |
| Hold | 682 | Correct an error or resolve conflicting evidence |
| Review | 233 | Investigate delays or unusual hours |
| Suppress | 80 | Preserve identical repeats without double counting |

Out of 3,120 submissions, 915 require follow-up. The 1,369 exception entries overlap. Counting flags as tickets would overstate workload. The [queue](output/queue.csv) assigns one first contact per pending submission.

- **Handover timing.** After suppression, 186 of 1,540 office submissions were late versus 34 of 1,500 field submissions. The simulator intentionally varies delays. Pilot an end-of-shift upload check on the office feed and compare the next cycle using the same denominator.
- **Formatting exposed hidden risk.** 743 field edits moved the seven-dimension score from 88.74% to 93.82% before exclusions. Six more rows failed uniqueness after canonicalization. Keep the second validation pass.
- **Release assurance.** All 2,125 released rows matched the original simulated orders across all seven fields. This is a fixture test. It cannot estimate performance on real operations.

## Reproduce on macOS or Linux

From the repository root with Python 3.12 installed, run the following commands.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python pipeline.py
python -m pytest -q
open output/index.html  # macOS
sqlite3 -header -column output/quality.sqlite < sql/review.sql
```

The input files are included. To recreate the fixture in a disposable copy, run `python simulate.py` first. This replaces the demo inputs. Excel and PDF metadata can change across builds. CI compares CSV results and runs the tests. The pipeline reads the two agreed filenames and first Excel sheet, stages a complete snapshot and replaces output files after successful rendering. Archive prior snapshots before reruns. Use a single writer.

## System design

![Source, validation, routing and reporting stages](docs/flow.svg)

| Inspect | Purpose |
|---|---|
| [Simulation](simulate.py) and [data dictionary](docs/dictionary.md) | Reproduce the controlled defects and reference tables |
| [Rule catalogue](rules.json) and [engine](engine.py) | Set thresholds, code lists, severity, roles and actions |
| [Pipeline](pipeline.py) and [SQL views](sql/controls.sql) | Reconcile row counts, asset assignments and release decisions |
| [Reporting](reports.py) and [dashboard template](dashboard.html) | Generate the workbook, brief and interactive register |
| [Audit](output/audit.csv) and [exceptions](output/exceptions.csv) | Trace a decision to original evidence |
| [Validated dataset](output/released.csv) and [rejected rows](output/rejected.csv) | Separate approved work from holds and suppressed copies |

Only use synthetic inputs for public demonstrations. This local project has no access controls or integrated approval service.

Abansam Mammarappalli · University of Calgary · Independent portfolio project

[Open the interactive dashboard](https://abansam.github.io/work-order-quality/)
