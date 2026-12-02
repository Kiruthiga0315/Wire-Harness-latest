from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.harness_graph import (
    BranchOrientationResponse,
    BranchPairDistanceResponse,
    GraphBranchResponse,
    GraphNodeResponse,
    JunctionTerminalDistanceResponse,
)
from app.services.color_inspection_service import ColorInspectionResult


class ColourRegion(BaseModel):
    expected_colour: str
    center_x: int
    center_y: int
    roi_width: int = Field(gt=0)
    roi_height: int = Field(gt=0)


class EngineConfiguration(BaseModel):
    confidence_threshold: float = Field(default=0.5, ge=0.01, le=1)
    minimum_component_area_ratio: float = Field(default=0.0002, ge=0.00001, le=0.01)
    closing_kernel_size: int = Field(default=7, ge=3, le=31)
    closing_iterations: int = Field(default=2, ge=1, le=8)
    junction_cluster_radius: int = Field(default=6, ge=1, le=50)


class InspectionOptions(EngineConfiguration):
    variant: str | None = None
    colour_region: ColourRegion | None = None


class ImageDimensions(BaseModel):
    width: int
    height: int


class DetectorStatus(BaseModel):
    state: str
    available: bool
    version: str
    format: str | None
    device: str
    message: str


class DetectionEvidence(BaseModel):
    label: str
    confidence: float
    bounding_box: tuple[int, int, int, int]


class RuleEvidence(BaseModel):
    rule_id: str
    rule_name: str
    status: str
    actual_value: str | None
    expected_value: str | None
    message: str


class MeasurementEvidence(BaseModel):
    measurement_id: str
    name: str
    value: float
    unit: str
    method: str


class JunctionEvidence(BaseModel):
    node_id: str
    x: int
    y: int
    branch_count: int
    branch_orientations: list[BranchOrientationResponse]


class InspectionSummary(BaseModel):
    inspection_id: str
    timestamp: str
    overall_status: Literal["NOT_EVALUATED", "REVIEW_REQUIRED"]
    image: ImageDimensions
    selected_variant: str
    model: DetectorStatus
    detected_components: dict[str, int]
    detections: list[DetectionEvidence]
    rule_results: list[RuleEvidence]
    measurements: list[MeasurementEvidence]
    branches: list[GraphBranchResponse]
    junctions: list[JunctionEvidence]
    junction_terminal_distances: list[JunctionTerminalDistanceResponse]
    branch_pair_distances: list[BranchPairDistanceResponse]
    warnings: list[str]
    errors: list[str]
    processing_time_ms: float
    configuration: EngineConfiguration


class ColourEvidence(BaseModel):
    expected_colour: str
    detected_colour: str
    mean_hsv: tuple[float, float, float]
    mean_lab: tuple[float, float, float]
    confidence: float
    status: Literal["PASS", "NG"]
    roi: tuple[int, int, int, int]

    @classmethod
    def from_result(cls, result: ColorInspectionResult) -> "ColourEvidence":
        return cls(
            expected_colour=result.expected_colour,
            detected_colour=result.detected_colour,
            mean_hsv=result.mean_hsv,
            mean_lab=result.mean_lab,
            confidence=result.confidence,
            status=result.status,
            roi=(result.roi.x, result.roi.y, result.roi.width, result.roi.height),
        )


class InspectionEvidence(BaseModel):
    source_filename: str
    source_sha256: str
    engine_version: str
    coordinate_frame: Literal["decoded_image_xy_top_left"] = "decoded_image_xy_top_left"
    calibration_status: Literal["UNAVAILABLE"] = "UNAVAILABLE"
    summary: InspectionSummary
    nodes: list[GraphNodeResponse]
    unresolved_segment_count: int
    colour_status: Literal["ENGINEERING_ONLY", "NOT_EVALUATED"]
    colour: ColourEvidence | None
    annotated_image: str
    report_image: str
    csv: str
