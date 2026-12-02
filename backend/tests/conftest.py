from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from app.api.routes import images


@pytest.fixture(autouse=True)
def optional_private_demo_image(tmp_path, monkeypatch):
    """Use the private sample when available, or an isolated test-only JPEG."""
    if images.resolve_demo_image() is not None:
        return
    directory = tmp_path / "data" / "test_images"
    directory.mkdir(parents=True)
    image = np.full((550, 520, 3), 245, dtype=np.uint8)
    cv2.line(image, (70, 180), (440, 180), (12, 12, 12), 12)
    cv2.line(image, (250, 180), (250, 470), (12, 12, 12), 12)
    cv2.rectangle(image, (340, 420), (390, 454), (200, 60, 25), -1)
    assert cv2.imwrite(str(directory / images.DEMO_IMAGE_LOGICAL_NAME), image)
    monkeypatch.setattr(images, "get_settings", lambda: SimpleNamespace(project_root=tmp_path))
