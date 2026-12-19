"""Screenshot pre-scaling and coordinate mapping helpers."""

from __future__ import annotations

import base64
import io
import math
from dataclasses import dataclass
from typing import Literal

from PIL import Image

CoordinateMode = Literal["image_pixels", "normalized_1000"]


@dataclass(frozen=True)
class ImageGeometry:
    """Mapping between the driver's capture and the image the model sees."""

    orig_width: int
    orig_height: int
    width: int
    height: int

    @property
    def scale_x(self) -> float:
        return self.orig_width / self.width

    @property
    def scale_y(self) -> float:
        return self.orig_height / self.height


@dataclass(frozen=True)
class ScaledImage:
    """Encoded screenshot with geometry that can be cached separately."""

    base64_data: str
    mime_type: str
    geometry: ImageGeometry


def prepare_screenshot(
    raw_bytes_or_b64: bytes | str,
    *,
    max_edge: int = 1280,
    max_bytes: int,
) -> ScaledImage:
    """Fit the screenshot to the model's limits before reporting its dimensions.

    Args:
        raw_bytes_or_b64: PNG or JPEG from cua-driver.
        max_edge: Longest edge in pixels.
        max_bytes: Exclusive byte limit for model input.

    Returns:
        The encoded screenshot and the scale back to driver coordinates.
    """
    if isinstance(raw_bytes_or_b64, str):
        data = base64.b64decode(raw_bytes_or_b64.split(",", 1)[-1])
    else:
        data = raw_bytes_or_b64

    with Image.open(io.BytesIO(data)) as img:
        original = img.size
        size = original
        mime = Image.MIME[img.format]
        if max(size) > max_edge or len(data) >= max_bytes:
            with img.convert("RGB") as preview:
                mime = "image/jpeg"
                while True:
                    preview.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
                    size = preview.size
                    out = io.BytesIO()
                    preview.save(out, format="JPEG", quality=85, optimize=True)
                    data = out.getvalue()
                    if len(data) < max_bytes:
                        break
                    max_edge = int(max(size) * math.sqrt(max_bytes / len(data)) * 0.95)

    return ScaledImage(
        base64_data=base64.b64encode(data).decode("ascii"),
        mime_type=mime,
        geometry=ImageGeometry(*original, *size),
    )


def map_coordinates(
    x: float,
    y: float,
    *,
    coord_mode: CoordinateMode,
    scaled: ImageGeometry | None,
) -> tuple[float, float]:
    """Map model-supplied coordinates back into the driver's screenshot pixel space."""
    if scaled is None:
        return x, y
    if coord_mode == "normalized_1000":
        mapped_x = (max(0.0, min(1000.0, float(x))) / 1000.0) * scaled.orig_width
        mapped_y = (max(0.0, min(1000.0, float(y))) / 1000.0) * scaled.orig_height
    else:
        mapped_x = float(x) * scaled.scale_x
        mapped_y = float(y) * scaled.scale_y

    clamped_x = max(0.0, min(float(max(0, scaled.orig_width - 1)), mapped_x))
    clamped_y = max(0.0, min(float(max(0, scaled.orig_height - 1)), mapped_y))
    return round(clamped_x, 1), round(clamped_y, 1)
