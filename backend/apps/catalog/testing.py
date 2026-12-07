"""Shared test helpers: temporary media storage and tiny generated images."""

import io
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image


def jpeg_bytes(width=64, height=48, color=(250, 250, 250)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buf, "JPEG")
    return buf.getvalue()


def uploaded_jpeg(name="test.jpg", **kwargs) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, jpeg_bytes(**kwargs), content_type="image/jpeg")


class TempMediaMixin:
    """Point the public and private storages at a throwaway folder for the test class."""

    @classmethod
    def setUpClass(cls):
        cls._media_dir = Path(tempfile.mkdtemp(prefix="kent-test-media-"))
        storages = {
            **settings.STORAGES,
            "default": {
                **settings.STORAGES["default"],
                "OPTIONS": {"location": cls._media_dir / "public", "base_url": "/media/public/"},
            },
            "private": {
                **settings.STORAGES["private"],
                "OPTIONS": {"location": cls._media_dir / "private", "base_url": None},
            },
        }
        cls._media_override = override_settings(STORAGES=storages)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._media_dir, ignore_errors=True)
