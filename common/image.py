# -*- coding: utf-8 -*-
"""
Image processing module.
Handles image conversion, resizing, and format transformations.
"""

import base64
import os
import requests
import logging
from io import BytesIO
from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True

logger = logging.getLogger(__name__)


def convert_image_to_base64(image_url: str) -> str:
    """
    Convert image from URL or local path to base64 data URI.

    Args:
        image_url: URL or local file path of the image

    Returns:
        Base64 data URI string, or empty string if conversion fails
    """
    try:
        if not image_url.startswith("http"):
            if not os.path.exists(image_url):
                return ""
            with open(image_url, "rb") as f:
                image_data = f.read()
        else:
            response = requests.get(
                image_url,
                timeout=15,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                },
            )
            response.raise_for_status()
            image_data = response.content

        with Image.open(BytesIO(image_data)) as img:
            # Handle images with transparency
            if img.mode in ["RGBA", "LA"] or "transparency" in img.info:
                background = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                background.paste(
                    img, mask=img.split()[-1] if img.mode in ["RGBA", "LA"] else None
                )
                img = background
            elif img.mode != "RGB":
                img = img.convert("RGB")

            # Save as JPEG with base64 encoding
            buffer = BytesIO()
            img.save(buffer, format="JPEG", quality=85, optimize=True)
            image_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
            return f"data:image/jpeg;base64,{image_base64}"
    except Exception as e:
        logger.error(f"Failed to convert image to base64: {str(e)}")
        return ""


def resize_image(image_path: str, max_size: tuple = (800, 800)) -> bytes:
    """
    Resize image to specified maximum size while maintaining aspect ratio.

    Args:
        image_path: Path to the image file
        max_size: Maximum width and height tuple

    Returns:
        Resized image data as bytes, or original data if resize fails
    """
    try:
        with Image.open(image_path) as img:
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            buffer = BytesIO()
            img.save(buffer, format=img.format or "PNG", quality=85)
            return buffer.getvalue()
    except Exception as e:
        logger.error(f"Failed to resize image: {str(e)}")
        with open(image_path, "rb") as f:
            return f.read()


def get_image_info(image_path: str) -> dict:
    """
    Get information about an image file.

    Args:
        image_path: Path to the image file

    Returns:
        Dictionary with image information (format, size, mode, etc.)
    """
    try:
        with Image.open(image_path) as img:
            return {
                "format": img.format,
                "width": img.width,
                "height": img.height,
                "mode": img.mode,
                "size": (
                    os.path.getsize(image_path) if os.path.exists(image_path) else 0
                ),
            }
    except Exception as e:
        logger.error(f"Failed to get image info: {str(e)}")
        return {}
