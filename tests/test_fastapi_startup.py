import hashlib
from pathlib import Path

import pytest

from app.main import app


def test_startup_and_upload_contract() -> None:
    schema = app.openapi()
    assert "multipart/form-data" in schema["paths"]["/api/inspections/process"]["post"]["requestBody"]["content"]
    assert "InspectionEvidence" in schema["components"]["schemas"]


@pytest.mark.parametrize(("page", "digest"), [
    ("DashboardPage", "bb1d68d3c55b95a69d979c3d1da9f307866d61a51346f4be19c8713260b43389"),
    ("CamerasPage", "02d95d0e6e557ef4ce1c61174f8c66fde8548d9e4c5febefe7589d6b14461a78"),
])
def test_protected_page_source(page: str, digest: str) -> None:
    source = Path(__file__).resolve().parents[1] / "frontend" / "src" / "pages" / f"{page}.tsx"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == digest
