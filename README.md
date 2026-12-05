# FixMyBlock Philly

A photo-first guide to the right Philly311 category, historical closure times in your ZIP, and similar
public reports nearby.

**Status** · Stage 0 scaffold. The feature implementation and measurements start in later stages.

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
