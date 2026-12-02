"""Read-only dataset discovery and image characterization."""
from __future__ import annotations

from collections import defaultdict
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import struct
import tempfile
import warnings
import zipfile

import cv2
import numpy as np
from PIL import ExifTags, Image, UnidentifiedImageError

from app.services.cloud_io import (
    MAX_UPLOAD_BYTES, SUPPORTED_SUFFIXES, UploadedImageValidationError, decode_uploaded_image,
)

MAX_MEMBERS = 5_000
MAX_TOTAL_BYTES = 4 * 1024**3
MAX_CENTRAL_BYTES = 16 * 1024**2
PROJECT = Path(__file__).resolve().parents[3]
PRIVATE_ROOT = PROJECT / "data/phase01-private"


def private_directory(path: Path) -> Path:
    path = path.expanduser().resolve()
    # Also recognize a parent checkout when running from a nested source tree.
    for ancestor in path.parents:
        if (ancestor / ".git").exists() and path != ancestor / "data/phase01-private":
            if ancestor / "data/phase01-private" not in path.parents:
                raise ValueError("Use data/phase01-private or a directory outside Git worktrees")
    if (path / ".git").exists() or path == PROJECT:
        raise ValueError("Use a dedicated private output directory")
    if PROJECT in path.parents and path != PRIVATE_ROOT and PRIVATE_ROOT not in path.parents:
        raise ValueError("Use data/phase01-private for outputs inside the source tree")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


@contextmanager
def private_output(path: Path, mode: str = "w"):
    """Publish a complete result atomically; a failed write leaves the prior file intact."""
    stream = tempfile.NamedTemporaryFile(mode=mode, dir=path.parent, delete=False,
                                         encoding="utf-8" if mode == "w" else None)
    temporary = Path(stream.name)
    try:
        with stream:
            yield stream
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_json(path: Path, data) -> None:
    with private_output(path) as stream:
        json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def digest_file(path: Path) -> str:
    with path.open("rb") as stream:
        return sha256_iter(stream)


def sha256_iter(stream) -> str:
    digest = sha256()
    while block := stream.read(1024 * 1024):
        digest.update(block)
    return digest.hexdigest()


def gain_group(name: str) -> str | None:
    match = re.findall(r"(?<!\d)(\d+)\s*gain\b", name, re.I)
    return f"{match[0]}Gain" if len(match) == 1 else None


def zip_budget(path: Path) -> None:
    """Bound central directory allocation before opening the ZIP; require single-disk ZIP32."""
    size = path.stat().st_size
    if size > MAX_TOTAL_BYTES:
        raise ValueError("ZIP exceeds the source size limit")
    with path.open("rb") as stream:
        stream.seek(max(size - 65_557, 0))
        tail = stream.read()
    position = tail.rfind(b"PK\x05\x06")
    if position < 0 or len(tail) - position < 22:
        raise zipfile.BadZipFile("Missing ZIP end record")
    _, disk, directory_disk, disk_count, count, directory_size, offset, comment_size = (
        struct.unpack_from("<4s4H2LH", tail, position)
    )
    end_offset = size - len(tail) + position
    # ZipFile checks for a ZIP64 locator even when the end record contains ZIP32 values.
    with path.open("rb") as stream:
        stream.seek(max(0, end_offset - 20))
        zip64 = end_offset >= 20 and stream.read(4) == b"PK\x06\x07"
    if (zip64 or disk or directory_disk or count != disk_count or count > MAX_MEMBERS
            or directory_size > MAX_CENTRAL_BYTES or offset + directory_size != end_offset
            or len(tail) - position != 22 + comment_size):
        raise ValueError("Unsupported ZIP layout or archive budget exceeded")


def safe_members(archive: zipfile.ZipFile):
    entries = archive.infolist()
    if len(entries) > MAX_MEMBERS or sum(x.file_size for x in entries) > MAX_TOTAL_BYTES:
        raise ValueError("ZIP expansion budget exceeded")
    seen = set()
    for entry in entries:
        name = entry.orig_filename
        parts = name.rstrip("/").split("/")
        if (not name or "\\" in name or "\x00" in name or PureWindowsPath(name).drive
                or any(part in {"", ".", ".."} for part in parts)
                or stat.S_ISLNK(entry.external_attr >> 16) or entry.flag_bits & 1
                or name in seen):
            raise ValueError("ZIP contains an unsafe, encrypted or ambiguous member")
        seen.add(name)
    return entries


def directory_images(path: Path):
    files = []
    total = 0
    visited = 0
    for root, dirs, names in os.walk(path, followlinks=False):
        dirs[:] = [name for name in dirs if not (Path(root) / name).is_symlink()]
        visited += len(dirs) + len(names)
        if visited > MAX_MEMBERS:
            raise ValueError("Directory entry budget exceeded")
        for name in names:
            file = Path(root) / name
            if file.suffix.lower() in SUPPORTED_SUFFIXES and not file.is_symlink() and file.is_file():
                size = file.stat().st_size
                total += size
                files.append((file.relative_to(path).as_posix(), size, file))
    if len(files) > MAX_MEMBERS or total > MAX_TOTAL_BYTES:
        raise ValueError("Directory budget exceeded")
    return files


def read_bounded(stream, size: int) -> bytes:
    payload = stream.read(min(size, MAX_UPLOAD_BYTES) + 1)
    if len(payload) != size or len(payload) > MAX_UPLOAD_BYTES:
        raise ValueError("Image size differs from the bounded source record")
    return payload


@contextmanager
def open_source(path: Path, selected: set[str] | None = None):
    """Yield source metadata and a streaming iterator of member, declared size, bytes, error."""
    path = path.resolve(strict=True)
    source = {"path": str(path), "gain_group": gain_group(path.stem if path.is_file() else path.name),
              "source_id": sha256(("dataset-source-v1:" + path.name).encode()).hexdigest()}

    def contents(entries, opener):
        for name, size, item in sorted(entries, key=lambda entry: entry[0]):
            if selected is not None and name not in selected:
                continue
            try:
                if size > MAX_UPLOAD_BYTES:
                    raise ValueError("Image exceeds encoded byte limit")
                with opener(item) as stream:
                    payload = read_bounded(stream, size)
            except (OSError, ValueError, RuntimeError, NotImplementedError, EOFError, zipfile.BadZipFile) as exc:
                yield name, size, None, str(exc)
            else:
                yield name, size, payload, None

    if path.is_dir():
        files = directory_images(path)
        yield source | {"kind": "directory", "sha256": None, "entry_count": len(files)}, (
            contents(files, lambda item: item.open("rb"))
        )
    elif path.is_file() and path.suffix.lower() == ".zip":
        zip_budget(path)
        with zipfile.ZipFile(path) as archive:
            entries = safe_members(archive)
            files = [(e.filename, e.file_size, e) for e in entries
                     if not e.is_dir() and Path(e.filename).suffix.lower() in SUPPORTED_SUFFIXES
                     and not any(part == "__MACOSX" or part.startswith("._") for part in e.filename.split("/"))]
            yield source | {"kind": "zip", "sha256": digest_file(path), "entry_count": len(entries),
                            "excluded_entries": len(entries) - len(files)}, contents(files, archive.open)
    else:
        raise ValueError("Dataset sources must be ZIP archives or directories")


def image_id(source_id: str, member: str, digest: str | None) -> str:
    return sha256(json.dumps([source_id, member, digest]).encode()).hexdigest()


def decode_record(source, member, size, payload, error):
    digest = sha256(payload).hexdigest() if payload is not None else None
    record = {
        "image_id": image_id(source["source_id"], member, digest),
        "source_id": source["source_id"], "member": member, "sha256": digest,
        "gain_group": source["gain_group"], "file_size": size, "decode_status": "FAILED",
        "error": error, "format": None, "width": None, "height": None, "channels": None,
        "bit_depth": None, "raw_width": None, "raw_height": None, "raw_mode": None,
        "raw_channels": None, "source_bit_depth": None, "exif": {},
        "capture_timestamp": None, "orientation": None, "metadata_provenance": {
            "gain_group": "source_name_label" if source["gain_group"] else None,
            "encoded_fields": "file_header", "exif": "embedded_unverified",
            "geometry": "station_decoder_exif_transposed",
        },
    }
    if payload is None:
        return record, None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(payload)) as probe:
                record.update(format=probe.format, raw_width=probe.width, raw_height=probe.height,
                              raw_mode=probe.mode, raw_channels=len(probe.getbands()))
                if probe.format == "PNG" and len(payload) > 24:
                    record["source_bit_depth"] = payload[24]
                if probe.format == "JPEG":
                    record["source_bit_depth"] = getattr(probe, "bits", None)
                try:
                    root = probe.getexif()
                    exif = dict(root)
                    exif.update(root.get_ifd(34665))
                    gps = root.get_ifd(34853)
                    record["exif"] = {ExifTags.TAGS.get(k, str(k)): str(v) for k, v in exif.items()}
                    if gps:
                        record["exif"]["GPS"] = {ExifTags.GPSTAGS.get(k, str(k)): str(v) for k, v in gps.items()}
                    timestamp = record["exif"].get("DateTimeOriginal", "").strip()
                    record["capture_timestamp"] = timestamp or None
                    orientation = root.get(274)
                    record["orientation"] = orientation if type(orientation) is int and 1 <= orientation <= 8 else None
                except (TypeError, ValueError, OSError, SyntaxError, struct.error) as exc:
                    record["metadata_error"] = type(exc).__name__
            image = decode_uploaded_image(payload, filename=member, content_type=None)
    except UploadedImageValidationError as exc:
        record["error"] = str(exc)
        return record, None
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, struct.error,
            Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        record["error"] = f"Image header could not be decoded ({type(exc).__name__})"
        return record, None
    record.update(decode_status="DECODED", height=image.shape[0], width=image.shape[1],
                  channels=image.shape[2], bit_depth=image.dtype.itemsize * 8)
    return record, image


def distribution(values):
    values = np.asarray(values, dtype=float)
    return dict(zip(("min", "p05", "median", "p95", "max"), np.percentile(values, [0, 5, 50, 95, 100]).tolist())) | {
        "mean": float(values.mean()), "count": len(values),
    }


def image_quality(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    hist = np.bincount(gray.ravel(), minlength=256)
    cumulative = hist.cumsum()
    # Use the first bin whose cumulative proportion reaches the requested quantile.
    p05, median, p95 = np.searchsorted(cumulative, gray.size * np.array([.05, .5, .95]))
    laplacian = cv2.Laplacian(gray, cv2.CV_32F, ksize=1)
    residual = cv2.absdiff(gray, cv2.medianBlur(gray, 3))
    tile_means = [tile.mean() for row in np.array_split(gray, 8, axis=0)
                  for tile in np.array_split(row, 8, axis=1)]
    metrics = {
        "mean_luma": float(gray.mean()), "median_luma": int(median),
        "std_luma": float(gray.std()), "p05_luma": int(p05), "p95_luma": int(p95),
        "dynamic_range": int(p95 - p05),
        "michelson_p05_p95": float((p95 - p05) / (p95 + p05)) if p95 + p05 else None,
        "dark_fraction": float(hist[:16].sum() / gray.size),
        "bright_fraction": float(hist[240:].sum() / gray.size),
        "shadow_clip_fraction": float(hist[0] / gray.size),
        "highlight_clip_fraction": float(hist[-1] / gray.size),
        "saturated_channel_fraction": float(np.mean(image.max(axis=2) == 255)),
        "laplacian_variance": float(laplacian.var(dtype=np.float64)),
        "edge_density": float(np.count_nonzero(cv2.Canny(gray, 50, 150)) / gray.size),
        "local_illumination_std": float(np.std(tile_means)),
        "median_filter_residual_mae": float(residual.mean()),
    }
    channels = {}
    for name, channel in zip(("blue", "green", "red"), cv2.split(image)):
        counts = np.bincount(channel.ravel(), minlength=256)
        channels[name] = {"mean": float(channel.mean()), "std": float(channel.std()),
                          "histogram": counts.reshape(16, 16).sum(axis=1).tolist()}
    return metrics, hist.reshape(16, 16).sum(axis=1).tolist(), channels, gray


def grouped_summary(rows, keys):
    groups = defaultdict(list)
    for row in rows:
        groups[row["gain_group"] or "unknown"].append(row)
    return {group: {"count": len(items), "metrics": {
        key: distribution(values) for key in keys
        if (values := [item[key] for item in items if item.get(key) is not None])
    }} for group, items in sorted(groups.items())}
