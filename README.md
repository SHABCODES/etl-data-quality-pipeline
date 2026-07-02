# Orders ETL & Data Quality Pipeline

A multi-source ETL pipeline that ingests messy order data from two systems,
normalizes and validates every record against an explicit data quality
contract, quarantines anything that fails (with a specific reason), dedupes
records that appear in both sources, loads clean data into a warehouse, and
reports on data quality over time.

Built to demonstrate the specific skill set of **ETL pipeline design and
data validation** for reliability-focused data roles — not a model-training
project, a data-engineering one.

---

## Why this exists

This project is intentionally scoped around one thing: **making unreliable,
multi-source data trustworthy**, end to end. It's a companion to my other
project ([intelligent-form-agent](https://github.com/SHABCODES/intelligent-form-agent)),
which demonstrates RAG/agentic AI systems — this one demonstrates the
pipeline-reliability and data-validation side of data engineering
specifically.

---

## Architecture

```
┌─────────────────────┐     ┌─────────────────────┐
│ orders_legacy_export │     │  orders_api_feed     │
│      .csv            │     │      .json            │
└──────────┬───────────┘     └──────────┬────────────┘
           │                            │
           └─────────────┬──────────────┘
                          ▼
                  ┌───────────────┐
                  │   EXTRACT     │  readers.py — tag source, assign raw_id
                  └───────┬───────┘
                          ▼
                  ┌───────────────┐
                  │  NORMALIZE    │  normalize.py — dates, currency, status,
                  │               │  country; raw values preserved alongside
                  └───────┬───────┘
                          ▼
                  ┌───────────────┐
                  │   VALIDATE    │  Pandera schema — email, date, amount>0,
                  │               │  currency/status allow-lists, country,
                  │               │  quantity>0
                  └───────┬───────┘
                    pass  │  fail
              ┌───────────┴───────────┐
              ▼                       ▼
      ┌───────────────┐      ┌────────────────┐
      │   DEDUPLICATE │      │   QUARANTINE   │  reason + raw payload
      │  (cross-source)│      │  (invalid_df + │  logged to DB, nothing
      └───────┬───────┘      │   dup_df)      │  silently dropped
              ▼               └────────────────┘
      ┌───────────────┐
      │     LOAD      │  SQLAlchemy → orders table (SQLite, Postgres-
      │               │  upgradeable via one env var)
      └───────┬───────┘
              ▼
      ┌───────────────┐
      │   REPORT      │  quality_report.py — pass rate, failure breakdown,
      │               │  run history
      └───────────────┘
```

Orchestrated two ways, both calling the same underlying pipeline code:
- `scripts/run_pipeline.py` — plain, dependency-free execution
- `flows/prefect_flow.py` — the same steps as Prefect tasks with retries
  and structured logging, runs locally with no Prefect server required

---

## Results — real run against 1,160 synthetic records

The synthetic dataset generator (`scripts/generate_synthetic_data.py`)
injects data quality issues with **known, seeded ground truth** — see
[docs/data_generation.md](docs/data_generation.md) for exactly what was
injected and how it compares to what the pipeline caught.

| Metric | Value |
|---|---|
| Total records ingested | 1,160 (600 legacy CSV + 560 API JSON) |
| Loaded as valid | 685 (59.1%) |
| Quarantined — failed validation | 437 |
| Quarantined — cross-source duplicates | 38 |
| Pipeline run time | ~0.4s (single-node, in-memory pandas) |

**Failure reason breakdown (this run):**

| Reason | Count |
|---|---|
| order_date | 139 |
| customer_email | 111 |
| amount | 80 |
| country | 73 |
| currency | 54 |
| status | 42 |
| duplicate_order_id | 38 |
| quantity | 32 |

Full report (regenerated on every run): `data/processed/data_quality_report.md`

---

## Data quality rules enforced

| Field | Rule |
|---|---|
| `order_id` | Required, non-empty |
| `customer_email` | Required, must match a basic email pattern |
| `order_date` | Required, must parse as a real calendar date (multiple input formats accepted: ISO, US, EU, written-out) |
| `amount` | Required, must be a positive number |
| `currency` | Required, must be one of USD/EUR/GBP/INR/AUD/SGD (common variants like `usd`, `€`, `us dollar` are normalized first) |
| `status` | Required, must be one of pending/completed/cancelled/refunded (known typos like `compelted`/`cancled` are corrected first) |
| `country` | Required, must be a 2-letter ISO code (common full names are mapped first) |
| `quantity` | Required, must be a positive integer |
| Cross-source duplicates | Same `order_id` appearing in both sources — earliest-ingested copy is kept, the rest are quarantined, not overwritten |

Normalization only fixes what's unambiguous (date formats, currency
symbols, known status typos). Anything genuinely invalid or ambiguous is
left broken on purpose, so validation catches it instead of silently
masking a real problem.

---

## Quick start

```bash
python -m venv venv
source venv/bin/activate          # venv\Scripts\activate on Windows
pip install -r requirements.txt

# Generate the synthetic messy source data (reproducible, seed=42)
python scripts/generate_synthetic_data.py

# Run the pipeline
python scripts/run_pipeline.py

# Or run it via Prefect (adds retries + task-level logging)
python flows/prefect_flow.py

# Generate the data quality report
python scripts/generate_report.py
```

### Docker

```bash
docker-compose up --build
```

### Upgrading to PostgreSQL

```env
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/orders
```
Add `psycopg2-binary` to `requirements.txt`. No application code changes
needed — the DB layer is SQLAlchemy Core/ORM throughout.

---

## Running tests

```bash
pytest tests/ -v
```

18 tests — unit tests for every validation rule (one deliberately-broken
record per rule), an end-to-end pipeline integration test against small
fixture files with known expected counts, and tests for the reporting
layer. No external services required; uses an isolated SQLite test database.

---

## Project structure

```
etl-data-quality-pipeline/
├── src/
│   ├── config.py                  # DB URL, allow-lists, normalization maps
│   ├── ingestion/
│   │   └── readers.py             # CSV + JSON source readers
│   ├── transform/
│   │   └── normalize.py           # date/currency/status/country normalization
│   ├── validation/
│   │   ├── schemas.py             # Pandera data quality contract
│   │   └── validator.py           # validate + deduplicate, with reasons
│   ├── db/
│   │   ├── database.py            # SQLAlchemy engine/session
│   │   ├── models.py              # Order, QuarantineRecord, PipelineRun
│   │   └── repository.py          # bulk upsert/insert, reason breakdown
│   ├── pipeline/
│   │   └── etl.py                 # extract → transform → validate → load
│   └── reporting/
│       └── quality_report.py      # markdown data quality report
├── flows/
│   └── prefect_flow.py            # Prefect orchestration over the same pipeline
├── scripts/
│   ├── generate_synthetic_data.py # seeded messy multi-source data generator
│   ├── run_pipeline.py            # CLI: run one pipeline execution
│   └── generate_report.py         # CLI: print + save the quality report
├── tests/
│   ├── conftest.py                # fixtures, isolated test DB
│   ├── test_validation.py         # one test per validation rule
│   ├── test_pipeline.py           # end-to-end integration tests
│   └── test_reporting.py
├── docs/
│   └── data_generation.md         # ground-truth vs. caught issue comparison
├── data/
│   ├── raw/                       # generated synthetic source files
│   └── processed/                 # SQLite DB + generated report (gitignored)
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Known limitations / roadmap

Being upfront about scope, not just listing features:

- **Synthetic data, not production data.** The messiness patterns
  (inconsistent date formats, currency symbol noise, status typos, cross-
  source duplicates) are modeled on real-world ETL pain points, but this
  hasn't been run against an actual production feed.
- **Amount validation is simplified.** Refunds are only distinguished by
  `status == "refunded"`; the schema doesn't yet allow negative amounts for
  refund records specifically — a real refund pipeline would need that
  distinction modeled explicitly.
- **Deduplication is single-pass and exact-match on `order_id`.** It
  doesn't do fuzzy/near-duplicate detection (e.g., same order with a typo'd
  ID) — that would need a separate similarity-based pass.
- **No incremental/streaming ingestion.** Each run reprocesses the full
  source files; there's no watermark or change-data-capture logic for
  incremental loads.
- **Docker setup is provided but not build-tested in this environment**
  (no Docker daemon available in the sandbox this was built in) — the
  Dockerfile and compose file follow standard patterns but haven't been
  run end-to-end in a container.
