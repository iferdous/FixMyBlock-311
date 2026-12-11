# Stage 11 open-data road challenge

Measured December 11, 2026 on the shipped OpenCLIP ViT-B/32 checkpoint and v1
prompts. The benchmark scored every image in Giordani et al.'s **Road Damage
Dataset: Potholes, Cracks and Manholes**, Zenodo version 2, CC BY 4.0. Its road
images were captured around Rome and Sacrofano in February and March 2025,
after the pinned checkpoint revision. The authors blurred identifiable faces
and plates. [Dataset](https://zenodo.org/records/18528034) ·
[Study and annotation method](https://pmc.ncbi.nlm.nih.gov/articles/PMC13181123/) ·
[Pinned checkpoint](https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K/tree/1a25a446712ba5ee05982a381eed697ef9b435cf)

## Results

| Source labels | Photos | Pothole first | Pothole in top three |
| --- | ---: | ---: | ---: |
| Pothole annotated | 795 | 56.7% (451/795) | 97.4% (774/795) |
| No pothole annotated | 1,214 | 63.3% (768/1,214) | 98.1% (1,191/1,214) |
| Crack only | 691 | 61.6% (426/691) | 97.4% (673/691) |
| Manhole only | 352 | 67.3% (237/352) | 99.1% (349/352) |
| Crack and manhole | 171 | 61.4% (105/171) | 98.8% (169/171) |

The highest-ranked category was pothole more often in the lookalike controls
than in images with an annotated pothole. The top three were almost always
populated with pothole in both groups. Among the controls ranked as pothole
first, **93.9% (721/768)** had a match score of at least **0.50**, clearing the
interface's low-score warning threshold. The warning threshold gives weak
protection against these lookalikes.

Within annotated potholes, the model ranked pothole first on **78.2% (68/87)**
of smartphone images and **54.1% (383/708)** of GoPro images. These are descriptive
subgroups. Device, framing, capture setting, and cohort composition vary
together. The smartphone control group contains only
15 images.

The earlier curated Commons result remains **90.0% Top-1 (27/30)** across six
photo classes. This challenge tests a narrower road-surface question with a
different image mix. It covers model discrimination on these road images.
Accuracy for resident photos, user routing agreement, and use of the official
311 link remain unmeasured. [Locked Commons test](train-report-2026-12-05.md)

## Reproduce and interpret

- A positive image had at least one pothole annotation. Controls had only
  crack or manhole annotations, including images with both. The reported
  rates describe this archive. The prevalence and selection of its road
  scenes limit any inference about real report traffic.
- The runner used the production image sanitizer and all six photo labels.
  It scored full source photos with the shipped transform, prompts, and
  checkpoint. Annotation coordinates supplied no crop or inference feature.
  The app requires a resident to choose the category before filing through
  the city's service.
- The public archive and model were read in temporary hosted CPU storage.
  The workflow published only aggregate results. The aggregate receipt is
  also archived on the SSK.
- Keep this cohort as a fixed comparison. If the model later gets an
  uncertainty or abstention rule, fit its threshold on separate development
  data and verify the result on fresh road scenes.

[Aggregate JSON](stage11-road-damage-2026-12-11.json) ·
[Hosted evaluation](https://github.com/iferdous/FixMyBlock-311/actions/runs/48896195666) ·
[Workflow](../../.github/workflows/road-damage-eval.yml)
