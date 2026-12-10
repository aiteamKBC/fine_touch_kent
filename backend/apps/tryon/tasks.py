"""
Render a try-on: camera from the corners, light from the photo, Blender for the set and its
shadow, then the render laid over the photo. Run by django-q (inline in development).
"""

import io
import json
import logging
import shutil
import subprocess
import tempfile
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone
from PIL import Image

from .lighting import estimate_lighting
from .models import TryOn
from .solve import SolveError, focal_from_35mm, light_direction, solve_camera

log = logging.getLogger(__name__)
SCRIPT = Path(__file__).resolve().parent / "blender" / "render_tryon.py"


def blender_path() -> str | None:
    """The Blender executable from settings, if it exists on this machine."""
    path = getattr(settings, "BLENDER_PATH", "")
    if path and Path(path).is_file():
        return path
    return shutil.which(path) if path else None


def try_on_enabled() -> bool:
    return blender_path() is not None


def working_image(tryon: TryOn) -> Image.Image:
    """The photo at render size (longest side TRYON_MAX_SIDE)."""
    with tryon.photo.open("rb") as fh:
        image = Image.open(fh)
        image.load()
    image = image.convert("RGB")
    image.thumbnail((settings.TRYON_MAX_SIDE, settings.TRYON_MAX_SIDE))
    return image


def build_job(tryon: TryOn, image: Image.Image, workdir: Path) -> dict:
    w, h = image.size
    corners = [(x * w, y * h) for x, y in tryon.corners]
    hint = focal_from_35mm(tryon.focal_35mm, w, h) if tryon.focal_35mm else None
    camera = solve_camera(corners, w, h, tryon.desk_width_cm / 100, focal_px_hint=hint)
    light = tryon.lighting or {}
    product = tryon.product
    return {
        "width": w,
        "height": h,
        "samples": settings.TRYON_SAMPLES,
        "camera": camera,
        "model": product.model_3d.path,
        "finish": (
            {"material": product.model_material, "color": tryon.finish.swatch_hex}
            if tryon.finish and product.model_material
            else None
        ),
        "light": {
            "direction": light_direction(camera, light.get("azimuth", 20), light.get("elevation", 55)),
            "warmth": light.get("warmth", 0.35),
            "brightness": light.get("brightness", 0.6),
        },
        "output": str(workdir / "set.png"),
    }


def render_try_on(tryon_id) -> None:
    tryon = TryOn.objects.select_related("product", "finish").filter(pk=tryon_id).first()
    if not tryon or tryon.status not in (TryOn.Status.QUEUED, TryOn.Status.RUNNING):
        return
    blender = blender_path()
    if not blender:
        tryon.status = TryOn.Status.UNAVAILABLE
        tryon.error = "BLENDER_PATH is not set or does not exist on this server."
        tryon.save(update_fields=["status", "error", "updated_at"])
        return
    tryon.status = TryOn.Status.RUNNING
    tryon.save(update_fields=["status", "updated_at"])
    try:
        image = working_image(tryon)
        tryon.lighting = estimate_lighting(image)
        with tempfile.TemporaryDirectory(prefix="kent-tryon-", dir=settings.TRYON_WORK_DIR or None) as tmp:
            workdir = Path(tmp)
            job = build_job(tryon, image, workdir)
            (workdir / "job.json").write_text(json.dumps(job), encoding="utf-8")
            run = subprocess.run(  # noqa: S603 — fixed executable and script, data via job.json
                [blender, "--background", "--factory-startup", "--python", str(SCRIPT), "--", str(workdir / "job.json")],
                capture_output=True,
                text=True,
                timeout=settings.TRYON_TIMEOUT,
            )
            output = workdir / "set.png"
            if run.returncode != 0 or not output.is_file():
                raise RuntimeError(f"Blender exited {run.returncode}: {(run.stderr or run.stdout)[-240:]}")
            rendered = Image.open(output).convert("RGBA")
            rendered.load()
        if rendered.size != image.size:
            rendered = rendered.resize(image.size)
        final = Image.alpha_composite(image.convert("RGBA"), rendered).convert("RGB")
        buf = io.BytesIO()
        final.save(buf, "JPEG", quality=88)
        tryon.result.save(f"{tryon.pk}.jpg", ContentFile(buf.getvalue()), save=False)
        tryon.status = TryOn.Status.DONE
        tryon.error = ""
    except SolveError as exc:
        tryon.status = TryOn.Status.FAILED
        tryon.error = f"corners: {exc}"
    except subprocess.TimeoutExpired:
        tryon.status = TryOn.Status.FAILED
        tryon.error = f"Blender took longer than {settings.TRYON_TIMEOUT}s"
    except Exception as exc:  # noqa: BLE001 — record it, the customer gets a short message
        log.exception("Try-on %s failed", tryon.pk)
        tryon.status = TryOn.Status.FAILED
        tryon.error = str(exc)[:300]
    tryon.save()
    delete_expired()


def delete_expired() -> int:
    """Customer photos and results are kept TRYON_KEEP_DAYS, then deleted with their request."""
    old = TryOn.objects.filter(created_at__lt=timezone.now() - timedelta(days=settings.TRYON_KEEP_DAYS))
    count = 0
    for tryon in old:
        tryon.delete_files()
        tryon.delete()
        count += 1
    return count
