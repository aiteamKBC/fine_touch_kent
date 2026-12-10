"""
Light in the customer's photo, so the set's shadows fall the same way as the room's.

Asks an OpenAI vision model (ChatGPT) for the main light's direction and colour. Optional: with
no OPENAI_API_KEY, or on any error, a soft light from above and slightly behind the photographer
is used, and the try-on still works.
"""

import base64
import io
import json
import logging

import requests
from django.conf import settings
from PIL import Image

log = logging.getLogger(__name__)

DEFAULT = {"azimuth": 20.0, "elevation": 55.0, "warmth": 0.35, "brightness": 0.6, "source": "default"}

PROMPT = (
    "This is a photo of a desk. Estimate the main light that falls on the desk top. "
    "Answer with JSON only: "
    '{"azimuth": degrees, "elevation": degrees, "warmth": 0-1, "brightness": 0-1}. '
    "azimuth: where the light comes from, seen from the photographer: 0 = from behind the "
    "photographer, 90 = from the right side of the photo, 180 = from the far side of the room, "
    "270 = from the left side. elevation: angle above the desk top (10 = low window light, "
    "80 = ceiling light straight above). warmth: 0 = cool daylight, 1 = warm lamp light. "
    "brightness: 0 = dim room, 1 = very bright."
)


def _small_jpeg(image: Image.Image, side=768) -> str:
    copy = image.convert("RGB")
    copy.thumbnail((side, side))
    buf = io.BytesIO()
    copy.save(buf, "JPEG", quality=80)
    return base64.b64encode(buf.getvalue()).decode()


def _clamp(value, low, high, default):
    try:
        return max(low, min(high, float(value)))
    except (TypeError, ValueError):
        return default


def estimate_lighting(image: Image.Image) -> dict:
    key = getattr(settings, "OPENAI_API_KEY", "")
    if not key:
        return dict(DEFAULT)
    try:
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": settings.OPENAI_VISION_MODEL,
                "response_format": {"type": "json_object"},
                "max_tokens": 120,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": PROMPT},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{_small_jpeg(image)}",
                                    "detail": "low",
                                },
                            },
                        ],
                    }
                ],
            },
            timeout=30,
        )
        response.raise_for_status()
        data = json.loads(response.json()["choices"][0]["message"]["content"])
    except Exception as exc:  # noqa: BLE001 — any failure falls back to the default light
        log.warning("Try-on lighting estimate failed: %s", exc)
        return dict(DEFAULT)
    return {
        "azimuth": _clamp(data.get("azimuth"), 0, 360, DEFAULT["azimuth"]) % 360,
        "elevation": _clamp(data.get("elevation"), 5, 89, DEFAULT["elevation"]),
        "warmth": _clamp(data.get("warmth"), 0, 1, DEFAULT["warmth"]),
        "brightness": _clamp(data.get("brightness"), 0, 1, DEFAULT["brightness"]),
        "source": "openai",
    }
