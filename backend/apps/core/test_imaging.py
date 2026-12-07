from io import BytesIO
from unittest.mock import patch

from django.core.files.base import ContentFile
from django.test import SimpleTestCase, override_settings
from PIL import Image

from .imaging import EnsureWebPMode, image_payload
from .models import MediaSlot


class ImagePayloadTests(SimpleTestCase):
    @override_settings(
        STORAGES={"default": {"BACKEND": "django.core.files.storage.InMemoryStorage"}}
    )
    def test_explicit_generation_still_produces_a_resized_webp(self):
        source = BytesIO()
        Image.new("RGB", (800, 400)).save(source, format="PNG")
        slot = MediaSlot(key="HERO_MAIN")
        slot.image.save("qa.png", ContentFile(source.getvalue()), save=False)

        thumbnail = slot.image_thumb
        thumbnail.generate(force=True)

        with thumbnail.storage.open(thumbnail.name) as result:
            image = Image.open(result)
            self.assertEqual(image.format, "WEBP")
            self.assertEqual(image.size, (480, 240))

    def test_reading_public_image_urls_does_not_generate_images(self):
        slot = MediaSlot(key="HERO_MAIN", image="slots/qa.jpg")

        with patch("imagekit.cachefiles.ImageCacheFile.generate") as generate:
            payload = image_payload(slot, "image", alt="Example")

        generate.assert_not_called()
        self.assertEqual(payload["alt"], "Example")
        self.assertEqual(set(payload["renditions"]), {"thumb", "card", "large", "zoom"})
        self.assertTrue(payload["src"].endswith(".webp"))

    def test_empty_image_slot_has_no_payload(self):
        self.assertIsNone(image_payload(MediaSlot(key="HERO_MAIN"), "image"))

    def test_webp_conversion_preserves_transparency(self):
        source = Image.new("LA", (1, 1), (120, 64))
        converted = EnsureWebPMode().process(source)

        self.assertEqual(converted.mode, "RGBA")
        self.assertEqual(converted.getpixel((0, 0))[3], 64)

    def test_print_colour_image_is_converted_to_rgb(self):
        converted = EnsureWebPMode().process(Image.new("CMYK", (1, 1)))

        self.assertEqual(converted.mode, "RGB")
