"""Source-oriented exports and provisional LabelMe geometry import."""
from hashlib import sha256
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from app.services.cloud_io import decode_uploaded_image
from .characterize import save_png
from .ingest import open_source
from .metrics import unpack_mask
from .records import Annotation, Evidence, Feature, Geometry


def source_images(manifest, image_ids):
    """Read each authorized source at most once. Check both archive and JPEG identity."""
    pending = {row["image_id"]: row for row in manifest["images"] if row["image_id"] in image_ids}
    if pending.keys() != image_ids or any(row["decode_status"] != "DECODED" for row in pending.values()):
        raise ValueError("Select decoded image identifiers from the manifest")
    for source in manifest["sources"]:
        needed = {row["member"]: row for row in pending.values() if row["source_id"] == source["source_id"]}
        if not needed:
            continue
        with open_source(Path(source["path"]), set(needed)) as (actual, members):
            if actual["sha256"] != source["sha256"] or actual["source_id"] != source["source_id"]:
                raise ValueError("Source differs from manifest")
            for member, _, payload, _ in members:
                record = needed[member]
                if payload is None or sha256(payload).hexdigest() != record["sha256"]:
                    raise ValueError("Source image no longer matches the manifest")
                image = decode_uploaded_image(payload, filename=member, content_type=None)
                if image.shape[:2] != (record["height"], record["width"]):
                    raise ValueError("Decoded source dimensions differ from manifest")
                del pending[record["image_id"]]
                yield record, image
    if pending:
        raise ValueError("One or more selected images were missing from the source")


def export_image(manifest, image_id, destination):
    filename = destination / f"{image_id}.png"
    for _, image in source_images(manifest, {image_id}):
        save_png(filename, Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB)))
    return filename


def geometry_mask(geometry: Geometry, width: int, height: int):
    if geometry.kind == "mask_rle":
        return unpack_mask(geometry.counts, width, height)
    if geometry.kind != "polygon" or any(not (0 <= x < width and 0 <= y < height)
                                          for x, y in geometry.coordinates):
        raise ValueError("A mask polygon must be inside the decoded image")
    # Fixed-point coordinates retain subpixel vertices; OpenCV fills the boundary.
    points = np.rint(np.asarray(geometry.coordinates) * 256).astype(np.int32)
    if not cv2.contourArea(points):
        raise ValueError("Mask polygon has zero area")
    mask = np.zeros((height, width), np.uint8)
    cv2.fillPoly(mask, [points], 1, shift=8)
    return mask.astype(bool)


def mask_runs(mask):
    pixels = mask.ravel()
    changes = np.flatnonzero(pixels[1:] != pixels[:-1]) + 1
    runs = np.diff(np.r_[0, changes, pixels.size]).tolist()
    if pixels[0]:
        runs.insert(0, 0)
    return runs


def import_labelme(document, image_id, manifest):
    record = next((row for row in manifest["images"] if row["image_id"] == image_id), None)
    if not record or record["decode_status"] != "DECODED":
        raise ValueError("Select a decoded image identifier from the manifest")
    width, height = record["width"], record["height"]
    if (document.get("imagePath") != f"{image_id}.png"
            or (document.get("imageWidth"), document.get("imageHeight")) != (width, height)):
        raise ValueError("LabelMe document must refer to the exported source image with unchanged dimensions")
    shapes = document.get("shapes")
    if not isinstance(shapes, list):
        raise ValueError("LabelMe shapes must be an array")
    digest = sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()
    evidence = Evidence(source=f"labelme_canonical_json_sha256:{digest}")
    geometries = {"point": "point", "polygon": "polygon", "line": "polyline", "linestrip": "polyline"}
    features = []
    foreground = np.zeros((height, width), bool)
    holes = np.zeros_like(foreground)
    has_foreground = False
    for i, shape in enumerate(shapes, 1):
        kind = shape.get("shape_type") if isinstance(shape, dict) else None
        if not isinstance(kind, str) or kind not in geometries:
            raise ValueError("LabelMe import accepts point, polygon, line and linestrip shapes")
        label = shape.get("label")
        geometry = Geometry(kind=geometries[kind], coordinates=shape.get("points"))
        if label in ("harness_foreground", "harness_foreground_hole"):
            mask = geometry_mask(geometry, width, height)
            if label == "harness_foreground":
                foreground |= mask
                has_foreground = True
            else:
                holes |= mask
            continue
        features.append(Feature(
            feature_id=f"labelme-{i}", annotation_type=label, geometry=geometry,
            state="PROVISIONAL", visibility="UNKNOWN", evidence=evidence,
        ))
    if np.any(holes & ~foreground):
        raise ValueError("Foreground holes must be inside the foreground polygon union")
    if has_foreground:
        features.append(Feature(feature_id="labelme-foreground", annotation_type="harness_foreground",
                                geometry=Geometry(kind="mask_rle", counts=mask_runs(foreground & ~holes)),
                                state="PROVISIONAL", visibility="UNKNOWN", evidence=evidence))
    return Annotation(image_id=image_id, width=width, height=height, features=features)
