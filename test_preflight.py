"""Check the recording preflight using real HTTP routes and a stub provider."""

import json
import os
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from main import app
from preflight import run


class PreflightTest(unittest.TestCase):
    def test_all_five_calls_use_model_responses(self):
        replies = [
            {"tags": ["별 장식"]},
            {"intro": "별빛처럼 반짝이는 코디에서 온 모자야."},
            {"tags": ["초록색"]},
            {"intro": "초록 숲을 닮은 코디에서 온 모자야."},
            {"connection": "초록색 여행복에 별빛을 더해봐."},
        ]

        def model_reply(*args, **kwargs):
            body = replies.pop(0)
            return httpx.Response(
                200,
                request=httpx.Request("POST", args[0]),
                json={
                    "status": "completed",
                    "output": [
                        {"content": [{"type": "output_text", "text": json.dumps(body)}]}
                    ],
                },
            )

        with (
            patch.dict(
                os.environ, {"OPENAI_API_KEY": "fake", "AI_INTERNAL_KEY": "test"}
            ),
            patch("model_client.httpx.post", side_effect=model_reply) as post,
            TestClient(app, headers={"X-Internal-Key": "test"}) as client,
        ):
            run(client)
        self.assertEqual(post.call_count, 5)
        connection_input = post.call_args.kwargs["json"]["input"][0]["content"][0]
        self.assertEqual(json.loads(connection_input["text"])["buyerTags"], ["초록색"])

    def test_provider_fallback_fails_preflight(self):
        with (
            patch.dict(
                os.environ, {"OPENAI_API_KEY": "fake", "AI_INTERNAL_KEY": "test"}
            ),
            patch("model_client.httpx.post", side_effect=httpx.ReadTimeout("timeout")),
            TestClient(app, headers={"X-Internal-Key": "test"}) as client,
        ):
            with self.assertRaisesRegex(ValueError, "MODEL_UNAVAILABLE"):
                run(client)
