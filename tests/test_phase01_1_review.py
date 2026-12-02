"""Synthetic fixtures for Phase 01.1 software behavior only."""
import cv2
import numpy as np
import pytest
from pydantic import ValidationError

from app.dataset.annotation_io import import_labelme, mask_runs
from app.dataset.mask_review import REQUIRED_COVERAGE, analyze_stages, score_review
from app.dataset.metrics import unpack_mask
from app.dataset.records import Annotation, Evidence, Feature, Geometry
from app.dataset.review_selection import identity_queue, select_images
from app.services.harness_segmentation_service import HarnessSegmentationService


KEYS = [letter * 64 for letter in "abcdef"]
APPROVAL = Evidence(source="synthetic unit fixture", reviewer="unit reviewer", approval_record="unit approval")


def manifest():
    return {"images": [{"image_id": key, "gain_group": f"{6 + i // 2}Gain", "width": 24, "height": 20,
                        "decode_status": "DECODED"} for i, key in enumerate(KEYS)]}


def polygon(kind, coords, feature_id=None, **kwargs):
    return Feature(feature_id=feature_id or kind, annotation_type=kind,
                   geometry=Geometry(kind="polygon", coordinates=coords), **kwargs)


def test_labelme_source_coordinate_mapping_foreground_and_holes():
    key = KEYS[0]
    doc = {"imagePath": f"{key}.png", "imageWidth": 24, "imageHeight": 20, "shapes": [
        {"label": "inspection_roi", "shape_type": "polygon", "points": [[0, 0], [20, 0], [20, 19], [0, 19]]},
        {"label": "frame_boundary_wire", "shape_type": "line", "points": [[0, 4], [7, 4]]},
        {"label": "harness_foreground", "shape_type": "polygon", "points": [[1, 2], [9, 2], [9, 9], [1, 9]]},
        {"label": "harness_foreground_hole", "shape_type": "polygon", "points": [[3, 3], [6, 3], [6, 6], [3, 6]]},
    ]}
    recorded = import_labelme(doc, key, manifest())
    assert recorded.features[0].geometry.coordinates == doc["shapes"][0]["points"]
    assert all(f.state == "PROVISIONAL" and f.evidence.source.startswith("labelme_canonical_json_sha256:")
               for f in recorded.features)
    mask = unpack_mask(recorded.features[-1].geometry.counts, 24, 20)
    assert mask[2, 1] and not mask[3, 3] and not mask[15, 15]
    with pytest.raises(ValueError, match="unchanged dimensions"):
        import_labelme(doc | {"imageHeight": 10}, key, manifest())
    with pytest.raises(ValueError, match="inside"):
        import_labelme(doc | {"shapes": doc["shapes"][-1:]}, key, manifest())


@pytest.mark.parametrize("value", [False, True])
def test_mask_encoding_all_one_color(value):
    mask = np.full((6, 6), value, dtype=bool)
    assert mask_runs(mask) == ([0, 36] if value else [36])
    assert np.array_equal(mask, unpack_mask(mask_runs(mask), 6, 6))


def test_boundary_wire_requires_contact_and_assistant_origin_cannot_be_verified():
    geometry = Geometry(kind="polyline", coordinates=[[1, 2], [8, 5]])
    feature = Feature(feature_id="wire", annotation_type="frame_boundary_wire", geometry=geometry,
                      state="PROVISIONAL", origin="ASSISTED_VISUAL_REVIEW")
    with pytest.raises(ValidationError, match="outermost pixel"):
        Annotation(image_id=KEYS[0], width=24, height=20, features=[feature])
    with pytest.raises(ValidationError, match="independent human"):
        Feature.model_validate(feature.model_dump() | {"state": "VERIFIED", "evidence": APPROVAL.model_dump(),
                                                       "visibility": "VISIBLE"})


def test_verified_roi_scoring_masks_uncertainty_and_keeps_known_background_negative():
    truth = np.zeros((6, 6), bool)
    truth[2, 2] = truth[2, 3] = True
    prediction = truth.copy()
    prediction[2, 3] = False
    prediction[4, 4] = prediction[1, 1] = prediction[5, 5] = True
    state = {"state": "VERIFIED", "visibility": "VISIBLE", "evidence": APPROVAL}
    features = [
        polygon("inspection_roi", [[0, 0], [4, 0], [4, 4], [0, 4]], **state),
        Feature(feature_id="mask", annotation_type="harness_foreground",
                geometry=Geometry(kind="mask_rle", counts=mask_runs(truth)), **state),
        polygon("ambiguous_region", [[0, 0], [1, 0], [1, 1], [0, 1]], **state),
        polygon("background_exclusion", [[3, 3], [4, 3], [4, 4], [3, 4]], **state),
    ]
    annotation = Annotation(image_id=KEYS[0], width=6, height=6, features=features,
                            coverage=dict.fromkeys(REQUIRED_COVERAGE, "VERIFIED"),
                            coverage_evidence=dict.fromkeys(REQUIRED_COVERAGE, APPROVAL))
    stats, (missed, false, uncertain) = score_review(prediction, annotation)
    assert (stats["tp"], stats["fp"], stats["fn"], stats["tn"]) == (1, 1, 1, 18)
    assert (stats["iou"], stats["dice"], stats["precision"], stats["recall"]) == (1/3, .5, .5, .5)
    assert stats["false_foreground_rate"] == 1/19
    assert missed[2, 3] and false[4, 4] and uncertain[1, 1] and not false[5, 5]
    assert score_review(prediction, None)[0]["status"] == "NOT_EVALUATED"
    assert score_review(prediction, Annotation(image_id=KEYS[0], width=6, height=6))[1] is None
    conflict = truth.copy()
    conflict[4, 4] = True
    changed = features[1].model_copy(update={"geometry": Geometry(kind="mask_rle", counts=mask_runs(conflict))})
    conflicting = annotation.model_copy(update={"features": [features[0], changed, *features[2:]]})
    assert score_review(prediction, conflicting)[0]["reason"] == "CONFLICTING_VERIFIED_GEOMETRIES"


def test_trace_preserves_baseline_and_distinguishes_boundary_from_area_removal():
    image = np.full((180, 220, 3), 244, np.uint8)
    cv2.line(image, (0, 70), (70, 70), (15, 15, 15), thickness=8)
    cv2.circle(image, (175, 45), 2, (10, 10, 10), thickness=-1)
    cv2.line(image, (85, 130), (165, 130), (15, 15, 15), thickness=8)
    result, stats, (_, area, border) = analyze_stages(image)
    assert np.array_equal(result.binary_mask, HarnessSegmentationService().segment(image).binary_mask)
    assert area[45, 175] and border[70, 0] and not result.binary_mask[70, 0]
    assert result.binary_mask[130, 120]
    assert len(stats["minimum_area_removed"]) == 1 and len(stats["border_removed"]) == 1


def test_selection_is_deterministic_and_identity_keeps_related_frames_unresolved():
    sample = manifest()
    quality = {"records": [{"image_id": key, "mean_luma": i, "highlight_clip_fraction": i/100}
                           for i, key in enumerate(KEYS)]}
    benchmark = {key: {"processing_status": "PROCESSED", "occupancy_percent": i, "nodes": i}
                 for i, key in enumerate(KEYS)}
    pairs = [{"image_ids": [KEYS[0], KEYS[2]], "distance": 12, "verification": "UNREVIEWED"},
             {"image_ids": [KEYS[1], KEYS[2]], "distance": 15, "verification": "UNREVIEWED"}]
    similarity = {"candidates": pairs, "byte_identical": [], "pixel_identical": [{"image_ids": KEYS[:2]}],
                  "method": "unit", "maximum_distance": 20}
    scene = {"condition_evidence_examples": [{"image_id": KEYS[1], "observed": ["glare"], "state": "PROVISIONAL"}]}
    queue = select_images(sample, quality, benchmark, scene, similarity, [KEYS[0], KEYS[0]])
    shuffled = {"images": sample["images"][::-1]}
    assert queue == select_images(shuffled, quality, benchmark, scene,
                                  similarity | {"candidates": pairs[::-1]}, [KEYS[0]])
    assert len(queue["records"]) == 6
    assert sum(r["reason"] == "CLOSEST_PAIR_FOR_GAIN_COMBINATION"
               for row in queue["records"] for r in row["reasons"]) == 2
    identities = {"schema_version": 1, "records": [{"image_id": key, "verification": "CANDIDATE",
                                                    "candidate_filename_session": "test"}
                                                   for key in KEYS]}
    split = {"assignments": [{"image_id": key, "role": "UNASSIGNED"} for key in KEYS]}
    result = identity_queue(sample, identities, similarity, split)
    assert result["verified_identities"] == 0 and len(result["unresolved"]) == 6
    assert result["duplicate_groups"]["pixel_identical"] == similarity["pixel_identical"]
    assert len(result["perceptual_pairs"]) == 2
