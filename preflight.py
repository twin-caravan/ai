"""Exercise all live model paths before recording a demo."""

import json
import os
from pathlib import Path
from time import monotonic

import httpx


def run(client):
    health = client.get("/health")
    health.raise_for_status()
    settings = health.json()
    if settings["mode"] != "live":
        raise ValueError("AI 서버에 모델 공급자를 설정해야 합니다.")
    print("모델", settings["model"], flush=True)

    def call(path, payload):
        started = monotonic()
        response = client.post("/internal/v1/" + path, json=payload)
        response.raise_for_status()
        output = response.json()
        if output["generationMode"] != "MODEL":
            raise ValueError(f"{path} 모델 응답 실패: {output.get('warnings', [])}")
        print(f"{path} {monotonic() - started:.2f}초", flush=True)
        return output

    fixture = Path(__file__).parent / "shared" / "fixtures.json"
    item = json.loads(fixture.read_text())["items"][0]
    results = []
    for asset in ("moon", "forest"):
        outfit = call(
            "outfit-tags",
            {
                "assetId": asset,
                "imageUrl": f"http://127.0.0.1:8080/assets/demo-{asset}-traveler.png",
            },
        )
        story = call(
            "story", {"item": item, "sellerTags": outfit["tags"], "sellerStory": None}
        )
        results.append((outfit["tags"], story["intro"]))
        print(asset, ", ".join(outfit["tags"]), story["intro"], sep="\n", flush=True)
    if set(results[0][0]) == set(results[1][0]) or results[0][1] == results[1][1]:
        raise ValueError(
            "두 코디의 분석 또는 소개가 같아 영상 촬영 전에 출력 확인이 필요합니다."
        )

    connection = call(
        "connection",
        {
            "item": item,
            "approvedIntro": results[0][1],
            "sellerTags": results[0][0],
            "buyerTags": results[1][0],
            "request": "이 물건을 내 코디에 어떻게 더하면 좋을까?",
        },
    )
    if not connection["connection"].strip():
        raise ValueError("구매자 연결 멘트가 비어 있습니다.")
    print(connection["connection"], flush=True)


if __name__ == "__main__":
    try:
        with httpx.Client(
            base_url=os.getenv("AI_BASE_URL", "http://127.0.0.1:8001"),
            headers={"X-Internal-Key": os.getenv("AI_INTERNAL_KEY", "local-demo")},
            timeout=100 if os.getenv("AI_PROVIDER") == "ollama" else 20,
        ) as client:
            run(client)
    except (httpx.HTTPError, KeyError, ValueError) as error:
        raise SystemExit(f"점검 실패: {error}") from None
