"""Merchant copy and outfit analysis for approved demo assets."""

from pathlib import Path

from model_client import generate


class UnknownOutfit(ValueError):
    """The selection has no local demo image."""


ASSETS = Path(__file__).parent / "assets"
OUTFITS = {
    "moon": ["보라색", "파스텔", "별 장식"],
    "forest": ["초록색", "여행복", "별 장식"],
}


def outfit(data: dict):
    asset = data.get("assetId")
    if asset not in OUTFITS:
        raise UnknownOutfit(asset)
    tags, mode, warnings = generate(
        {},
        "tags",
        "아바타 외형에서 관찰되는 색과 옷과 소품을 한국어 짧은 태그로 최대 8개 반환. 성격·감정은 추정하지 않는다.",
        OUTFITS[asset],
        ASSETS / f"demo-{asset}-traveler.png",
    )
    tags = [
        tag.strip()[:20] for tag in tags[:8] if isinstance(tag, str) and tag.strip()
    ]
    return dict(
        tags=tags,
        summary=", ".join(tags),
        requiresReview=True,
        generationMode=mode,
        warnings=warnings,
    )


def story(data: dict):
    tags = data.get("sellerTags", [])[:8]
    fallback = (
        f"{', '.join(tags)} 분위기의 코디를 즐기던 여행자가 맡긴 물건이야."
        if tags
        else "다음 여행자에게 건네려고 맡긴 물건이야."
    )
    intro, mode, warnings = generate(
        {"item": data["item"]["name"], "tags": tags, "story": data.get("sellerStory")},
        "intro",
        "친근한 떠돌이 상인 반말로 한국어 두 문장. 첫 문장에 물건 이름과 제공된 코디 태그를 한 가지 이상 자연스럽게 연결한다. 태그가 없으면 물건 이름만 활용한다. 아이템의 기원이나 여행 경험은 지어내지 않는다. 사연이 있으면 제공된 사실만 포함한다. 성격·감정·가격·효과는 추측하지 않는다.",
        fallback,
    )
    return dict(
        intro=intro[:400], usedTags=tags, generationMode=mode, warnings=warnings
    )


def connection_template(buyer_tags: list[str], seller_tags: list[str]) -> str:
    buyer_tags = [tag.strip() for tag in buyer_tags if tag.strip()]
    seller_tags = {tag.strip() for tag in seller_tags}
    shared_tag = next((tag for tag in buyer_tags if tag in seller_tags), None)

    if shared_tag:
        return f"이 물건을 맡긴 여행자의 코디에도 ‘{shared_tag}’ 포인트가 있었어. 네 코디에서도 그 느낌을 이어갈 수 있겠어."
    if buyer_tags:
        return f"네 코디의 ‘{buyer_tags[0]}’ 포인트 곁에 이 물건을 더해보면 어떨까?"
    return "네 코디에 작은 색의 포인트로 더해봐도 좋겠어."


def connection(data: dict):
    result, mode, warnings = generate(
        data,
        "connection",
        "승인된 사연은 변경하지 말고 구매자 코디와 어울리는 지점을 한국어 한 문장으로 설명한다. 가격 언급과 구매 압박 금지.",
        connection_template(data["buyerTags"], data["sellerTags"]),
    )
    return dict(connection=result[:300], generationMode=mode, warnings=warnings)
