"""Exercise the split CLI and test protection around its private output bundle."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from ml import photo_split
from ml.photo_manifest import LABEL_FIELDS, SCENE_FIELDS
from ml.photo_split import publish_split, verify_test_lock
from ml.test_datasets import synthetic_labels
from ml.test_photo_manifest import write_csv

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def input_files(tmp_path):
    labels, groups = synthetic_labels()
    manifest = write_csv(tmp_path / "labels.csv", LABEL_FIELDS, labels)
    sidecar = write_csv(
        tmp_path / "groups.csv",
        SCENE_FIELDS,
        [{"photo_id": photo_id, "group_id": group_id} for photo_id, group_id in groups.items()],
    )
    return manifest, sidecar


def test_cli_creates_and_verifies_the_expected_private_files(input_files, tmp_path):
    manifest, sidecar = input_files
    bundle = tmp_path / "split-v1"
    command = [sys.executable, "-m", "ml.photo_split"]
    published = subprocess.run(
        [
            *command,
            "split",
            "--manifest",
            str(manifest),
            "--scene-groups",
            str(sidecar),
            "--output",
            str(bundle),
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    receipt = json.loads(published.stdout)
    assert receipt == json.loads((bundle / "photo-split.json").read_text())
    assert receipt["seed"] == 42
    assert receipt["actual_counts"] == {"train": 140, "val": 30, "test": 30}
    assert receipt["scenes_by_split"] == {"train": 140, "val": 30, "test": 30, "ambiguous": 0}
    assert set(path.name for path in bundle.iterdir()) == {
        "train.csv",
        "val.csv",
        "test.csv",
        "ambiguous.csv",
        "scene_groups.csv",
        "test-exclusions.csv",
        "test.lock.json",
        "photo-split.json",
    }
    assert (bundle / "test-exclusions.csv").read_text() == "photo_id,reason,date\n"
    assert "FMB-" not in (bundle / "photo-split.json").read_text()

    verified = subprocess.run(
        [*command, "verify", str(bundle)], cwd=ROOT, text=True, capture_output=True, check=True
    )
    assert "matches its lock" in verified.stdout


def test_can_record_exclusions_while_preserving_original_test_bytes(input_files, tmp_path):
    bundle = tmp_path / "split-v1"
    publish_split(*input_files, bundle)
    manifest = bundle / "test.csv"
    original = manifest.read_bytes()
    with (bundle / "test-exclusions.csv").open("a", encoding="utf-8") as log:
        log.write("FMB-001,synthetic label audit,2026-12-04\n")
    verify_test_lock(bundle)
    assert manifest.read_bytes() == original

    manifest.write_bytes(original + b"\n")
    with pytest.raises(ValueError, match="differs from its lock"):
        verify_test_lock(bundle)


def test_parallel_publishers_cannot_replace_the_winning_bundle(input_files, tmp_path):
    bundle = tmp_path / "split-v1"

    def attempt(_: int) -> str:
        try:
            publish_split(*input_files, bundle)
        except FileExistsError:
            return "already_exists"
        return "published"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = sorted(pool.map(attempt, range(2)))
    assert outcomes == ["already_exists", "published"]
    verify_test_lock(bundle)
    assert not list(tmp_path.glob(".photo-split-*"))


def test_failed_publication_leaves_no_partial_bundle_and_can_retry(
    input_files, tmp_path, monkeypatch
):
    bundle = tmp_path / "split-v1"
    write_json = photo_split._write_json

    def interrupted_write(path: Path, data: dict) -> None:
        if path.name == "test.lock.json":
            raise OSError("synthetic write failure")
        write_json(path, data)

    with monkeypatch.context() as scoped:
        scoped.setattr(photo_split, "_write_json", interrupted_write)
        with pytest.raises(OSError, match="synthetic write failure"):
            publish_split(*input_files, bundle)

    assert not bundle.exists()
    assert not list(tmp_path.glob(".photo-split-*"))
    publish_split(*input_files, bundle)
    verify_test_lock(bundle)
