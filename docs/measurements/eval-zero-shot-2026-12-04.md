# FixMyBlock zero-shot baseline

Measured 2026-12-04 with `ViT-B-32` and `laion2b_s34b_b79k` using prompts `v1`.

The baseline contains **60 manually reviewed photos** from 60 scenes. The source counts and exact checkpoint are in the JSON receipt.

| Method | Top-1 | Top-3 |
| --- | ---: | ---: |
| Single prompt | 96.7% (58/60) | 100.0% (60/60) |
| Ensemble | 96.7% (58/60) | 100.0% (60/60) |

## Ensemble by category

| Actual category | n | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| Pothole Repair | 10 | 100.0% | 90.0% | 94.7% |
| Abandoned Vehicle | 10 | 90.9% | 100.0% | 95.2% |
| Graffiti Removal | 10 | 100.0% | 100.0% | 100.0% |
| Illegal Dumping | 10 | 100.0% | 90.0% | 94.7% |
| Street Light Outage | 10 | 100.0% | 100.0% | 100.0% |
| Dangerous Sidewalk | 10 | 90.9% | 100.0% | 95.2% |

## Ensemble confusion matrix

Rows are actual categories. Columns are Top-1 predictions.

| Actual / predicted | Pothole Repair | Abandoned Vehicle | Graffiti Removal | Illegal Dumping | Street Light Outage | Dangerous Sidewalk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pothole Repair | 9 | 0 | 0 | 0 | 0 | 1 |
| Abandoned Vehicle | 0 | 10 | 0 | 0 | 0 | 0 |
| Graffiti Removal | 0 | 0 | 10 | 0 | 0 | 0 |
| Illegal Dumping | 0 | 1 | 0 | 9 | 0 | 0 |
| Street Light Outage | 0 | 0 | 0 | 0 | 10 | 0 |
| Dangerous Sidewalk | 0 | 0 | 0 | 0 | 0 | 10 |

## Most frequent ensemble errors

- Illegal Dumping → Abandoned Vehicle (1)
- Pothole Repair → Dangerous Sidewalk (1)

## Unsupported controls

The ensemble forced a supported label for each of 6 unsupported controls (Street Light Outage 3, Dangerous Sidewalk 3). These results are outside the accuracy denominator.

## CPU latency

On x86_64 Linux with 2 Torch threads, checkpoint verification and model load took 1.86 s. First-photo inference took 65.0 ms. After prompt encoding, image preparation, encoding, and ensemble ranking averaged 55.3 ms per photo, with p95 61.4 ms (n=66).

The samples are a small selected public cohort. The scores depend on the candidate labels and should be displayed as uncalibrated match scores.
