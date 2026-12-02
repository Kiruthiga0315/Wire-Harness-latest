"""Isolated synthetic software fixtures. Never include these in factory analysis."""
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
from PIL import Image
from pydantic import ValidationError
import pytest

from app.dataset.annotation_io import export_image, import_labelme
from app.dataset.benchmark import benchmark_row
from app.dataset.characterize import scan
from app.dataset.evaluate import EvaluationConfig, Prediction, evaluate
from app.dataset.ingest import decode_record, image_quality, open_source, private_directory
from app.dataset.metrics import classification, mask_metrics, matching, measurements, topology
from app.dataset.records import (
    Annotation, Evidence, Feature, Geometry, Identity, Reference, SplitConfiguration, initial_records,
    partition, validate_annotations,
)

ID = "a" * 64
APPROVAL = Evidence(source="isolated test fixture", reviewer="test reviewer", approval_record="test approval")


def png(value=192):
    with BytesIO() as stream:
        Image.new("RGB", (24, 20), (value,) * 3).save(stream, format="PNG")
        return stream.getvalue()


def manifest_for(*ids):
    return {"schema_version": 1, "images": [
        {"image_id": key, "decode_status": "DECODED", "width": 24, "height": 20, "gain_group": "6Gain",
         "member": f"{i}.png", "capture_timestamp": None, "sha256": str(i), "source_id": "test"}
        for i, key in enumerate(ids)
    ]}


@pytest.mark.parametrize("member", ["../frame.png", "/absolute.png", "C:/frame.png", "dir\\frame.png"])
def test_archive_rejects_unsafe_member(tmp_path, member):
    archive = tmp_path / "dataset.zip"
    with ZipFile(archive, "w") as output:
        output.writestr(member, png())
    with pytest.raises(ValueError, match="unsafe"):
        with open_source(archive):
            pass


def test_expansion_budget_and_oversized_image(tmp_path, monkeypatch):
    archive = tmp_path / "test.zip"
    with ZipFile(archive, "w") as output:
        output.writestr("test.png", png())
    monkeypatch.setattr("app.dataset.ingest.MAX_UPLOAD_BYTES", 5)
    with open_source(archive) as (_, members):
        _, _, payload, error = next(members)
        assert payload is None and "limit" in error
    monkeypatch.setattr("app.dataset.ingest.MAX_CENTRAL_BYTES", 1)
    with pytest.raises(ValueError, match="budget"):
        with open_source(archive):
            pass


def test_archive_index_is_deterministic_and_distinguishes_duplicates(tmp_path):
    source = tmp_path / "Images 6Gain.zip"
    destination = private_directory(tmp_path / "results")
    converted = BytesIO()
    with Image.open(BytesIO(png())) as image:
        image.save(converted, format="PNG", compress_level=0)
    with ZipFile(source, "w") as archive:
        archive.writestr("original.png", png())
        archive.writestr("same-bytes.png", png())
        archive.writestr("same-pixels.png", converted.getvalue())
        archive.writestr("broken.jpg", b"not JPEG")
        archive.writestr("__MACOSX/._original.png", b"sidecar")
        archive.writestr("notes.txt", b"fixture")
    scan([source, source], destination, 20, .05)
    original = {p.name: p.read_bytes() for p in destination.iterdir()}
    scan([source], destination, 20, .05)
    assert original == {p.name: p.read_bytes() for p in destination.iterdir()}
    manifest = json.loads(original["manifest.json"])
    assert len(manifest["sources"]) == 1
    assert manifest["sources"][0]["sha256"] == sha256(source.read_bytes()).hexdigest()
    assert manifest["sources"][0]["excluded_entries"] == 2
    rows = {r["member"]: r for r in manifest["images"]}
    assert len({r["image_id"] for r in rows.values()}) == 4
    assert rows["broken.jpg"]["decode_status"] == "FAILED"
    row = rows["original.png"]
    assert row["sha256"] == sha256(png()).hexdigest()
    assert (row["format"], row["width"], row["height"], row["channels"], row["bit_depth"]) == ("PNG", 24, 20, 3, 8)
    assert row["gain_group"] == "6Gain" and row["metadata_provenance"]["gain_group"] == "source_name_label"
    assert not row["exif"] and row["capture_timestamp"] is None and row["orientation"] is None
    dup = json.loads(original["similarity.json"])
    assert len(dup["byte_identical"][0]["image_ids"]) == 2
    assert len(dup["pixel_identical"][0]["image_ids"]) == 3
    assert dup["candidates"] == []


def test_exif_orientation_uses_station_coordinates():
    stream = BytesIO()
    exif = Image.Exif()
    exif[274] = 6
    exif[36867] = "2000:01:02 03:04:05"
    Image.new("RGB", (24, 20)).save(stream, format="JPEG", exif=exif)
    payload = stream.getvalue()
    row, image = decode_record({"source_id": ID, "gain_group": None}, "example.jpg", len(payload), payload, None)
    assert (row["raw_width"], row["raw_height"], row["width"], row["height"]) == (24, 20, 20, 24)
    assert row["orientation"] == 6 and row["capture_timestamp"] == "2000:01:02 03:04:05"
    assert image.shape == (24, 20, 3)


def test_directory_discovery_and_private_path(tmp_path):
    source = tmp_path / "7Gain"
    source.mkdir()
    (source / "frame.PNG").write_bytes(png())
    (source / "external.png").symlink_to(source / "frame.PNG")
    with open_source(source) as (meta, members):
        assert meta["sha256"] is None and meta["gain_group"] == "7Gain"
        assert [name for name, *_ in members] == ["frame.PNG"]
    with pytest.raises(ValueError, match="separate"):
        scan([source], private_directory(source / "derived"), 20, 0)
    repo = tmp_path / "project"
    (repo / ".git").mkdir(parents=True)
    with pytest.raises(ValueError, match="outside Git"):
        private_directory(repo / "tracked")
    assert private_directory(repo / "data/phase01-private").is_dir()


def test_uniform_quality_metrics():
    image = np.full((32, 32, 3), 255, np.uint8)
    values, histogram, channels, _ = image_quality(image)
    assert values["mean_luma"] == values["median_luma"] == 255
    assert values["bright_fraction"] == values["highlight_clip_fraction"] == values["saturated_channel_fraction"] == 1
    assert values["dynamic_range"] == values["laplacian_variance"] == values["edge_density"] == 0
    assert values["median_filter_residual_mae"] == 0
    assert histogram[-1] == channels["red"]["histogram"][-1] == 1024


def test_annotation_state_provenance_and_coordinate_validation():
    point = Geometry(kind="point", coordinates=[[23.9, 19]])
    provisional = Feature(feature_id="p", annotation_type="physical_terminal", geometry=point,
                          state="PROVISIONAL", origin="ALGORITHM_PROPOSAL")
    Annotation(image_id=ID, width=24, height=20, features=[provisional])
    with pytest.raises(ValidationError, match="independent human"):
        Feature(feature_id="p", annotation_type="physical_terminal", geometry=point,
                state="VERIFIED", visibility="VISIBLE", origin="ALGORITHM_PROPOSAL", evidence=APPROVAL)
    with pytest.raises(ValidationError, match="outside"):
        Annotation(image_id=ID, width=23, height=20, features=[provisional])
    with pytest.raises(ValidationError, match="coverage"):
        Annotation(image_id=ID, width=24, height=20, features=[provisional],
                   coverage={"physical_terminal": "VERIFIED"}, coverage_evidence={"physical_terminal": APPROVAL})
    with pytest.raises(ValueError, match="dimensions"):
        validate_annotations({"schema_version": 1, "records": [
            Annotation(image_id=ID, width=25, height=20).model_dump(),
        ]}, manifest_for(ID))


def test_labelme_export_and_import_stay_provisional(tmp_path):
    source = tmp_path / "images"
    source.mkdir()
    (source / "image.png").write_bytes(png())
    dest = private_directory(tmp_path / "private")
    scan([source], dest, 0, 0)
    manifest = json.loads((dest / "manifest.json").read_text())
    key = manifest["images"][0]["image_id"]
    target = export_image(manifest, key, dest)
    with Image.open(target) as image:
        assert image.size == (24, 20)
    doc = {"imagePath": target.name, "imageWidth": 24, "imageHeight": 20,
           "shapes": [{"shape_type": "point", "label": "graph_node", "points": [[1, 1]]}]}
    assert import_labelme(doc, key, manifest).features[0].state == "PROVISIONAL"
    with pytest.raises(ValueError, match="unchanged dimensions"):
        import_labelme(doc | {"imageWidth": 23}, key, manifest)


def test_identity_split_groups_are_transitive_and_reproducible():
    keys = [c * 64 for c in "abcde"]
    manifest = manifest_for(*keys)
    initial, annotations = initial_records(manifest)
    assert initial[0]["specimen_id"] is None and initial[0]["verification"] == "UNKNOWN"
    assert annotations[0]["coverage"]["harness_foreground"] == "UNANNOTATED"
    with pytest.raises(ValidationError, match="reviewer"):
        Identity(image_id=keys[0], specimen_id="specimen", verification="VERIFIED")
    reviewed = [
        Identity(image_id=key, specimen_id=specimen, capture_session_id=session,
                 verification="VERIFIED", evidence=APPROVAL)
        for key, specimen, session in zip(keys, ["a", "a", "b", "c"], ["s1", "s2", "s2", "s3"])
    ]
    config = SplitConfiguration(seed="unit-test", development=1, validation=0, locked_final=1,
                                approval_record="test approval")
    first = partition(manifest, reviewed, config)
    assert first == partition(manifest, reviewed[::-1], config)
    by_id = {row["image_id"]: row["role"] for row in first["assignments"]}
    assert by_id[keys[0]] == by_id[keys[1]] == by_id[keys[2]]
    assert by_id[keys[3]] != by_id[keys[0]]
    assert by_id[keys[4]] == "UNASSIGNED"
    assert partition(manifest, [], None)["counts"] == {"UNASSIGNED": 5}
    with pytest.raises(ValueError, match="exceed"):
        partition(manifest, reviewed, config, [[keys[3], keys[4]]])


def test_reference_approval_requires_evidence():
    with pytest.raises(ValidationError, match="signed"):
        Reference(reference_id="unit-test", sha256=ID, source="unit-test",
                  document_type="handwritten_measurements", approval_status="APPROVED")


def test_benchmark_records_input_and_engine_failure():
    record = {"image_id": ID, "gain_group": None, "sha256": sha256(png()).hexdigest(), "member": "sample.png"}

    class Failure:
        def inspect_harness(self, image, config):
            raise RuntimeError("failure injected by unit test")

    assert benchmark_row(record, None, Failure(), {}, "source missing")["error"] == "source missing"
    failed = benchmark_row(record, png(), Failure(), {})
    assert failed["processing_status"] == "FAILED" and failed["error_type"] == "RuntimeError"
    assert "differ" in benchmark_row(record, png(200), Failure(), {})["error"]


def test_mathematical_evaluation_metrics():
    result = mask_metrics(np.array([[True, True, False], [False, False, True]]),
                          np.array([[True, False, True], [False, False, True]]))
    assert result == {"tp": 2, "fp": 1, "fn": 1, "tn": 2, "iou": .5, "dice": 2 / 3,
                      "precision": 2 / 3, "recall": 2 / 3, "false_foreground_rate": 1 / 3}
    empty = np.zeros((2, 2), dtype=bool)
    assert mask_metrics(empty, empty)["iou"] is None
    stats = matching([[0, 0], [2, 0]], [[1, 0], [0, 0]], 1)
    assert stats["matched"] == 2 and stats["mean_error_px"] == .5
    stats = topology([[0, 0], [2, 0], [10, 0]], [[2, 0], [0, 0]],
                     [[0, 1], [1, 2]], [[0, 1]], 0)
    assert stats["edge_precision"] == .5 and stats["unresolved_predicted_edges"] == 1
    stats = measurements([3, 0], [1, 2])
    assert stats == {"absolute_errors": [2, 2], "mae": 2, "rmse": 2, "bias": 0,
                     "absolute_relative_errors": [2, 1]}
    assert measurements([1], [0])["absolute_relative_errors"] == [None]
    stats = classification(["GREEN", "UNKNOWN", "GREEN", "GREEN"], ["GREEN", "GREEN", "AMBIGUOUS", "BLUE"])
    assert stats["unknown_predictions"] == stats["excluded_references"] == 1
    assert stats["per_class"]["GREEN"] == {"precision": .5, "recall": .5}


def test_evaluation_requires_independent_coverage_and_matches_explicit_empty_mask():
    prediction = Prediction(image_id=ID, foreground_rle=[480], points={"physical_terminal": []})
    manifest = manifest_for(ID)
    empty = Annotation(image_id=ID, width=24, height=20)
    assert evaluate(manifest, [empty], [prediction], EvaluationConfig())["status"] == "NOT_EVALUATED"
    empty_mask = Feature(feature_id="mask", annotation_type="harness_foreground",
                         geometry=Geometry(kind="mask_rle", counts=[480]), evidence=APPROVAL,
                         state="VERIFIED", visibility="VISIBLE")
    verified = Annotation(image_id=ID, width=24, height=20, features=[empty_mask],
                          coverage={"harness_foreground": "VERIFIED"},
                          coverage_evidence={"harness_foreground": APPROVAL})
    result = evaluate(manifest, [verified], [prediction], EvaluationConfig())
    assert result["status"] == "EVALUATED"
    assert result["domains"]["segmentation"]["results"][0]["tn"] == 480
    assert result["domains"]["localization"]["status"] == "NOT_EVALUATED"
