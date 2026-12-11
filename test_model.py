"""Exercise the provider adapter without spending API credits."""

import json
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from main import app


class ModelAdapterTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.headers = {"X-Internal-Key": "test-key"}
        self.payload = {
            "assetId": "moon",
            "imageUrl": "http://127.0.0.1:8080/assets/demo-moon-traveler.png",
        }
        env = patch.dict(
            "os.environ", {"OPENAI_API_KEY": "fake", "AI_INTERNAL_KEY": "test-key"}
        )
        env.start()
        self.addCleanup(env.stop)

    def send(self):
        response = self.client.post(
            "/internal/v1/outfit-tags", json=self.payload, headers=self.headers
        )
        self.assertEqual(response.status_code, 200)
        return response.json()

    @staticmethod
    def reply(status="completed", tags=None):
        body = {"tags": tags if tags is not None else ["보라색", "별 장식"]}
        return httpx.Response(
            200,
            request=httpx.Request("POST", "https://api.openai.com/v1/responses"),
            json={
                "status": status,
                "output": [
                    {"content": [{"type": "output_text", "text": json.dumps(body)}]}
                ],
            },
        )

    @patch("model_client.httpx.post")
    def test_image_request_and_model_tags(self, post):
        post.return_value = self.reply()
        data = self.send()
        self.assertEqual(data["generationMode"], "MODEL")
        self.assertEqual(data["tags"], ["보라색", "별 장식"])
        request = post.call_args.kwargs["json"]
        self.assertFalse(request["store"])
        self.assertTrue(request["text"]["format"]["strict"])
        self.assertTrue(
            request["input"][0]["content"][1]["image_url"].startswith(
                "data:image/png;base64,"
            )
        )

    @patch("model_client.httpx.post")
    def test_incomplete_blank_and_timeout_use_template(self, post):
        for reply in (
            self.reply("incomplete"),
            self.reply(tags=[" "]),
            httpx.ReadTimeout("timeout"),
        ):
            if isinstance(reply, Exception):
                post.side_effect = reply
            else:
                post.return_value = reply
            data = self.send()
            self.assertEqual(data["generationMode"], "TEMPLATE")
            self.assertIn("MODEL_UNAVAILABLE", data["warnings"])

    @patch("model_client.httpx.post")
    def test_malformed_json_objects_use_template(self, post):
        replies = [
            [],
            {"status": "completed", "output": [None]},
            {"status": "completed", "output": [{"content": {}}]},
            {"status": "completed", "output": [{"content": [None]}]},
        ]
        for payload in replies:
            with self.subTest(payload=payload):
                post.return_value = httpx.Response(
                    200,
                    request=httpx.Request("POST", "https://api.openai.com"),
                    json=payload,
                )
                data = self.send()
                self.assertEqual(data["generationMode"], "TEMPLATE")
                self.assertIn("MODEL_UNAVAILABLE", data["warnings"])
                self.assertIn("별 장식", data["tags"])

    @patch("model_client.httpx.post")
    def test_ollama_uses_image_and_schema_without_openai_key(self, post):
        post.return_value = httpx.Response(
            200,
            request=httpx.Request("POST", "http://127.0.0.1:11434/api/chat"),
            json={"done": True, "message": {"content": '{"tags":["보라색"]}'}},
        )
        with patch.dict("os.environ", {"AI_PROVIDER": "ollama", "OPENAI_API_KEY": ""}):
            self.assertEqual(self.client.get("/health").json()["mode"], "live")
            data = self.send()
        self.assertEqual(data["generationMode"], "MODEL")
        self.assertEqual(data["tags"], ["보라색"])
        self.assertEqual(post.call_args.args[0], "http://127.0.0.1:11434/api/chat")
        self.assertNotIn("headers", post.call_args.kwargs)
        body = post.call_args.kwargs["json"]
        self.assertEqual(body["format"]["required"], ["tags"])
        self.assertTrue(body["messages"][1]["images"][0])

    @patch.dict("os.environ", {"AI_PROVIDER": "gemini", "GEMINI_API_KEY": ""})
    @patch("model_client.httpx.post")
    def test_missing_gemini_key_does_not_call_any_provider(self, post):
        self.assertEqual(self.client.get("/health").json()["mode"], "template")
        self.assertEqual(self.send()["warnings"], ["MOCK_RESPONSE"])
        post.assert_not_called()

    @patch.dict("os.environ", {"AI_PROVIDER": "gemini", "GEMINI_API_KEY": "mock-key"})
    @patch("model_client.httpx.post")
    def test_gemini_analyzes_images_and_generates_text(self, post):
        from pathlib import Path

        item = json.loads((Path(__file__).parent / "shared/fixtures.json").read_text())[
            "items"
        ][0]
        cases = [
            ("outfit-tags", self.payload, "tags", ["보라색"]),
            (
                "story",
                {"item": item, "sellerTags": ["보라색"], "sellerStory": None},
                "intro",
                "보랏빛 모자야.",
            ),
            (
                "connection",
                {
                    "item": item,
                    "approvedIntro": "보랏빛 모자야.",
                    "sellerTags": ["보라색"],
                    "buyerTags": ["보라색"],
                    "request": "내게 어울릴까?",
                },
                "connection",
                "보랏빛을 이어볼까?",
            ),
        ]
        self.assertEqual(self.client.get("/health").json()["mode"], "live")
        for path, payload, field, expected in cases:
            with self.subTest(path=path):
                post.return_value = httpx.Response(
                    200,
                    request=httpx.Request(
                        "POST", "https://generativelanguage.googleapis.com"
                    ),
                    json={
                        "candidates": [
                            {
                                "finishReason": "STOP",
                                "content": {
                                    "parts": [
                                        {"thought": True, "text": "internal"},
                                        {"text": json.dumps({field: expected})},
                                    ]
                                },
                            }
                        ],
                    },
                )
                response = self.client.post(
                    f"/internal/v1/{path}", json=payload, headers=self.headers
                )
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["generationMode"], "MODEL")
                self.assertEqual(response.json()[field], expected)
                self.assertTrue(post.call_args.args[0].endswith(":generateContent"))
                self.assertEqual(
                    post.call_args.kwargs["headers"], {"x-goog-api-key": "mock-key"}
                )
                body = post.call_args.kwargs["json"]
                self.assertEqual(
                    body["generationConfig"]["responseJsonSchema"]["required"], [field]
                )
                parts = body["contents"][0]["parts"]
                self.assertEqual(len(parts), 2 if path == "outfit-tags" else 1)
                if path == "outfit-tags":
                    self.assertEqual(parts[1]["inlineData"]["mimeType"], "image/png")
                    self.assertTrue(parts[1]["inlineData"]["data"])

    @patch.dict("os.environ", {"AI_PROVIDER": "gemini", "GEMINI_API_KEY": "mock-key"})
    @patch("model_client.httpx.post")
    def test_gemini_quota_and_blocked_output_use_template(self, post):
        for status, payload in [
            (429, {}),
            (200, {"candidates": [{"finishReason": "SAFETY"}]}),
        ]:
            with self.subTest(status=status):
                post.return_value = httpx.Response(
                    status,
                    request=httpx.Request(
                        "POST", "https://generativelanguage.googleapis.com"
                    ),
                    json=payload,
                )
                self.assertEqual(self.send()["warnings"], ["MODEL_UNAVAILABLE"])

    @patch.dict("os.environ", {"AI_PROVIDER": "gemini", "GEMINI_API_KEY": "mock-key"})
    @patch("model_client.sleep")
    @patch("model_client.httpx.post")
    def test_gemini_retries_service_unavailability_once(self, post, delay):
        request = httpx.Request("POST", "https://generativelanguage.googleapis.com")
        unavailable = httpx.Response(503, request=request)
        success = httpx.Response(
            200,
            request=request,
            json={
                "candidates": [
                    {
                        "finishReason": "STOP",
                        "content": {"parts": [{"text": '{"tags":["별 장식"]}'}]},
                    }
                ]
            },
        )
        for reply, mode in [(success, "MODEL"), (unavailable, "TEMPLATE")]:
            with self.subTest(mode=mode):
                post.reset_mock()
                delay.reset_mock()
                post.side_effect = [unavailable, reply]
                self.assertEqual(self.send()["generationMode"], mode)
                self.assertEqual(post.call_count, 2)
                delay.assert_called_once()
