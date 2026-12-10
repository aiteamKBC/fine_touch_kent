import io
import json
import math
import struct
from pathlib import Path
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from apps.catalog.models import Collection, Finish, Product, ProductType
from apps.catalog.testing import TempMediaMixin

from . import tasks
from .models import TryOn
from .solve import SolveError, light_direction, order_corners, solve_camera


# ----------------------------------------------------------------------------- helpers


def project(eye, target, f, w, h, point):
    """Pinhole projection of a world point for a camera at eye looking at target (Z up)."""
    fwd = [target[i] - eye[i] for i in range(3)]
    n = math.sqrt(sum(x * x for x in fwd))
    fwd = [x / n for x in fwd]
    right = [fwd[1], -fwd[0], 0]
    n = math.hypot(right[0], right[1])
    right = [right[0] / n, right[1] / n, 0]
    down = [fwd[1] * right[2] - fwd[2] * right[1], fwd[2] * right[0] - fwd[0] * right[2], fwd[0] * right[1] - fwd[1] * right[0]]
    d = [point[i] - eye[i] for i in range(3)]
    x = sum(d[i] * right[i] for i in range(3))
    y = sum(d[i] * down[i] for i in range(3))
    z = sum(d[i] * fwd[i] for i in range(3))
    return (f * x / z + w / 2, f * y / z + h / 2)


def desk_corners(eye, target, f, w=2000, h=1500, width=1.6, depth=0.8):
    return [project(eye, target, f, w, h, p) for p in [(0, 0, 0), (width, 0, 0), (width, depth, 0), (0, depth, 0)]]


def jpeg(w=800, h=600, exif=None):
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (200, 190, 180)).save(buf, "JPEG", **({"exif": exif} if exif else {}))
    return SimpleUploadedFile("desk.jpg", buf.getvalue(), "image/jpeg")


def glb():
    body = b'{"asset":{"version":"2.0"}}'
    body += b" " * (-len(body) % 4)
    return SimpleUploadedFile(
        "set.glb", struct.pack("<4sII", b"glTF", 2, 20 + len(body)) + struct.pack("<I4s", len(body), b"JSON") + body
    )


CORNERS = json.dumps([[0.2, 0.75], [0.8, 0.75], [0.7, 0.45], [0.3, 0.45]])


# ----------------------------------------------------------------------------- camera maths


class SolveTests(TestCase):
    def test_recovers_camera_and_depth_from_an_angled_photo(self):
        for eye, target, f in [((0.2, -0.9, 0.9), (0.9, 0.5, 0.0), 1100), ((1.4, -1.5, 1.6), (0.7, 0.3, 0.2), 1800)]:
            with self.subTest(eye=eye):
                cam = solve_camera(desk_corners(eye, target, f), 2000, 1500, 1.6)
                self.assertEqual(cam["focal_source"], "edges")
                self.assertLess(math.dist(cam["position"], eye), 0.01)
                self.assertAlmostEqual(cam["desk_depth"], 0.8, places=2)

    def test_straight_on_photo_uses_exif_or_a_phone_lens(self):
        eye, target, f = (0.8, -1.2, 1.3), (0.8, 0.4, 0.0), 1400
        corners = desk_corners(eye, target, f)
        exact = solve_camera(corners, 2000, 1500, 1.6, focal_px_hint=f)
        self.assertEqual(exact["focal_source"], "exif")
        self.assertLess(math.dist(exact["position"], eye), 0.01)
        guessed = solve_camera(corners, 2000, 1500, 1.6)
        self.assertEqual(guessed["focal_source"], "typical")
        self.assertLess(math.dist(guessed["position"], eye), 0.15)

    def test_corner_order_does_not_matter(self):
        corners = desk_corners((0.2, -0.9, 0.9), (0.9, 0.5, 0.0), 1100)
        a = solve_camera(corners, 2000, 1500, 1.6)
        b = solve_camera(list(reversed(corners)), 2000, 1500, 1.6)
        self.assertLess(math.dist(a["position"], b["position"]), 1e-6)
        front_left, front_right = order_corners(corners)[:2]
        self.assertLess(front_left[0], front_right[0])

    def test_rejects_impossible_shapes(self):
        concave = [(0, 0), (4, 0), (1, 1), (0, 4)]
        for corners in (concave, [(0, 0), (1, 0), (2, 0), (3, 0)], [(0, 0)] * 4):
            with self.subTest(corners=corners), self.assertRaises(SolveError):
                solve_camera(corners, 100, 100, 1.6)

    def test_light_direction_follows_the_photo(self):
        cam = solve_camera(desk_corners((0.8, -1.2, 1.3), (0.8, 0.4, 0.0), 1400), 2000, 1500, 1.6, 1400)
        behind = light_direction(cam, 0, 45)
        right = light_direction(cam, 90, 45)
        self.assertLess(behind[1], 0)  # from the photographer's side (−Y)
        self.assertGreater(right[0], 0)  # from the photo's right (+X)
        self.assertAlmostEqual(math.sqrt(sum(v * v for v in right)), 1, places=6)


# ----------------------------------------------------------------------------- API and job


@override_settings(TRYON_RATE_LIMIT="100/m", OPENAI_API_KEY="")
class TryOnApiTests(TempMediaMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        collection = Collection.objects.create(slug="filora", name_ar="فيلورا", is_active=True)
        kind = ProductType.objects.create(slug="sets", name_ar="أطقم")
        cls.walnut = Finish.objects.create(slug="walnut", name_ar="جوز", swatch_hex="#5A3A22")
        cls.set = Product.objects.create(
            slug="filora-set", name_ar="طقم", collection=collection, product_type=kind, is_active=True
        )
        cls.set.finishes.add(cls.walnut)
        cls.flat = Product.objects.create(
            slug="flat", name_ar="بلا نموذج", collection=collection, product_type=kind, is_active=True
        )

    def setUp(self):
        self.set.model_3d.save("set.glb", glb(), save=True)

    def post(self, **overrides):
        data = {"product": "filora-set", "finish": "walnut", "photo": jpeg(), "corners": CORNERS, "desk_width_cm": 160}
        data.update(overrides)
        return self.client.post("/api/try-on/", data)

    @override_settings(BLENDER_PATH="")
    def test_without_blender_the_request_is_marked_unavailable(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.post()
        self.assertEqual(response.status_code, 202)
        status = self.client.get(f"/api/try-on/{response.json()['id']}/").json()
        self.assertEqual(status["status"], "unavailable")
        self.assertIsNone(status["image"])
        self.assertFalse(self.client.get("/api/settings/").json()["site"]["features"]["try_on"])

    def test_validation(self):
        self.assertEqual(self.post(product="flat").status_code, 400)
        self.assertEqual(self.post(corners="[[0,0],[1,1]]").status_code, 400)
        self.assertEqual(self.post(corners="[[0.1,0.1],[0.11,0.1],[0.11,0.11],[0.1,0.11]]").status_code, 400)
        self.assertEqual(self.post(desk_width_cm=10).status_code, 400)
        bad = SimpleUploadedFile("desk.jpg", b"not an image", "image/jpeg")
        self.assertEqual(self.post(photo=bad).status_code, 400)

    def test_photo_is_reencoded_and_exif_focal_kept(self):
        exif = Image.Exif()
        exif.get_ifd(0x8769)[0xA405] = 26  # FocalLengthIn35mmFilm
        exif[0x8825] = {2: (30, 0, 0)}  # GPS block that must not survive
        with mock.patch("apps.tryon.views.async_task"):
            response = self.post(photo=jpeg(exif=exif.tobytes()))
        tryon = TryOn.objects.get(pk=response.json()["id"])
        self.assertEqual(tryon.focal_35mm, 26)
        with tryon.photo.open("rb") as fh:
            self.assertNotIn(0x8825, Image.open(fh).getexif())

    def test_full_job_with_a_stand_in_for_blender(self):
        """Everything except Blender itself: camera, job file, compositing, result, image URL."""
        with mock.patch("apps.tryon.views.async_task"):
            tryon_id = self.post().json()["id"]

        def fake_blender(cmd, **kwargs):
            job = json.loads(Path(cmd[-1]).read_text(encoding="utf-8"))
            self.assertEqual(job["finish"], {"material": "wood", "color": "#5A3A22"})
            self.assertGreater(job["camera"]["position"][2], 0)
            render = Image.new("RGBA", (job["width"], job["height"]), (0, 0, 0, 0))
            render.paste((90, 58, 34, 255), (100, 100, 200, 160))
            render.save(job["output"])
            return mock.Mock(returncode=0, stdout="", stderr="")

        with (
            mock.patch.object(tasks, "blender_path", return_value="blender"),
            mock.patch.object(tasks.subprocess, "run", side_effect=fake_blender),
        ):
            tasks.render_try_on(tryon_id)
        status = self.client.get(f"/api/try-on/{tryon_id}/").json()
        self.assertEqual(status["status"], "done", TryOn.objects.get(pk=tryon_id).error)
        image = self.client.get(status["image"])
        self.assertEqual(image["Content-Type"], "image/jpeg")
        self.assertIn("no-store", image["Cache-Control"])
        result = Image.open(io.BytesIO(b"".join(image.streaming_content))).convert("RGB")
        near = lambda a, b: all(abs(x - y) <= 3 for x, y in zip(a, b))  # noqa: E731 — JPEG rounding
        self.assertTrue(near(result.getpixel((150, 130)), (90, 58, 34)))  # the set
        self.assertTrue(near(result.getpixel((10, 10)), (200, 190, 180)))  # the photo elsewhere

    def test_failed_blender_run_is_reported(self):
        with mock.patch("apps.tryon.views.async_task"):
            tryon_id = self.post().json()["id"]
        with (
            mock.patch.object(tasks, "blender_path", return_value="blender"),
            mock.patch.object(tasks.subprocess, "run", return_value=mock.Mock(returncode=1, stdout="", stderr="boom")),
        ):
            tasks.render_try_on(tryon_id)
        tryon = TryOn.objects.get(pk=tryon_id)
        self.assertEqual(tryon.status, "failed")
        self.assertIn("boom", tryon.error)
        self.assertEqual(self.client.get(f"/api/try-on/{tryon_id}/image/").status_code, 404)
