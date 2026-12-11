"""Protect the external benchmark's labels and positive/control denominators."""

import json
from io import BytesIO
from zipfile import ZipFile

import pytest
from PIL import Image

from .categories import PHOTO_CATEGORIES
from .road_damage_eval import read_scenes, score_scenes


def build_archive(*, omit_image=False, unknown_annotation=False):
    names = ["vlcsnap-1.jpg", "phone-1.jpg", "vlcsnap-2.jpg", "phone-2.jpg"]
    data = {
        "categories": [
            {"id": 15, "name": "Pothole"},
            {"id": 28, "name": "Crack"},
            {"id": 33, "name": "Maintenance Hole"},
        ],
        "images": [{"id": i, "file_name": name} for i, name in enumerate(names, 1)],
        "annotations": [
            {"image_id": 1, "category_id": 15},
            {"image_id": 2, "category_id": 15},
            {"image_id": 2, "category_id": 28},
            {"image_id": 3, "category_id": 28},
            {"image_id": 4, "category_id": 33},
        ],
    }
    if unknown_annotation:
        data["annotations"].append({"image_id": 999, "category_id": 15})
    payload = BytesIO()
    with ZipFile(payload, "w") as archive:
        archive.writestr("data/annotations_coco.json", json.dumps(data))
        for i, name in enumerate(names[:-1] if omit_image else names, 1):
            jpeg = BytesIO()
            with Image.new("RGB", (16, 16), (i * 50,) * 3) as image:
                image.save(jpeg, "JPEG")
            archive.writestr(f"data/images/{name}", jpeg.getvalue())
    return ZipFile(payload)


def test_pothole_rates_keep_mixed_positives_and_each_control_in_scope():
    observed = {
        50: ("pothole", "sidewalk", 0.70),
        100: ("pothole", "sidewalk", 0.55),
        150: ("sidewalk", "pothole", 0.60),
        200: ("pothole", "sidewalk", 0.49),
    }

    def rank(image):
        assert image.mode == "RGB" and not image.getexif()
        first, second, score = observed[image.getpixel((0, 0))[0]]
        return [(first, score), (second, 0.15)] + [
            (label, 0.01) for label in PHOTO_CATEGORIES if label not in {first, second}
        ]

    with build_archive() as archive:
        scenes = read_scenes(archive)
        results = score_scenes(archive, scenes, rank)

    assert results["pothole_present"] == {
        "n": 2,
        "pothole_top1": 2,
        "pothole_top3": 2,
        "pothole_top1_score_at_least_0_50": 2,
        "first_suggestion": {"pothole": 2},
    }
    assert results["no_pothole_annotated"] == {
        "n": 2,
        "pothole_top1": 1,
        "pothole_top3": 2,
        "pothole_top1_score_at_least_0_50": 0,
        "first_suggestion": {"pothole": 1, "sidewalk": 1},
    }
    assert results["pothole_mixed"]["n"] == 1
    assert results["crack_only"]["pothole_top1"] == 0
    assert results["manhole_only"]["pothole_top1"] == 1
    assert results["pothole_present/smartphone"]["n"] == 1


@pytest.mark.parametrize("problem", ["omit_image", "unknown_annotation"])
def test_incomplete_cohorts_fail_without_silently_changing_the_denominator(problem):
    with build_archive(**{problem: True}) as archive, pytest.raises(ValueError, match="image"):
        read_scenes(archive)
