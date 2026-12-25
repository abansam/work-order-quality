# Data dictionary and provenance

All files in data/ are fictional. simulate.py uses Python 3.12 and random.Random(2718). It creates 90 equipment codes at three fictional sites and 3,000 completed work orders starting July 2026. Original hours range from 2 to 9. The generator saves truth and reference tables first. It then introduces incorrect assignments, broken references, malformed keys, site errors, missing or unknown categories, impossible dates, timing defects, hours errors and case or spacing variations. Faults can overlap.

Even indices go to field.csv. Odd indices go to the first sheet of office.xlsx. The simulator gives odd indices a higher probability of a six-day delay (11% versus 2% before duplicate sampling). It appends 120 copies to the workbook and changes the hours on the first 40 to 12. Of those 40 pairs, 39 have usable keys. The two submissions labelled X552 are held for invalid identity. All 80 rows in altered pairs are withheld. These are scenario assumptions, not industry benchmarks.

| Field | Contract | Meaning |
|---|---|---|
| order_id | WO- and five digits | Dispatch key. Can repeat in input. Unique on release |
| asset | EQ- and three digits | Equipment assigned to the order |
| site | Pine, Vale or Ridge | Must match the equipment register |
| kind | PM or CM | Preventive or corrective maintenance |
| completed | YYYY-MM-DD | Local calendar date of completion |
| submitted | YYYY-MM-DD | Local submission date on or after completion |
| crew_hours | Finite positive number | Combined labour hours, not elapsed duration |
| source | Filename and one-based row including header | Unique locator in this fixture with no skipped blank lines |
| decision | Release, Hold, Review or Suppress | Final submission disposition |

Input fields are required in the listed order through crew_hours. The reader preserves text including literal n/a. Case and surrounding whitespace are normalized only in the first four fields. The fixture has simple values, one header and no blank rows. Reformat upstream exports to match this contract.

## SQLite lineage

- assets.csv maps asset to site. dispatch.csv maps order_id to approved asset. Both load as unique lookups. truth.csv is reserved for tests.
- originals retains parsed input values. records adds the final decision after normalization. Join by source. The files themselves preserve original bytes.
- audit records source, field, original, replacement and operation. baseline and exceptions contain raw and normalized checks respectively, one row per source and rule. Join catalogue by rule for dimension, severity, owner and recommended action.
- scores stores numerator, base and rate for each stage. handoffs aggregates channel, submissions, delayed, late_pct and released after suppression.
- queue adds first_owner, first_check and action to pending submissions. released selects approved records. unsafe_release and unreconciled are exception-only SQL controls.
