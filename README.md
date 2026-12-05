# FixMyBlock Philly

A photo-first guide to the right Philly311 category, historical closure times in your ZIP, and similar
public reports nearby.

**Status** · Stage 1 ingest and refresh verified on an off-Mac PostGIS benchmark. Persistent history awaits the database destination decision.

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
| Frontend | React, TypeScript, and Vite |
| Verification | Ruff, pytest, Vitest, and GitHub Actions |

The first baseline uses licence-checked internet photos. Local photo collection is a later option.
See [privacy rules](docs/privacy.md) and the [project budget](docs/budget.md).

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
project_root="$(cd .. && pwd -P)"
export TMPDIR="$project_root/tmp"
export PIP_CACHE_DIR="$project_root/cache/pip"
export RUFF_CACHE_DIR="$project_root/cache/ruff"
export npm_config_cache="$project_root/cache/npm"
mkdir -p "$TMPDIR"

python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
npm --prefix frontend ci
```

Ubuntu CI uses the CPU builds of the same pinned Torch and Torchvision releases. The installation
steps are in the [CI workflow](.github/workflows/ci.yml).

```sh
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python -m pytest -q
npm --prefix frontend test
npm --prefix frontend run build
```

Use `npm --prefix frontend run dev` for the frontend and
`.venv/bin/python -m uvicorn app.main:app --app-dir backend` for the API scaffold.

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

The Stage 1 PostGIS setup needs a compute and storage choice. Hosted PostGIS suits off-Mac data
processing if a remote database copy is approved. A separate machine with access to the SSK is
the option for SSK-only persistence. Docker Desktop on the Mac requires an active daemon and
its VM disk location would need to be checked before using it.

See the [architecture and directory overview](docs/architecture.md) and the [311 ingest runbook and benchmark](docs/311-ingest.md).
