# Philadelphia 311 ingest

The upstream snapshot has 5,989,519 unique case IDs. The explicit information-request filter
matches 3,410,200 records (56.94%), leaving 2,579,319 candidate service tickets before validation.
The source snapshot observed on December 4, 2026 contains requests and status updates through
November 3, 2026. Freshness comes from the publisher's latest data timestamps. The ingest time
is the time we checked the feed. [CARTO source audit](measurements/carto-source-audit.json)

The filter uses code `SR-IR01`, exact names `Information Request` and `Directory Assistance`,
and exact subtypes `Information Request` and `Directory Assistance - IR`. The published
request coverage starts December 8, 2014. The API also contains earlier dates, which the source
audit counts separately. [OpenDataPhilly dataset](https://opendataphilly.org/datasets/311-service-and-information-requests/) · [Reproducible source queries](../pipeline/source_audit.sql)

## Schema and validation

- Case ID deduplicates records. `service_name` is the broad group, `service_type` is its
  subtype, and `service_code` and the source agency are retained as published.
- The provisional routing CSV uses the exact broad-name and subtype pair. For example,
  `Street Defect` + `Pothole Repair` maps to potholes. The broad group also contains cave-ins
  and ditches. An empty subtype on an excluded row records an audit decision for that group.
  [Routing map and sources](../pipeline/routing.csv)
- The pipeline requests only named fields and omits addresses, attachments, narratives, and
  contact details. CARTO's `zipcode` becomes `zip_code`. Unusable ZIPs become null.
- A missing coordinate pair leaves a case available in the history table. Invalid coordinates
  or timestamps go to the private reject audit. The bounds include the official city extent
  with a buffer for source geocoding. The geography column stores longitude first and supports
  metre-based distances. [City Limits](https://opendataphilly.org/datasets/city-limits/)
- A close timestamp earlier than the request is counted in the receipt. Stage 2 must exclude
  it from eligible closure-time calculations.

## Run on approved off-Mac compute

Use a direct `DATABASE_URL` for a PostGIS database where the project can create tables and a
temporary staging table. A direct connection keeps the session lock valid throughout the run.
Read the [project privacy rules](privacy.md) before moving private output. Supply the private
output directory for receipts, checkpoints, and rejected IDs.

```sh
python -m pipeline.ingest_311 --start 2026-10-01 --end 2026-11-01 --output-dir "$PRIVATE_OUTPUT"
python -m pipeline.seed_routing
python -m pipeline.refresh_311 --output-dir "$PRIVATE_OUTPUT"
```

The backfill prioritizes chronological Philadelphia day windows and rechecks the last 14 days
of its selected range. Refresh catches up creation windows since the last successful run and
replays the recent creation and update windows. In the source audit, 2,080 cases updated during
the latest source week had been opened more than 30 days earlier. Tracking updates is necessary
to record those status changes.

Each day is committed with its audit counters. A per-run private JSON checkpoint mirrors the
committed database journal. Resume with the original command and `--resume RUN_ID` in place
of date options. Choose an independent database for a benchmark so its backfill cannot define
the refresh scope of a long-lived database.

Receipts count requests read and rows loaded by pass. Replay counts can include the same case
multiple times. Use `database_scope.rows_in_scope` for the distinct stored case count, and
`database_scope.no_location` for the share eligible for nearby queries. The public GitHub
benchmark uploads aggregate receipts only.

For the local unit checks, run `python -m pytest -q`. Real PostGIS tests execute against a
database ending in `_test` via `TEST_DATABASE_URL` and the integration marker. The PostGIS
workflow runs those tests on a disposable Ubuntu runner and can be manually dispatched for the
October validation window.
