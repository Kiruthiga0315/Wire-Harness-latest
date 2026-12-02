"""Versioned identity, annotation, reference and split contracts."""
from collections import Counter
from hashlib import sha256
import re
from typing import Annotated, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, PositiveInt, StringConstraints, model_validator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Digest = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
State = Literal["UNANNOTATED", "PROVISIONAL", "VERIFIED", "AMBIGUOUS", "OCCLUDED", "NOT_APPLICABLE"]
Visibility = Literal["VISIBLE", "PARTIAL", "OCCLUDED", "AMBIGUOUS", "UNKNOWN"]
AnnotationType = Literal[
    "inspection_roi", "harness_foreground", "fixture_board", "background_exclusion",
    "ambiguous_region", "occluded_region", "non_target_harness", "physical_terminal",
    "physical_junction", "branch_connectivity", "graph_node", "graph_edge", "terminal_to_junction_path",
    "junction_to_junction_path", "node_to_node_path", "green_tape", "dark_blue_tape",
    "grey_tape", "sticker", "terminal_identity", "frame_boundary_wire",
]
POINT = {"physical_terminal", "physical_junction", "graph_node"}
PATH = {"terminal_to_junction_path", "junction_to_junction_path", "node_to_node_path", "frame_boundary_wire"}
SCENE_CONDITIONS = (
    "single_harness", "multiple_harnesses", "multiple_fixture_panels", "partial_harness",
    "near_image_boundary", "fixture_pins", "clamps_or_holders", "board_markings", "labels",
    "shadows", "glare", "background_objects", "people", "factory_equipment", "overlapping_wires",
    "occluded_wires", "low_contrast_regions", "colored_tapes", "stickers", "terminals", "connectors",
)


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Evidence(Record):
    source: NonEmpty
    reviewer: NonEmpty | None = None
    approval_record: NonEmpty | None = None


class Identity(Record):
    image_id: Digest
    specimen_id: NonEmpty | None = None
    part_number: NonEmpty | None = None
    product_variant: NonEmpty | None = None
    drawing_revision: NonEmpty | None = None
    fixture_board_id: NonEmpty | None = None
    camera_id: NonEmpty | None = None
    capture_session_id: NonEmpty | None = None
    candidate_filename_session: NonEmpty | None = None
    gain_group: NonEmpty | None = None
    capture_timestamp: NonEmpty | None = None
    approved_reference_id: NonEmpty | None = None
    verification: Literal["UNKNOWN", "CANDIDATE", "VERIFIED"] = "UNKNOWN"
    evidence: Evidence | None = None
    session_scope_verified: bool = False

    @model_validator(mode="after")
    def check_evidence(self):
        if self.verification == "VERIFIED":
            if not self.evidence or not self.evidence.reviewer or not self.evidence.approval_record:
                raise ValueError("Verified identity requires source, reviewer and approval record")
            if not (self.specimen_id or (self.capture_session_id and self.session_scope_verified)):
                raise ValueError("Verify the specimen or document the session's isolation from other captures")
        if self.session_scope_verified and (self.verification != "VERIFIED" or not self.capture_session_id):
            raise ValueError("Session scope requires a verified identity and capture session")
        return self


class Geometry(Record):
    kind: Literal["point", "polygon", "polyline", "mask_rle", "links"]
    coordinates: list[list[FiniteFloat]] = Field(default_factory=list)
    counts: list[Annotated[int, Field(ge=0)]] = Field(default_factory=list)
    feature_ids: list[NonEmpty] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_shape(self):
        if self.kind in {"point", "polygon", "polyline"}:
            limits = {"point": 1, "polygon": 3, "polyline": 2}
            if (len(self.coordinates) < limits[self.kind] or (self.kind == "point" and len(self.coordinates) != 1)
                    or len({tuple(p) for p in self.coordinates}) < limits[self.kind]
                    or any(len(p) != 2 for p in self.coordinates) or self.counts or self.feature_ids):
                raise ValueError("Invalid coordinate geometry")
        elif self.kind == "mask_rle":
            if not self.counts or any(run == 0 for run in self.counts[1:]) or self.coordinates or self.feature_ids:
                raise ValueError("Invalid row-major binary mask runs")
        elif len(set(self.feature_ids)) != 2 or len(self.feature_ids) != 2 or self.coordinates or self.counts:
            raise ValueError("A link requires two distinct feature identifiers")
        return self


class Feature(Record):
    feature_id: NonEmpty
    annotation_type: AnnotationType
    geometry: Geometry | None = None
    class_label: NonEmpty | None = None
    state: State = "UNANNOTATED"
    visibility: Visibility = "UNKNOWN"
    origin: Literal["HUMAN", "ALGORITHM_PROPOSAL", "ASSISTED_VISUAL_REVIEW"] = "HUMAN"
    evidence: Evidence | None = None
    ambiguity_notes: NonEmpty | None = None

    @model_validator(mode="after")
    def check_provenance(self):
        if self.state == "VERIFIED" and (
            self.origin != "HUMAN" or not self.evidence or not self.evidence.reviewer
            or not self.evidence.approval_record or self.visibility not in {"VISIBLE", "PARTIAL"}
        ):
            raise ValueError("Verified features require independent human provenance and known visibility")
        if self.state in {"UNANNOTATED", "NOT_APPLICABLE"} and self.geometry is not None:
            raise ValueError("Unannotated or inapplicable features cannot carry geometry")
        if self.state in {"PROVISIONAL", "VERIFIED"} and self.geometry is None:
            raise ValueError("Provisional and verified features require geometry")
        if self.state in {"AMBIGUOUS", "OCCLUDED"} and not self.ambiguity_notes:
            raise ValueError("Ambiguous or occluded features require review notes")
        if self.geometry:
            if self.annotation_type in POINT | {"terminal_identity"}:
                accepted = {"point"}
            elif self.annotation_type in PATH:
                accepted = {"polyline"}
            elif self.annotation_type in {"branch_connectivity", "graph_edge"}:
                accepted = {"links"}
            else:
                accepted = {"polygon", "mask_rle"} if self.annotation_type != "harness_foreground" else {"mask_rle"}
            if self.geometry.kind not in accepted:
                raise ValueError("Geometry is incompatible with feature semantics")
        if self.annotation_type == "terminal_identity" and self.state == "VERIFIED" and not self.class_label:
            raise ValueError("Verified terminal identity requires a class label")
        return self


class Annotation(Record):
    image_id: Digest
    annotation_version: PositiveInt = 1
    width: PositiveInt
    height: PositiveInt
    coordinates: Literal["station_decoded_top_left_xy"] = "station_decoded_top_left_xy"
    coverage: dict[AnnotationType, State] = Field(
        default_factory=lambda: dict.fromkeys(get_args(AnnotationType), "UNANNOTATED")
    )
    coverage_evidence: dict[AnnotationType, Evidence] = Field(default_factory=dict)
    features: list[Feature] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_features(self):
        features = {f.feature_id: f for f in self.features}
        if len(features) != len(self.features):
            raise ValueError("Feature identifiers must be unique in an image")
        for annotation_type, state in self.coverage.items():
            if state == "VERIFIED":
                evidence = self.coverage_evidence.get(annotation_type)
                if not evidence or not evidence.reviewer or not evidence.approval_record:
                    raise ValueError("Verified whole-image coverage requires independent review")
                if any(f.annotation_type == annotation_type and f.state != "VERIFIED" for f in self.features):
                    raise ValueError("Whole-image coverage cannot include unresolved features")
                if annotation_type == "harness_foreground" and not any(
                    f.annotation_type == annotation_type for f in self.features
                ):
                    raise ValueError("Even a verified empty mask requires explicit mask geometry")
        for feature in self.features:
            geometry = feature.geometry
            if geometry is None:
                continue
            if any(not (0 <= x < self.width and 0 <= y < self.height) for x, y in geometry.coordinates):
                raise ValueError("Geometry is outside the decoded source image")
            if geometry.kind == "mask_rle" and sum(geometry.counts) != self.width * self.height:
                raise ValueError("Mask runs must cover exactly width × height pixels")
            if feature.annotation_type == "frame_boundary_wire" and not any(
                x < 1 or y < 1 or x >= self.width - 1 or y >= self.height - 1
                for x, y in geometry.coordinates
            ):
                raise ValueError("A frame-boundary wire requires a point in the outermost pixel band")
            if geometry.kind == "links":
                if any(k not in features or features[k].annotation_type not in POINT for k in geometry.feature_ids):
                    raise ValueError("Links must refer to existing point features")
                if feature.annotation_type == "graph_edge" and any(
                    features[k].annotation_type != "graph_node" for k in geometry.feature_ids
                ):
                    raise ValueError("Mathematical graph edges require mathematical graph nodes")
                if feature.state == "VERIFIED" and any(features[k].state != "VERIFIED" for k in geometry.feature_ids):
                    raise ValueError("Verified connections require verified endpoint features")
        return self


class Reference(Record):
    reference_id: NonEmpty
    sha256: Digest
    source: NonEmpty
    document_type: Literal[
        "master_sample", "product_drawing", "visual_instruction", "dimensional_tolerance",
        "branch_taping", "terminal_connector", "tape_color", "sticker_requirement",
        "handwritten_measurements", "assembly_check_sheet", "other",
    ]
    document_revision: NonEmpty | None = None
    part_number: NonEmpty | None = None
    product_variant: NonEmpty | None = None
    transcription_status: Literal["PENDING", "PARTIAL", "TRANSCRIBED"] = "PENDING"
    approval_status: Literal["CANDIDATE", "APPROVED", "REJECTED"] = "CANDIDATE"
    unreadable_or_ambiguous: list[NonEmpty] = Field(default_factory=list)
    conflicts: list[NonEmpty] = Field(default_factory=list)
    conflict_review: Literal["PENDING", "OPEN", "REVIEWED"] = "PENDING"
    evidence: Evidence | None = None

    @model_validator(mode="after")
    def check_approval(self):
        if self.approval_status == "APPROVED" and (
            not self.evidence or not self.evidence.reviewer or not self.evidence.approval_record
            or self.conflict_review != "REVIEWED" or self.transcription_status != "TRANSCRIBED"
        ):
            raise ValueError("Approval requires completed transcription, conflict review and signed evidence")
        return self


def initial_records(manifest):
    identities, annotations = [], []
    for image in manifest["images"]:
        # Basler export naming can suggest a session. It cannot verify a session, camera or timestamp.
        candidate = re.fullmatch(r"Basler_.+?__(\d+)__(\d{8}_\d{9})_\d+", image["member"].rsplit("/", 1)[-1].rsplit(".", 1)[0])
        identities.append(Identity(
            image_id=image["image_id"], gain_group=image["gain_group"],
            capture_timestamp=image["capture_timestamp"],
            candidate_filename_session=":".join(candidate.groups()) if candidate else None,
            verification="CANDIDATE" if candidate else "UNKNOWN",
            evidence=Evidence(source="filename_pattern_unverified") if candidate else None,
        ).model_dump())
        if image["decode_status"] == "DECODED":
            annotations.append(Annotation(image_id=image["image_id"], width=image["width"],
                                          height=image["height"]).model_dump())
    return identities, annotations


def validated_records(document, model):
    if document.get("schema_version") != 1 or not isinstance(document.get("records"), list):
        raise ValueError("Expected a version 1 records envelope")
    records = [model.model_validate(item) for item in document["records"]]
    key = "reference_id" if model is Reference else "image_id"
    if len({getattr(item, key) for item in records}) != len(records):
        raise ValueError("Duplicate record identifiers")
    return records


def validate_annotations(document, manifest):
    records = validated_records(document, Annotation)
    by_id = {image["image_id"]: image for image in manifest["images"]}
    for item in records:
        image = by_id.get(item.image_id)
        if (not image or image["decode_status"] != "DECODED"
                or (item.width, item.height) != (image["width"], image["height"])):
            raise ValueError("Annotation does not match a decoded manifest image and its dimensions")
    return records


class RelatedGroup(Record):
    image_ids: list[Digest] = Field(min_length=2)
    evidence: Evidence

    @model_validator(mode="after")
    def check_evidence(self):
        if len(set(self.image_ids)) != len(self.image_ids) or not self.evidence.reviewer or not self.evidence.approval_record:
            raise ValueError("A related group requires distinct images and independent review")
        return self


class SplitConfiguration(Record):
    seed: NonEmpty
    development: Annotated[int, Field(ge=0)]
    validation: Annotated[int, Field(ge=0)]
    locked_final: Annotated[int, Field(ge=0)]
    approval_record: NonEmpty


def partition(manifest, identities, config: SplitConfiguration | None, related_groups=()):
    images = {image["image_id"]: image for image in manifest["images"]}
    ids = sorted(images)
    by_id = {item.image_id: item for item in identities}
    if by_id.keys() - images.keys():
        raise ValueError("Identity record references an unknown image")
    indexes = {k: i for i, k in enumerate(ids)}
    links = []
    seen = {}
    for key in ids:
        image, item = images[key], by_id.get(key)
        labels = [("digest", image["sha256"])]
        if item and item.verification == "VERIFIED":
            labels.extend([("specimen", item.specimen_id), ("session", item.capture_session_id)])
        for label in labels:
            if label[1] is not None:
                links.append((indexes[key], seen.setdefault(label, indexes[key])))
    for group in related_groups:
        if any(key not in indexes for key in group):
            raise ValueError("Related-image group references an unknown image")
        links.extend((indexes[group[0]], indexes[key]) for key in group[1:])
    row, col = zip(*links) if links else ([], [])
    graph = coo_matrix(([1] * len(links), (row, col)), shape=(len(ids), len(ids))).tocsr()
    _, memberships = connected_components(graph, directed=False)
    groups = {}
    for key, group in zip(ids, memberships):
        groups.setdefault(int(group), []).append(key)
    eligible = [group for group in groups.values() if all(
        key in by_id and by_id[key].verification == "VERIFIED" and images[key]["decode_status"] == "DECODED"
        for key in group
    )]
    assignments = {key: "UNASSIGNED" for key in ids}
    if config:
        ordered = sorted(eligible, key=lambda group: sha256(
            (config.seed + ":" + ",".join(group)).encode()).digest())
        if config.development + config.validation + config.locked_final > len(eligible):
            raise ValueError("Configured counts exceed verified related groups")
        for role, count in (("LOCKED_FINAL", config.locked_final), ("VALIDATION", config.validation),
                            ("DEVELOPMENT", config.development)):
            for group in ordered[:count]:
                assignments.update(dict.fromkeys(group, role))
            del ordered[:count]
    coverage = {}
    for key, role in assignments.items():
        coverage.setdefault(role, {"gain_group": Counter(), "product_variant": Counter()})
        coverage[role]["gain_group"][images[key]["gain_group"] or "UNKNOWN"] += 1
        item = by_id.get(key)
        variant = item.product_variant if item and item.verification == "VERIFIED" else None
        coverage[role]["product_variant"][variant or "UNKNOWN"] += 1
    return {"schema_version": 1, "configuration": config.model_dump() if config else None,
            "eligible_verified_groups": len(eligible), "counts": dict(Counter(assignments.values())),
            "coverage": coverage, "assignments": [{"image_id": key, "role": role} for key, role in assignments.items()]}
