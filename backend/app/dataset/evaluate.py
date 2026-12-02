"""Join predictions and separately reviewed references before scoring."""
from typing import Annotated, Literal

import numpy as np
from pydantic import Field, FiniteFloat, model_validator

from .metrics import classification, mask_metrics, matching, measurements, topology, unpack_mask
from .records import AnnotationType, Digest, Evidence, NonEmpty, POINT, Record


class MeasurementPrediction(Record):
    value: FiniteFloat
    unit: NonEmpty
    calibration_record: NonEmpty | None = None


class Prediction(Record):
    image_id: Digest
    foreground_rle: list[Annotated[int, Field(ge=0)]] | None = None
    points: dict[AnnotationType, list[list[FiniteFloat]]] = Field(default_factory=dict)
    graph_edges: list[list[Annotated[int, Field(ge=0)]]] | None = None
    graph_unresolved_segments: Annotated[int, Field(ge=0)] | None = None
    measurements: dict[NonEmpty, MeasurementPrediction] = Field(default_factory=dict)
    classifications: dict[NonEmpty, NonEmpty] = Field(default_factory=dict)


class MeasurementReference(Record):
    image_id: Digest
    case_id: NonEmpty
    state: Literal["VERIFIED", "PROVISIONAL", "AMBIGUOUS"]
    expected: FiniteFloat
    unit: NonEmpty
    quantity: NonEmpty
    method: NonEmpty
    physical: bool
    calibration_record: NonEmpty | None = None
    evidence: Evidence

    @model_validator(mode="after")
    def check_unit(self):
        if (self.unit == "px") == self.physical:
            raise ValueError("Use px for uncalibrated pixel quantities and a physical unit for calibrated quantities")
        return self


class ClassReference(Record):
    image_id: Digest
    case_id: NonEmpty
    state: Literal["VERIFIED", "PROVISIONAL", "AMBIGUOUS"]
    task: Literal["tape", "sticker", "terminal_identity"]
    expected: NonEmpty
    evidence: Evidence


class EvaluationConfig(Record):
    localization_tolerance_px: Annotated[FiniteFloat, Field(ge=0)] | None = None
    tolerance_review_record: NonEmpty | None = None
    measurements: list[MeasurementReference] = Field(default_factory=list)
    classifications: list[ClassReference] = Field(default_factory=list)


def evaluate(manifest, annotations, predictions, config: EvaluationConfig):
    images = {row["image_id"]: row for row in manifest["images"] if row["decode_status"] == "DECODED"}
    by_image = {item.image_id: item for item in predictions}
    if len(by_image) != len(predictions) or by_image.keys() - images.keys():
        raise ValueError("Predictions must identify distinct decoded manifest images")
    lookup = {item.image_id: item for item in annotations}
    by_domain = {"segmentation": [], "localization": [], "topology": [], "measurements": [], "classification": []}
    tolerance = config.localization_tolerance_px
    unscored = []
    for image_id, prediction in sorted(by_image.items()):
        truth = lookup.get(image_id)
        if truth is None:
            unscored.append({"image_id": image_id, "reason": "NO_ANNOTATION_RECORD"})
            continue
        if prediction.foreground_rle is not None:
            if truth.coverage.get("harness_foreground") == "VERIFIED":
                masks = [unpack_mask(f.geometry.counts, truth.width, truth.height) for f in truth.features
                         if f.annotation_type == "harness_foreground"]
                expected = np.logical_or.reduce(masks)
                predicted = unpack_mask(prediction.foreground_rle, truth.width, truth.height)
                by_domain["segmentation"].append({"image_id": image_id} | mask_metrics(predicted, expected))
            else:
                unscored.append({"image_id": image_id, "reason": "NO_VERIFIED_FOREGROUND_COVERAGE"})
        known = {}
        for label, points in prediction.points.items():
            if label not in POINT:
                raise ValueError("Predicted localization supports only point feature types")
            if any(len(p) != 2 or not (0 <= p[0] < truth.width and 0 <= p[1] < truth.height) for p in points):
                raise ValueError("Predicted point is outside the source image")
            if tolerance is None or truth.coverage.get(label) != "VERIFIED":
                unscored.append({"image_id": image_id, "feature_type": label,
                                 "reason": "MISSING_TOLERANCE_OR_VERIFIED_COVERAGE"})
                continue
            known[label] = [f for f in truth.features if f.annotation_type == label]
            expected = [f.geometry.coordinates[0] for f in known[label]]
            by_domain["localization"].append({"image_id": image_id, "feature_type": label}
                                             | matching(points, expected, tolerance))
        if prediction.graph_edges is not None:
            if "graph_node" not in known or truth.coverage.get("graph_edge") != "VERIFIED":
                unscored.append({"image_id": image_id, "reason": "NO_VERIFIED_GRAPH_COVERAGE_OR_TOLERANCE"})
                continue
            if any(len(edge) != 2 for edge in prediction.graph_edges):
                raise ValueError("Graph edges require two endpoint indices")
            nodes = known["graph_node"]
            indices = {f.feature_id: i for i, f in enumerate(nodes)}
            expected_edges = []
            for feature in truth.features:
                if feature.annotation_type == "graph_edge":
                    expected_edges.append([indices[k] for k in feature.geometry.feature_ids])
            by_domain["topology"].append({"image_id": image_id,
                                          "engine_unresolved_segments": prediction.graph_unresolved_segments}
                                         | topology(prediction.points["graph_node"],
                                                    [f.geometry.coordinates[0] for f in nodes],
                                                    prediction.graph_edges, expected_edges, tolerance))

    for domain, references in (("measurements", config.measurements), ("classification", config.classifications)):
        groups = {}
        seen = set()
        for ref in references:
            key = (ref.image_id, ref.case_id)
            if ref.image_id not in images or key in seen:
                raise ValueError("Reference cases must identify distinct cases of decoded images")
            seen.add(key)
            predicted = by_image.get(ref.image_id)
            if (ref.state != "VERIFIED" or not ref.evidence.reviewer or not ref.evidence.approval_record
                    or (domain == "measurements" and ref.physical and not ref.calibration_record)):
                unscored.append({"image_id": ref.image_id, "case_id": ref.case_id, "reason": "REFERENCE_NOT_VERIFIED"})
                continue
            if domain == "measurements":
                if not predicted or ref.case_id not in predicted.measurements:
                    unscored.append({"image_id": ref.image_id, "case_id": ref.case_id, "reason": "NO_MEASUREMENT_PREDICTION"})
                    continue
                group = (ref.quantity, ref.unit, ref.physical)
                measurement = predicted.measurements[ref.case_id]
                if measurement.unit != ref.unit or (ref.physical and not measurement.calibration_record):
                    unscored.append({"image_id": ref.image_id, "case_id": ref.case_id,
                                     "reason": "PREDICTION_UNIT_OR_CALIBRATION_MISSING"})
                    continue
                value = measurement.value
            else:
                if not predicted:
                    unscored.append({"image_id": ref.image_id, "case_id": ref.case_id, "reason": "NO_PREDICTION_RUN"})
                    continue
                group = ref.task
                value = predicted.classifications.get(ref.case_id, "UNKNOWN")
            groups.setdefault(group, []).append((key, value, ref.expected))
        for group, pairs in sorted(groups.items()):
            cases, predicted, expected = map(list, zip(*pairs))
            if domain == "measurements":
                quantity, unit, physical = group
                by_domain[domain].append({"quantity": quantity, "unit": unit, "physical": physical, "cases": cases}
                                         | measurements(predicted, expected))
            else:
                if set(expected) <= {"UNKNOWN", "AMBIGUOUS"}:
                    unscored.extend({"image_id": img, "case_id": case, "reason": "UNKNOWN_OR_AMBIGUOUS_CLASS"}
                                    for img, case in cases)
                else:
                    by_domain[domain].append({"task": group, "reviewed_cases": len(cases)}
                                             | classification(predicted, expected))
    for image_id in sorted(lookup.keys() - by_image.keys()):
        truth = lookup[image_id]
        if "VERIFIED" in truth.coverage.values():
            unscored.append({"image_id": image_id, "reason": "NO_PREDICTION_RUN"})
    return {"schema_version": 1,
            "status": "EVALUATED" if any(by_domain.values()) else "NOT_EVALUATED",
            "localization_tolerance_px": tolerance, "tolerance_review_record": config.tolerance_review_record,
            "purpose": "ENGINEERING_EVALUATION", "unscored": unscored,
            "domains": {key: {"status": "EVALUATED" if rows else "NOT_EVALUATED", "results": rows}
                        for key, rows in by_domain.items()}}
