"""Check merchant copy in the keyless demo mode."""

import os
import unittest
from unittest.mock import patch

from merchant import connection


class ConnectionTemplateTest(unittest.TestCase):
    def test_outfit_context_in_keyless_response(self):
        cases = [
            (["초록색", "별 장식"], ["보라색", " 별 장식 "], "별 장식"),
            (["초록색"], ["보라색"], "초록색"),
            ([" "], ["보라색"], "작은 색의 포인트"),
        ]
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            for buyer_tags, seller_tags, expected in cases:
                with self.subTest(buyer_tags=buyer_tags, seller_tags=seller_tags):
                    result = connection(
                        {
                            "buyerTags": buyer_tags,
                            "sellerTags": seller_tags,
                            "approvedIntro": "승인된 소개",
                            "request": "내 코디와 어울릴까?",
                        }
                    )
                    self.assertEqual(result["generationMode"], "TEMPLATE")
                    self.assertIn(expected, result["connection"])
                    self.assertNotIn("보라색", result["connection"])
