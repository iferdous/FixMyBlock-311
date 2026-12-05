# FixMyBlock Philly

A photo-first guide to the right Philly311 category, historical closure times in your ZIP, and similar
public reports nearby.

**Status** · Stage 8 React frontend and MapLibre map ready. Zero-shot OpenCLIP provides suggestions for resident confirmation.

A resident photographs a vehicle on Woodland Avenue and confirms **Abandoned Vehicle** from the
suggestions. FixMyBlock shows the route to the Philadelphia Police Department, the median time to
close for comparable cases with the number of cases behind it, and similar public reports nearby.
The resident finishes the report through the city’s own service. [Philadelphia reporting guidance](https://www.phila.gov/services/streets-sidewalks-alleys/report-a-problem-on-a-city-street-sidewalk-or-alley/report-an-abandoned-vehicle/)

## Planned stack

| Layer | Tool |
| --- | --- |
| Data | Philadelphia CARTO SQL API and PostgreSQL with PostGIS |
| Classification | PyTorch and OpenCLIP ViT-B/32 with LAION-2B weights |
| API | Python, FastAPI, and Pydantic |
| Frontend | React, TypeScript, Vite, and MapLibre GL JS |
| Verification | Ruff, pytest, Vitest, and GitHub Actions |

The baseline covers 60 licence-checked internet photos across six frozen photo labels. Philadelphia field collection is optional for v1. [Photo plan](docs/photo-data-plan.md) · [Labelling guide](ml/LABELLING.md) · [Privacy rules](docs/privacy.md) · [Project budget](docs/budget.md)

## Name check

**FixMyBlock Philly** follows the name of the GitHub repository created for this project. The city
qualifier helps distinguish it from existing projects. The GitHub name scan was run on December 4,
2026. The frontend package is private.

| Candidate | Exact repository name found in GitHub search | Decision |
| --- | --- | --- |
| FixMyBlock | Yes, including civic projects | Keep with the Philly qualifier |
| fixmyblock-philly | None in the search results | Use as the basis for the private frontend package name |
| PhillyFix | None in the search results | Alternative |
| BlockReport | Yes, including unrelated software | Alternative |
| 311Lens | Yes, for NYC 311 analytics | Alternative |
| PotholeLens | None in the search results | Too narrow for the proposed categories |

## Development setup

Use Python 3.11 and Node 24 LTS. Run these commands from the SSK checkout. The environment,
dependency caches, and temporary files will stay on the same drive.

```sh
. ./scripts/ssk-env.sh
nvm use  # If Node is managed by nvm

# First-time setup with an installed Python 3.11.
test -x .venv/bin/python || python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
npm --prefix frontend ci
```

If Python 3.11 is missing from your PATH, use `uv venv --python 3.11 --seed .venv`
after sourcing the script. On the existing SSK, uv is available at
`$FIXMYBLOCK_ROOT/cache/toolchain/uv/bin/uv` and the interpreter is already cached.

Ubuntu CI uses the CPU builds of the same pinned Torch and Torchvision releases. The installation
steps are in the [CI workflow](.github/workflows/ci.yml).
[Workflow reliability and reruns](docs/actions.md)

```sh
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python -m pytest -q
npm --prefix frontend test
npm --prefix frontend run build
```

Run the API from the SSK checkout with `.venv/bin/python -B -m backend.app`.
The [API runbook](docs/api.md) covers PostGIS setup and example requests. Run the
frontend dev server with `npm --prefix frontend run dev`.

## Frontend and map

The Stage 8 web app renders six privacy-reviewed demo photos first alongside JPEG/PNG
upload and mobile camera capture, interactive Top-3 category selection, Philly311 routing,
730-day ZIP wait times with `n`, nearby 200 m / 90-day reports, and a MapLibre GL JS vector
map using OpenFreeMap tiles. When the live API is unavailable, the app displays a
**Saved demo only** badge and loads pre-computed cases from
[the seeded demo dataset](frontend/src/demo-data.json).
[Stage 8 frontend measurements](docs/measurements/frontend-stage8-2026-12-05.md) ·
[Architecture choices](docs/architecture.md)

## Environment

Verified on native Apple Silicon on December 4, 2026.

| Tool | Verified version |
| --- | --- |
| Python | 3.11.18 (arm64) |
| Node / npm | 24.14.0 (arm64) / 11.9.0 |
| Git | 2.39.5 |
| PyTorch / OpenCLIP | 2.15.0 / 4.2.2 |
| Docker | CLI 29.5.2 installed, daemon inactive |

CI checks Python 3.11 and Node 24 on Ubuntu and macOS. Node 24 is the supported LTS line selected
for this scaffold. [Node.js release schedule](https://nodejs.org/en/about/previous-releases)

## Verified history

The initial snapshot contains **426,261 service tickets** and is current through
**November 3, 2026**. The supported categories have **359 ZIP cohorts** with at least
10 eligible closures. The median for potholes in ZIP 19143 is **24.14 days (n=328)**,
compared with **12.04 days citywide (n=8,988)**. [Measured median table](docs/measurements/median-table.json)

The snapshot was loaded and restored on a temporary Ubuntu runner. The SSK contains the
encrypted archive and verified checksum. The public feed ends on the date above, so nearby
results disclose the partial coverage whenever the requested date window extends past it.

See the [architecture overview](docs/architecture.md), the [311 ingest runbook](docs/311-ingest.md),
and the [history methodology and restore instructions](docs/311-history.md).

## Zero-shot photo evaluation

OpenCLIP ViT-B/32 with `laion2b_s34b_b79k` and prompts v1 scored
**96.7% Top-1 (58/60)** and **100% Top-3 (60/60)** on the curated Wikimedia
Commons cohort, with ten photos per category. The single-prompt and ensemble
results tied. On a hosted Linux CPU, model load took **1.86 s** and ensemble
inference took **55.27 ms mean** and **61.37 ms p95** across 66 photos.

All six separate unsupported controls received a supported label. The results
establish a reference for future model and abstention comparisons on held-out
inputs. [Results and errors](docs/measurements/eval-zero-shot-2026-12-04.md) ·
[Evaluation method](docs/zero-shot.md)

## Model selection on an independent test

The frozen OpenCLIP model scored **90.0% Top-1 (27/30)** and **100% Top-3
(30/30)** on a separate locked Commons test. The linear probe scored 83.3%
Top-1 on validation, and the final-layer projection matched the 94.4%
zero-shot validation result. Neither qualified for the locked test.

The experimental rejection rule admitted one of five unsupported test photos
and is disabled for v1. Residents must confirm a suggested category.
[Stage 6 measurements](docs/measurements/train-report-2026-12-05.md) ·
[Study protocol](docs/model-study.md)

## Backend API

The service returns three ranked routes from `POST /classify`. The
`GET /nearby` and `GET /history` endpoints expose data coverage and sample
counts alongside public reports and historical medians. The local OpenAPI
interface is at [Swagger UI](http://127.0.0.1:8000/docs) when the server runs.
[API contract and curl examples](docs/api.md) ·
[Backend measurements](docs/measurements/api-benchmark-2026-12-05.md)

## Field-photo collection

The optional Stage 5 intake is ready for Philadelphia contributor photos.
The workflow checks opt-in permission, privacy review, label agreement, and
scene-disjoint splits. Real field collection remains deferred.
[Field runbook](docs/field-collection.md) ·
[Stages 0–5 audit](docs/stage-0-5-audit.md)
