"""Evaluate the shipped photo classifier on the 2025 Zenodo road-damage archive."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from PIL import Image

from backend.app.classify import MODEL_VERSION, load_classifier
from backend.app.config import MIB, Settings
from backend.app.uploads import clean_image

from .categories import PHOTO_CATEGORIES
from .clip import CHECKPOINT_SHA256

DATASET_DOI = "10.5281/zenodo.18528034"
ARCHIVE_MD5 = "317862054545467ff00be611db8ff07e"
EXPECTED_IMAGES = 2009
REVIEW_THRESHOLD = 0.50
LABEL_NAMES = {
    "pothole": "pothole",
    "potholes": "pothole",
    "crack": "crack",
    "cracks": "crack",
    "manhole": "manhole",
    "manholes": "manhole",
    "maintenance hole": "manhole",
    "maintenance holes": "manhole",
}
Ranking = list[tuple[str, float]]


@dataclass(frozen=True)
class Scene:
    file: str
    labels: frozenset[str]

    @property
    def camera(self) -> str:
        if PurePosixPath(self.file).name.lower().startswith("vlcsnap"):
            return "gopro"
        return "smartphone"

    @property
    def cohort(self) -> str:
        if len(self.labels) == 1:
            return f"{next(iter(self.labels))}_only"
        return "pothole_mixed" if "pothole" in self.labels else "crack_and_manhole"


def read_scenes(archive: ZipFile) -> list[Scene]:
    annotation = [
        entry
        for entry in archive.infolist()
        if PurePosixPath(entry.filename).name == "annotations_coco.json"
    ]
    if len(annotation) != 1 or annotation[0].file_size > 16 * MIB:
        raise ValueError(f"Expected one bounded COCO annotation file, found {len(annotation)}.")
    data = json.loads(archive.read(annotation[0]))
    categories = {row["id"]: LABEL_NAMES[row["name"].strip().lower()] for row in data["categories"]}
    if len(categories) != 3 or set(categories.values()) != {"pothole", "crack", "manhole"}:
        raise ValueError("The COCO category map does not match the published taxonomy.")

    by_id = {row["id"]: PurePosixPath(row["file_name"]).name for row in data["images"]}
    if len(by_id) != len(data["images"]) or len(set(by_id.values())) != len(by_id):
        raise ValueError("The COCO image IDs and filenames must be unique.")

    files = {}
    for member in archive.infolist():
        path = PurePosixPath(member.filename)
        if "images" not in path.parts[:-1] or path.suffix.lower() not in {".jpeg", ".jpg"}:
            continue
        if path.name in files or member.file_size > 4 * MIB:
            raise ValueError("Expected unique JPEGs within the benchmark upload size.")
        files[path.name] = member.filename

    labels = defaultdict(set)
    for row in data["annotations"]:
        if row["image_id"] not in by_id:
            raise ValueError("COCO annotation points to an unknown image.")
        labels[row["image_id"]].add(categories[row["category_id"]])
    if set(by_id) != set(labels) or set(by_id.values()) != set(files):
        raise ValueError("Every source image must have known labels and a matching JPEG.")
    return [
        Scene(files[filename], frozenset(labels[image_id]))
        for image_id, filename in sorted(by_id.items(), key=lambda entry: entry[1])
    ]


def score_scenes(
    archive: ZipFile, scenes: list[Scene], rank: Callable[[Image.Image], Ranking]
) -> dict:
    cohorts = defaultdict(Counter)
    guesses = defaultdict(Counter)
    categories = set(PHOTO_CATEGORIES)
    for scene in scenes:
        with clean_image(BytesIO(archive.read(scene.file)), "image/jpeg") as image:
            ranking = rank(image)
        order = [key for key, _ in ranking]
        if len(order) != len(categories) or set(order) != categories:
            raise ValueError("The classifier returned a different photo taxonomy.")
        top_label, top_score = ranking[0]
        group = "pothole_present" if "pothole" in scene.labels else "no_pothole_annotated"
        for key in (group, scene.cohort, f"{group}/{scene.camera}"):
            counts = cohorts[key]
            counts["n"] += 1
            counts["pothole_top1"] += top_label == "pothole"
            counts["pothole_top3"] += "pothole" in order[:3]
            counts["pothole_top1_score_at_least_0_50"] += (
                top_label == "pothole" and top_score >= REVIEW_THRESHOLD
            )
            guesses[key][top_label] += 1

    return {
        group: dict(counts) | {"first_suggestion": dict(guesses[group])}
        for group, counts in sorted(cohorts.items())
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()

    with args.archive.open("rb") as source:
        md5 = hashlib.file_digest(source, lambda: hashlib.md5(usedforsecurity=False)).hexdigest()
        if md5 != ARCHIVE_MD5:
            raise ValueError("The archive does not match the checksum published by Zenodo.")
        source.seek(0)
        sha256 = hashlib.file_digest(source, "sha256").hexdigest()

    with ZipFile(args.archive) as archive:
        scenes = read_scenes(archive)
        if len(scenes) != EXPECTED_IMAGES:
            raise ValueError("The archive does not cover the complete published cohort.")
        classifier = load_classifier(Settings(model_path=args.checkpoint))
        if classifier is None:
            raise RuntimeError("The pinned production classifier could not load.")
        results = score_scenes(archive, scenes, classifier.rank)

    receipt = {
        "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "revision": args.revision,
        "dataset": {
            "doi": DATASET_DOI,
            "license": "CC-BY-4.0",
            "archive_sha256": sha256,
            "n": len(scenes),
        },
        "model": MODEL_VERSION,
        "checkpoint_sha256": CHECKPOINT_SHA256,
        "review_threshold": REVIEW_THRESHOLD,
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
