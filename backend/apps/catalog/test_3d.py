"""3D showroom: model upload validation, API payload, the has_3d filter and the admin preview."""

import struct

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Collection, Product, ProductHotspot, ProductType, validate_glb
from .testing import TempMediaMixin


def glb_bytes() -> bytes:
    """Smallest well-formed GLB header plus an empty JSON chunk."""
    body = b'{"asset":{"version":"2.0"}}'
    body += b" " * (-len(body) % 4)
    return struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(body)) + struct.pack("<I4s", len(body), b"JSON") + body


def uploaded_glb(name="piece.glb", data=None) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, data if data is not None else glb_bytes(), "model/gltf-binary")


@override_settings(LOCAL_PREVIEW_ADMIN=False)
class Showroom3DTests(TempMediaMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        collection = Collection.objects.create(slug="nakheel", name_ar="نخيل", is_active=True)
        kind = ProductType.objects.create(slug="trays", name_ar="صواني")
        cls.with_model = Product.objects.create(
            slug="tray-3d", name_ar="صينية", collection=collection, product_type=kind, is_active=True
        )
        cls.plain = Product.objects.create(
            slug="tray-flat", name_ar="صينية مسطحة", collection=collection, product_type=kind, is_active=True
        )

    def setUp(self):
        self.with_model.model_3d.save("tray.glb", uploaded_glb(), save=True)

    def test_validator_accepts_glb_and_refuses_others(self):
        validate_glb(uploaded_glb())
        bad = [
            uploaded_glb("model.gltf"),  # wrong extension
            uploaded_glb(data=b"not a model at all"),  # wrong magic
            uploaded_glb(data=struct.pack("<4sII", b"glTF", 1, 12)),  # glTF 1.0
        ]
        for f in bad:
            with self.subTest(name=f.name), self.assertRaises(ValidationError):
                validate_glb(f)

    def test_detail_payload_has_model_material_and_hotspots(self):
        ProductHotspot.objects.create(
            product=self.with_model, kind="note", title_ar="مقبض", text_ar="نحاس", position="0 0.42 0.23", order=2
        )
        ProductHotspot.objects.create(
            product=self.with_model, kind="dimensions", title_ar="المقاسات", position="0.2 0.1 0.2", order=1
        )
        data = self.client.get("/api/products/tray-3d/").json()
        self.assertTrue(data["has_3d"])
        self.assertIn("/3d/", data["model_3d"])
        self.assertEqual(data["model_material"], "wood")
        self.assertEqual([h["kind"] for h in data["hotspots"]], ["dimensions", "note"])
        flat = self.client.get("/api/products/tray-flat/").json()
        self.assertIsNone(flat["model_3d"])
        self.assertEqual(flat["hotspots"], [])
        self.assertFalse(flat["has_3d"])

    def test_has_3d_filter(self):
        slugs = [p["slug"] for p in self.client.get("/api/products/?has_3d=1").json()["results"]]
        self.assertEqual(slugs, ["tray-3d"])

    def test_hotspot_validation(self):
        spot = ProductHotspot(product=self.with_model, kind="note", title_ar="بلا نص", position="0 0 0")
        with self.assertRaises(ValidationError):
            spot.full_clean()
        spot = ProductHotspot(product=self.with_model, kind="finish", title_ar="السطح", position="0 0.5")
        with self.assertRaises(ValidationError):
            spot.full_clean()  # two numbers, not three

    def test_admin_shows_preview_and_hotspot_tab(self):
        user = User.objects.create_superuser("owner", "owner@example.com", "x")
        self.client.force_login(user)
        response = self.client.get(reverse("admin:catalog_piece_change", args=[self.with_model.pk]))
        self.assertContains(response, 'id="kent-model-preview"')
        self.assertContains(response, 'name="model_3d"')
        self.assertContains(response, "hotspots-TOTAL_FORMS")
        response = self.client.get(reverse("admin:catalog_piece_change", args=[self.plain.pk]))
        self.assertNotContains(response, 'id="kent-model-preview"')
