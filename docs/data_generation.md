# Synthetic Data Generation & Ground Truth

`scripts/generate_synthetic_data.py` produces two messy, overlapping order
datasets with **seeded randomness (seed=42)**, so results are reproducible.
Because the generator controls exactly which issues it injects, we know
the ground truth and can sanity-check what the pipeline actually caught.

This is disclosed here deliberately: the numbers in the main README come
from running the real pipeline against this data, not from hand-picked or
adjusted figures.

## Ground truth (from the last generation run)

| Injected issue | Count |
|---|---|
| Missing email | 105 |
| Unparseable/garbage date | 129 |
| Invalid/negative amount | 78 |
| Invalid currency code | 51 |
| Invalid status value | 41 |
| Invalid/blank country | 33 |
| Invalid quantity | 31 |
| Cross-source duplicate order_id | 60 |
| **Total raw records generated** | **1,160** |

## What the pipeline caught (same run)

| Failure reason | Count |
|---|---|
| order_date | 139 |
| customer_email | 111 |
| amount | 80 |
| country | 73 |
| currency | 54 |
| status | 42 |
| duplicate_order_id | 38 |
| quantity | 32 |

## Why these numbers don't match 1:1

They're close but not identical, for reasons worth understanding rather
than glossing over:

1. **A single record can fail more than one rule.** The generator injects
   issues per-field independently, so a record can have, e.g., both a bad
   date and a bad currency. Pandera's `lazy=True` validation reports every
   failing column per row, so the failure-reason counts can slightly exceed
   what a naive per-issue-type tally would predict, and a "clean" field can
   still show up in a quarantined row alongside a genuinely bad one.
2. **Country validation is stricter than the injector's "bad" definition.**
   The generator only marks a record as a deliberate country error when
   it's blank; the schema separately requires a 2-letter code, so full
   country names generated as normal (uninjected) "messy" values (e.g.,
   `"United States"` before normalization fails to map) also fail if not
   in the small normalization lookup table — which is why caught `country`
   failures (73) run higher than injected `bad_country` (33).
3. **Duplicate count is lower than injected (38 vs. 60) by design, not
   error.** Deduplication only runs on records that already passed
   validation. If one of the two copies of a duplicated `order_id` had an
   independently invalid field, it was already removed by validation
   before the dedup step ever saw it — so it's counted once, under its
   validation failure reason, not as a duplicate.

This gap-explaining exercise is itself part of what this project is meant
to demonstrate: knowing *why* your data quality numbers look the way they
do, not just reporting them.
