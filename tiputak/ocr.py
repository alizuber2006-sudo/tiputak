"""Read the text in a screenshot. Everything happens in memory, on this computer."""

import io
from functools import lru_cache

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 20_000_000


@lru_cache(maxsize=1)
def load_reader():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()


def read_screenshot(content: bytes) -> str:
    """Return the text found, one line per line in the image."""
    if len(content) > MAX_IMAGE_BYTES:
        raise ValueError("The image is larger than 5 MB")
    try:
        image = Image.open(io.BytesIO(content), formats=["PNG", "JPEG", "WEBP"])
        # Check the size before decoding: a tiny file can hold a giant image.
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("The image has too many pixels")
        image = ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("This file is not a readable PNG, JPG or WebP image") from error

    lines, _ = load_reader()(np.asarray(image)[:, :, ::-1])  # the reader expects BGR colours
    return "\n".join(line[1] for line in lines or [])
