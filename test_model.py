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
            "imageUrl": "http://127.0.0.1:8080/assets/moon.jpg",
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
                "data:image/jpeg;base64,"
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
