# FixMyBlock Stages 0–12 audit

Reviewed December 7, 2026 against the SSK handoff and the canonical repository.
The records below distinguish implementation tests, research measurements, and
resident evidence.

| Stage | Evidence and outstanding gates |
| --- | --- |
| 0 · Environment | The authoritative checkout, archived inputs and caches are on the SSK. Public source, MIT license, configuration template, budget and privacy documentation live in GitHub. Hosted Linux and macOS CI passed on the deployment candidate. [Setup](../README.md#try-it-yourself) · [CI](https://github.com/iferdous/FixMyBlock-311/actions/runs/47932596567) |
| 1 · 311 ingest | The recorded CARTO audit counted 5,989,519 rows, including 3,410,200 information requests. The two-year service-ticket snapshot contains 426,261 cases. A verified replay and the first production database refresh wrote zero changes. [Ingest audit](311-ingest.md) · [Source receipt](measurements/carto-source-audit.json) |
| 2 · Closure times and nearby reports | The 730-day window has 359 eligible ZIP/category cohorts and 18 sparse cohorts. The worked pothole ZIP 19143 query returned 24.14 days from 328 closures versus 12.04 citywide from 8,988. The PostGIS benchmark records exact distance, radius comparisons and exclusions. [Median receipt](measurements/median-table.json) · [Spatial benchmark](measurements/history-benchmark.json) |
| 3 · Photo data plan | Six visual labels and two context-only routes have source-backed routing. Seed 42, scene-disjoint partitions, a locked test and documented review protect the evaluation. [Photo plan](photo-data-plan.md) · [Labelling guide](../ml/LABELLING.md) · [Privacy](privacy.md) |
| 4 · Baseline | Pinned OpenCLIP ViT-B/32 scored 58/60 Top-1 and 60/60 Top-3 on curated Commons images. It assigned a supported class to all six unsupported controls. The receipt records the full prompt comparison, exclusions and timing. [Baseline](measurements/eval-zero-shot-2026-12-04.md) |
| 5 · Field photos | The handoff explicitly defers self-collected Philly photos. The synthetic intake, consent checks and split rehearsal passed. Real field collection, label agreement and a real privacy spot-check remain open. [Intake audit](stage-0-5-audit.md#stage-5--optional-field-cohort) |
| 6 · Model decision | The frozen classifier stayed after the linear probe and projection fit failed the validation improvement gate. The independent locked Commons test scored 27/30 Top-1 and 30/30 Top-3. Resident confirmation is required. [Model study](measurements/train-report-2026-12-05.md) |
| 7 · API | The photo, history and nearby contracts have tests for safe uploads and metadata stripping, bounded rate limiting and schema validation. Hosted benchmark receipts cover Linux with actual PostGIS and separate Apple Silicon inference. The candidate adds snapshot-aware readiness and a true citywide fallback. [API](api.md) · [Hosted benchmark](measurements/api-benchmark-2026-12-05.md) |
| 8 · Frontend and map | All six saved cases worked on the public Vercel site, including top three, 311 handoff, history and nearby context. The 375 px smoke check put answers above the MapLibre map. The smoke suite also supports live text, phone-sized upload and API outage checks. [Existing Stage 8 evidence](measurements/frontend-stage8-2026-12-05.md) |
| 9 · Link-out and text | Philly311's form still returned HTTP 200 on December 7. The documented flow copies the official category and opens the city's form. The separate text matcher scored 20/20 on hand-written descriptions. [Handoff evidence](link-out.md) · [Text evaluation](measurements/eval-text-2026-12-05.md) |
| 10 · Scoreboard | The 10-ZIP sample was 78/80 eligible pairs. The scoreboard links measurements and labels unsupported inputs, field accuracy and pilot results as open. [Scoreboard](scoreboard.md) · [ZIP sample](measurements/zip-coverage-2026-12-05.json) |
| 11 · Pilot | The intake protocol, optional feedback and manual log templates exist. The two-week resident pilot has no completed observation record or recruitment counts. The public project is a preview until a real pilot supplies that evidence. [Pilot runbook](pilot/README.md) |
| 12 · Hosting | The public Vercel project is linked to `iferdous/FixMyBlock-311`. The pinned model loaded on a protected Hobby preview. Neon Free restored 426,261 historical tickets into PostGIS and passed the first manual refresh. Public end-to-end cutover and its verification are recorded separately as they finish. [Operations](ops.md) · [Restore](https://github.com/iferdous/FixMyBlock-311/actions/runs/47933052278) · [First refresh](https://github.com/iferdous/FixMyBlock-311/actions/runs/47933311573) |

The source's latest requested and updated timestamps were November 3, 2026 on
December 7. Scheduled refresh and a current application release cannot advance
the city's publication watermark. The interface shows the source date next to
its estimates and nearby reports.
