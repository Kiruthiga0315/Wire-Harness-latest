import base64
import hashlib
from dataclasses import asdict
from pathlib import PurePosixPath

import cv2
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from app.api.routes.reports import _png_data_url
from app.schemas.evidence import ColourEvidence, InspectionEvidence, InspectionOptions
from app.services.cloud_io import (
    MAX_UPLOAD_BYTES,
    UploadedImageValidationError,
    decode_uploaded_image,
    encode_annotated_png,
    inspection_csv_bytes,
)
from app.services.color_inspection_service import ColorInspectionService
from app.services.inspection_engine import ENGINE_VERSION, InspectionEngine
from app.services.reporting_service import ReportingService

router = APIRouter(tags=["Inspection evidence"])


def _inspect_upload(
    payload: bytes, filename: str, content_type: str | None, options: InspectionOptions
) -> InspectionEvidence:
    decoded = decode_uploaded_image(payload, filename=filename, content_type=content_type)
    result = InspectionEngine().inspect_harness(
        decoded,
        variant=options.variant,
        config=options.model_dump(exclude={"variant", "colour_region"}),
    )
    graph = result.graph
    if graph is None:
        raise RuntimeError("Graph evidence was unavailable")
    colour = None
    if options.colour_region is not None:
        colour = ColourEvidence.from_result(
            ColorInspectionService().inspect(decoded, **options.colour_region.model_dump())
        )

    return InspectionEvidence(
        source_filename=filename,
        source_sha256=hashlib.sha256(payload).hexdigest(),
        engine_version=ENGINE_VERSION,
        summary=result.to_summary_dict(),
        nodes=[{**asdict(node), **asdict(node.point)} for node in graph.nodes],
        unresolved_segment_count=graph.unresolved_segment_count,
        colour_status="ENGINEERING_ONLY" if colour else "NOT_EVALUATED",
        colour=colour,
        annotated_image="data:image/png;base64," + base64.b64encode(encode_annotated_png(result)).decode("ascii"),
        report_image=_png_data_url(ReportingService._annotate_measurements(graph)),
        csv=inspection_csv_bytes(result).decode("utf-8"),
    )


@router.post("/inspections/process", response_model=InspectionEvidence)
async def process_inspection(
    image: UploadFile = File(...),
    options: str = Form("{}"),
) -> InspectionEvidence:
    try:
        settings = InspectionOptions.model_validate_json(options)
    except ValidationError as error:
        raise HTTPException(422, "Invalid inspection options") from error
    filename = PurePosixPath((image.filename or "").replace("\\", "/")).name
    payload = await image.read(MAX_UPLOAD_BYTES + 1)
    await image.close()
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "The uploaded file exceeds the 15 MB limit")
    try:
        return await run_in_threadpool(_inspect_upload, payload, filename, image.content_type, settings)
    except (UploadedImageValidationError, ValueError) as error:
        raise HTTPException(422, str(error)) from error
    except (RuntimeError, cv2.error) as error:
        raise HTTPException(500, "Inspection processing failed") from error


@router.post("/inspections/demo/process", deprecated=True)
@router.get("/reports/demo", deprecated=True)
@router.get("/reports/demo/export.csv", deprecated=True)
def retired_demo_workflow() -> None:
    raise HTTPException(410, "This demo workflow is retired. Submit an image to /api/inspections/process.")
