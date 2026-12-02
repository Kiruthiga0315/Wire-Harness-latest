import asyncio
import base64
import csv
import hashlib
import io
import json

import cv2
import httpx
import numpy as np
import pytest

from app.api.routes.images import resolve_demo_image
from app.main import app


def request(method: str = "POST", path: str = "/api/inspections/process", **kwargs) -> httpx.Response:
    async def send():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(method, path, **kwargs)
    return asyncio.run(send())


def test_sample_upload_returns_measured_report_from_same_result() -> None:
    source = resolve_demo_image()
    assert source is not None
    original = source.read_bytes()
    response = request(files={"image": ("sample.jpeg", original, "image/jpeg")})
    assert response.status_code == 200, response.text
    evidence = response.json()
    summary = evidence["summary"]
    assert evidence["source_sha256"] == hashlib.sha256(original).hexdigest()
    assert evidence["coordinate_frame"] == "decoded_image_xy_top_left"
    assert evidence["calibration_status"] == "UNAVAILABLE"
    assert evidence["colour_status"] == "NOT_EVALUATED"
    assert evidence["colour"] is None
    assert summary["overall_status"] == "NOT_EVALUATED"
    assert not summary["detections"]
    assert summary["warnings"]
    assert all(rule["status"] in ("NOT_EVALUATED", "REVIEW_REQUIRED") for rule in summary["rule_results"])
    assert evidence["nodes"] and summary["branches"]
    assert all(node["x"] < summary["image"]["width"] and node["y"] < summary["image"]["height"] for node in evidence["nodes"])
    for key in ("annotated_image", "report_image"):
        raw = base64.b64decode(evidence[key].split(",", 1)[1])
        assert raw.startswith(b"\x89PNG\r\n\x1a\n")
        assert cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR).shape[:2] == (
            summary["image"]["height"], summary["image"]["width"]
        )
    rows = list(csv.DictReader(io.StringIO(evidence["csv"].lstrip("\ufeff"))))
    assert rows[0]["record_id"] == summary["inspection_id"]
    centreline = next(row for row in rows if row["record_id"] == "M-CENTRELINE")
    assert float(centreline["value"]) == next(m["value"] for m in summary["measurements"] if m["measurement_id"] == "M-CENTRELINE")
    assert centreline["unit"] == "px"
    assert source.read_bytes() == original


@pytest.mark.parametrize(("filename", "payload", "mime"), [
    ("bad.jpg", b"", "image/jpeg"),
    ("bad.jpg", b"corrupt", "image/jpeg"),
    ("bad.gif", b"GIF89a", "image/gif"),
])
def test_rejects_invalid_upload(filename, payload, mime) -> None:
    response = request(files={"image": (filename, payload, mime)})
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_configured_colour_is_evidence_only() -> None:
    image = np.full((80, 80, 3), (250, 45, 15), dtype=np.uint8)
    ok, png = cv2.imencode(".png", image)
    assert ok
    options = {"colour_region": {"expected_colour": "BLUE", "center_x": 40, "center_y": 40, "roi_width": 20, "roi_height": 20}}
    response = request(files={"image": ("synthetic.png", png.tobytes(), "image/png")}, data={"options": json.dumps(options)})
    assert response.status_code == 200, response.text
    assert response.json()["colour"]["status"] == "PASS"
    assert response.json()["colour_status"] == "ENGINEERING_ONLY"
    assert response.json()["summary"]["overall_status"] == "NOT_EVALUATED"


@pytest.mark.parametrize(("method", "path"), [
    ("POST", "/api/inspections/demo/process"),
    ("GET", "/api/reports/demo"),
    ("GET", "/api/reports/demo/export.csv"),
])
def test_legacy_mock_routes_cannot_issue_results(method, path) -> None:
    assert request(method, path).status_code == 410


def test_upload_allows_configured_browser_origin() -> None:
    response = request(
        "OPTIONS", headers={"Origin": "http://127.0.0.1:5173", "Access-Control-Request-Method": "POST"}
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
