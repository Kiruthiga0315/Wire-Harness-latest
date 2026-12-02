"""Private mask review using unmodified segmentation and phase 01 graph candidates."""
from collections import Counter

import cv2
import numpy as np
import PIL
import skimage
from PIL import Image

from app.services.harness_segmentation_service import HarnessSegmentationService
from app.services.inspection_engine import InspectionEngine
from .annotation_io import geometry_mask, source_images
from .characterize import save_png
from .ingest import private_directory, write_json
from .metrics import mask_metrics


REQUIRED_COVERAGE = ("inspection_roi", "harness_foreground", "ambiguous_region", "occluded_region",
                     "background_exclusion", "non_target_harness")


class TracedSegmentation(HarnessSegmentationService):
    """Capture stages at existing filter boundaries without changing their results."""

    def _remove_small_components(self, mask):
        self.closed = mask
        cleaned, count = super()._remove_small_components(mask)
        self.after_area = cleaned
        return cleaned, count


def removed_components(before, after):
    count, labels, stats, _ = cv2.connectedComponentsWithStats(before, connectivity=8)
    surviving = set(np.unique(labels[after != 0]))
    return [{"bbox_xywh": [int(v) for v in stats[i, :4]], "area_px": int(stats[i, cv2.CC_STAT_AREA])}
            for i in range(1, count) if i not in surviving]


def analyze_stages(image):
    segmenter = TracedSegmentation()
    result = segmenter.segment(image)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # Reconstruct just the unexposed threshold stage. Check the replay against the captured closing.
    _, threshold = cv2.threshold(cv2.GaussianBlur(gray, (5, 5), 0), 0, 255,
                                 cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    size = segmenter.closing_kernel_size
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    closed = cv2.morphologyEx(threshold, cv2.MORPH_CLOSE, kernel, iterations=segmenter.closing_iterations)
    if not np.array_equal(closed, segmenter.closed):
        raise ValueError("Threshold/closing diagnostic replay differs from the captured baseline")
    _, raw_labels = cv2.connectedComponents(threshold, connectivity=8)
    count, closed_labels, stats, _ = cv2.connectedComponentsWithStats(closed, connectivity=8)
    pixels = (raw_labels != 0) & (closed_labels != 0)
    # Count distinct (threshold component, closed component) correspondences.
    codes = np.unique(raw_labels[pixels].astype(np.int64) * count + closed_labels[pixels]) % count
    merges = Counter(codes.tolist())
    closing_additions = (closed != 0) & (threshold == 0)
    area_rejected = (closed != 0) & (segmenter.after_area == 0)
    border_rejected = (segmenter.after_area != 0) & (result.binary_mask == 0)
    area_records = removed_components(closed, segmenter.after_area)
    border_records = removed_components(segmenter.after_area, result.binary_mask)
    if len(area_records) != result.removed_component_count or len(border_records) != result.excluded_border_component_count:
        raise ValueError("Diagnostic component counts differ from the baseline")
    excluded = set(closed_labels[area_rejected | border_rejected])
    component_records = [
        {"bbox_xywh": [int(v) for v in stats[i, :4]], "area_px": int(stats[i, cv2.CC_STAT_AREA]),
         "joined_threshold_components": merges[i], "retained": i not in excluded}
        for i in sorted(merges) if merges[i] > 1
    ]
    return result, {"closing_added_px": int(np.count_nonzero(closing_additions)),
                    "closing_merge_components": component_records,
                    "minimum_area_removed": area_records, "border_removed": border_records,
                    "otsu_threshold": result.otsu_threshold, "occupancy_percent": result.occupied_percentage}, (
                        closing_additions, area_rejected, border_rejected
                    )


def score_review(predicted, annotation):
    if annotation is None:
        return {"status": "NOT_EVALUATED", "reason": "NO_ANNOTATION_RECORD"}, None
    missing = [kind for kind in REQUIRED_COVERAGE if annotation.coverage.get(kind) != "VERIFIED"]
    if missing:
        return {"status": "NOT_EVALUATED", "reason": "INCOMPLETE_VERIFIED_COVERAGE", "unverified": missing}, None
    if predicted.shape != (annotation.height, annotation.width) or predicted.dtype != bool:
        raise ValueError("Baseline mask is not aligned with verified annotation")
    masks = {kind: np.zeros_like(predicted) for kind in REQUIRED_COVERAGE}
    for feature in annotation.features:
        if feature.annotation_type in masks:
            masks[feature.annotation_type] |= geometry_mask(feature.geometry, annotation.width, annotation.height)
    roi = masks["inspection_roi"]
    uncertain = masks["ambiguous_region"] | masks["occluded_region"]
    domain = roi & ~uncertain
    if not domain.any():
        return {"status": "NOT_EVALUATED", "reason": "NO_REVIEWABLE_ROI_PIXELS"}, None
    expected = masks["harness_foreground"]
    exclusions = masks["background_exclusion"] | masks["non_target_harness"]
    if np.any(expected & ~roi) or np.any(expected & exclusions & domain):
        return {"status": "NOT_EVALUATED", "reason": "CONFLICTING_VERIFIED_GEOMETRIES"}, None
    missed = domain & expected & ~predicted
    false = domain & predicted & ~expected
    return ({"status": "EVALUATED", "scored_px": int(domain.sum()), "excluded_uncertain_px": int((roi & uncertain).sum()),
             "annotation_version": annotation.annotation_version,
             **mask_metrics(predicted, expected, valid=domain)},
            (missed, false, roi & uncertain))


def blend(image, zones):
    overlay = image.copy()
    for mask, bgr in zones:
        overlay[mask] = (overlay[mask].astype(np.uint16) + 2 * np.asarray(bgr, np.uint16)) // 3
    return overlay


def save_bgr(path, image):
    save_png(path, Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB)))


def build_mask_package(manifest, queue, benchmark, provenance, annotations, destination):
    if provenance["configuration"] != InspectionEngine._validate_config({}):
        raise ValueError("Phase 01 graph candidates used different engine settings")
    versions = {"opencv": cv2.__version__, "numpy": np.__version__, "pillow": PIL.__version__,
                "scikit_image": skimage.__version__}
    if any(provenance["runtime"].get(name) != version for name, version in versions.items()):
        raise ValueError("Use the Phase 01 benchmark dependency versions to reuse its graph evidence")
    target = private_directory(destination / "mask-review")
    selected = {row["image_id"] for row in queue["records"]}
    annotations = {row.image_id: row for row in annotations}
    records = []
    for frame, image in source_images(manifest, selected):
        key = frame["image_id"]
        result, stage, layers = analyze_stages(image)
        previous = benchmark[key]
        if (previous["processing_status"] != "PROCESSED" or previous["coordinate_evidence"] is None
                or abs(previous["occupancy_percent"] - result.occupied_percentage) > .0005):
            raise ValueError("Phase 01 graph evidence does not match this baseline segmentation")
        folder = target / key
        if folder.is_symlink():
            raise ValueError("Mask review directory cannot be a symlink")
        folder.mkdir(mode=0o700, exist_ok=True)
        image_path = f"{key}.png"
        predicted = result.binary_mask != 0
        closing, area, border = layers
        overlay = blend(image, [(predicted, (30, 200, 30)), (closing, (0, 190, 255)),
                                (area, (220, 130, 0)), (border, (230, 20, 210))])
        graph = previous["coordinate_evidence"]
        for label, color in (("endpoints", (0, 250, 255)), ("junctions", (255, 255, 255))):
            for point in graph[label]:
                if not (0 <= point["x"] < frame["width"] and 0 <= point["y"] < frame["height"]):
                    raise ValueError("Phase 01 graph candidate is outside the reviewed image")
                cv2.circle(overlay, (point["x"], point["y"]), 4, color, 1, cv2.LINE_AA)
        save_bgr(folder / image_path, image)
        save_png(folder / "baseline-mask.png", Image.fromarray(result.binary_mask))
        save_bgr(folder / "diagnostic-overlay.png", overlay)
        score, differences = score_review(predicted, annotations.get(key))
        if differences is not None:
            missed, false, uncertain = differences
            save_bgr(folder / "verified-comparison.png", blend(image, [
                (missed, (0, 60, 255)), (false, (255, 170, 0)), (uncertain, (50, 225, 255)),
            ]))
            # Indexed lossless labels provide exact pixel regions independently of visual blending.
            labels = np.zeros(predicted.shape, np.uint8)
            labels[missed], labels[false], labels[uncertain] = 1, 2, 3
            save_png(folder / "verified-error-regions.png", Image.fromarray(labels))
        else:
            for stale in ("verified-comparison.png", "verified-error-regions.png"):
                (folder / stale).unlink(missing_ok=True)
        records.append({"image_id": key, "gain_group": frame["gain_group"], "image": image_path,
                        "baseline_mask": "baseline-mask.png", "diagnostic_overlay": "diagnostic-overlay.png",
                        "evaluation": score, "diagnostics": stage | {"endpoint_candidates": len(graph["endpoints"]),
                                                                      "junction_candidates": len(graph["junctions"])}})
    records.sort(key=lambda record: record["image_id"])
    evaluated = sum(row["evaluation"]["status"] == "EVALUATED" for row in records)
    package = {"schema_version": 1, "status": "EVALUATED" if evaluated else "NOT_EVALUATED",
               "evaluated_images": evaluated, "graph_evidence": "PHASE_01_BENCHMARK",
               "configuration": provenance["configuration"], "source_hashes": provenance["source_hashes"],
               "records": records}
    write_json(target / "index.json", package)
    return package
