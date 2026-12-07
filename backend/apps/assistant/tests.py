import base64
import io
import json
from types import SimpleNamespace
from unittest import mock

import anthropic
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

URL = "/api/assistant/"


def _reply(text="أهلاً بكم", stop_reason="end_turn"):
    return SimpleNamespace(
        stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=text)]
    )


def _png(size=(40, 30), mode="RGBA"):
    buf = io.BytesIO()
    Image.new(mode, size, (120, 80, 40, 128) if mode == "RGBA" else (120, 80, 40)).save(
        buf, format="PNG"
    )
    return SimpleUploadedFile("desk.png", buf.getvalue(), content_type="image/png")


@override_settings(
    ASSISTANT_ENABLED=True,
    ANTHROPIC_API_KEY="test-key",
    ASSISTANT_RATE_LIMIT="1000/m",
    ASSISTANT_DAILY_LIMIT="1000/d",
)
class AssistantViewTests(TestCase):
    def setUp(self):
        cache.clear()
        patcher = mock.patch("apps.assistant.views._client")
        self.client_factory = patcher.start()
        self.addCleanup(patcher.stop)
        self.create = self.client_factory.return_value.beta.messages.create
        self.create.return_value = _reply()

    def post(self, messages, **extra):
        return self.client.post(
            f"{URL}?lang=ar", {"messages": json.dumps(messages), **extra}, format="multipart"
        )

    def test_text_question_returns_reply_and_grounds_on_store(self):
        res = self.post(
            [
                {"role": "assistant", "text": "أهلاً بك في كنت"},
                {"role": "user", "text": "ما الأطقم المتاحة؟"},
            ],
            page="/ar/sets",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"reply": "أهلاً بكم"})
        kwargs = self.create.call_args.kwargs
        # The page greeting is dropped: the API conversation starts with the customer.
        self.assertEqual(len(kwargs["messages"]), 1)
        self.assertEqual(kwargs["messages"][0]["role"], "user")
        self.assertEqual(kwargs["messages"][0]["content"][-1]["text"], "ما الأطقم المتاحة؟")
        system = kwargs["system"]
        self.assertIn("# Products", system[0]["text"])
        self.assertEqual(system[0]["cache_control"], {"type": "ephemeral"})
        self.assertIn("/ar/sets", system[1]["text"])
        self.assertEqual(kwargs["fallbacks"], "default")

    def test_image_is_reencoded_as_jpeg(self):
        res = self.post([{"role": "user", "text": ""}], image=_png((3000, 1500)))
        self.assertEqual(res.status_code, 200)
        content = self.create.call_args.kwargs["messages"][-1]["content"]
        self.assertEqual(content[0]["type"], "image")
        self.assertEqual(content[0]["source"]["media_type"], "image/jpeg")
        data = base64.b64decode(content[0]["source"]["data"])
        with Image.open(io.BytesIO(data)) as img:
            self.assertEqual(img.format, "JPEG")
            self.assertLessEqual(max(img.size), 1568)
        # An image without text still sends a text block.
        self.assertTrue(content[1]["text"])

    def test_non_image_upload_is_rejected(self):
        bad = SimpleUploadedFile("x.png", b"not an image", content_type="image/png")
        res = self.post([{"role": "user", "text": "hi"}], image=bad)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["code"], "bad_image")
        self.create.assert_not_called()

    def test_empty_or_malformed_messages_are_rejected(self):
        self.assertEqual(self.post([{"role": "user", "text": "  "}]).json()["code"], "empty")
        res = self.client.post(URL, {"messages": "not json"}, format="multipart")
        self.assertEqual(res.status_code, 400)
        res = self.post([{"role": "user", "text": "hi"}, {"role": "assistant", "text": "x"}])
        self.assertEqual(res.status_code, 400)
        res = self.post([{"role": "user", "text": "x" * 2001}])
        self.assertEqual(res.json()["code"], "too_long")
        self.create.assert_not_called()

    def test_refusal_gets_a_polite_reply(self):
        self.create.return_value = _reply("", stop_reason="refusal")
        res = self.post([{"role": "user", "text": "hi"}])
        self.assertEqual(res.status_code, 200)
        self.assertIn("فريق كنت", res.json()["reply"])

    def test_api_failure_returns_503(self):
        self.create.side_effect = anthropic.APIConnectionError(request=mock.Mock())
        res = self.post([{"role": "user", "text": "hi"}])
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["code"], "unavailable")

    @override_settings(ASSISTANT_ENABLED=False)
    def test_disabled_without_key(self):
        res = self.post([{"role": "user", "text": "hi"}])
        self.assertEqual(res.status_code, 503)
        self.create.assert_not_called()

    def test_foreign_origin_is_refused(self):
        res = self.client.post(
            URL,
            {"messages": json.dumps([{"role": "user", "text": "hi"}])},
            HTTP_ORIGIN="https://evil.example",
        )
        self.assertEqual(res.status_code, 403)

    @override_settings(ASSISTANT_RATE_LIMIT="2/m")
    def test_rate_limited(self):
        for _ in range(2):
            self.assertEqual(self.post([{"role": "user", "text": "hi"}]).status_code, 200)
        self.assertEqual(self.post([{"role": "user", "text": "hi"}]).status_code, 429)
