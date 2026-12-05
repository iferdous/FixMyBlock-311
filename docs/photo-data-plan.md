# Photo data plan

## Category decision

Freeze six photo labels under `philly-photo-v1`. The ID in the first column goes in the
photo manifest and matches `routing.category_id`. The city labels and agencies come
from the verified routing CSV. The counts use the Stage 2 two-year request cohort
through November 3, 2026. Closed n is the eligible sample for the citywide closure
median. [Philly311 routes](../pipeline/routing.csv) · [Measured closure cohorts](measurements/median-table.json)

| Photo label ID | Philly311 label | Route agency | Requests | Closed n |
| --- | --- | --- | ---: | ---: |
| `pothole` | Pothole Repair | Department of Streets | 9,294 | 8,988 |
| `abandoned_vehicle` | Abandoned Vehicle | Philadelphia Police Department | 42,721 | 18,821 |
| `graffiti` | Graffiti Removal | Community Life Improvement Program | 12,872 | 12,756 |
| `illegal_dumping` | Illegal Dumping | Department of Sanitation | 36,468 | 36,270 |
| `streetlight` | Street Light Outage | Department of Streets | 10,659 | 9,909 |
| `sidewalk` | Dangerous Sidewalk | Department of Streets | 5,439 | 5,269 |

The eight-label option had two additional well-supported civic routes. Rubbish Collection
had 46,535 requests and 46,297 eligible closures. Vacant Lot had 11,785 requests and 10,531
eligible closures. Keep both available as civic routes for users who can supply context.
A missed pickup requires the collection schedule and timing. A photo of trash or weeds
typically leaves vacancy and the lot-maintenance route uncertain. Six labels let the baseline
concentrate on the visible issue and reserve those two decisions for resident input.

Abandonment, outage, authorization of graffiti, and dumping still depend on context.
The model supplies a shortlist of possible routes. The guide records which evidence is
enough for an evaluation label, when to ask the resident, and when to set a photo aside.
