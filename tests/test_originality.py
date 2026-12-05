from toolkit.originality.check import check_originality
from toolkit.originality.signals import collect_flags


ARCHIVE = [
    {"id": "p1", "text": "今天超市买了一袋米，结账时收银员问「您办会员吗」。我想了三秒，说「我来买米的」。"},
    {"id": "p2", "text": "打印机卡纸了，同事都说是纸的问题。"},
]


def test_near_duplicate_is_at_least_medium():
    draft = "今天超市买了一袋米，结账时收银员问我办不办会员。我想了三秒，说我来买米的。"
    result = check_originality(draft, ARCHIVE, canned_judgment={
        "risk": "low",
        "summary": "Should be raised by the local baseline.",
        "reasons": ["test"],
        "tips": ["test"],
    })
    assert result["risk"] in {"medium", "high"}
    assert result["comparisons"][0]["id"] == "p1"
    assert result["comparisons"][0]["similarity"] > 0.7


def test_fresh_draft_can_be_low():
    draft = "电梯到了，里面的人很郑重地点头，然后走错层了。"
    result = check_originality(draft, ARCHIVE, canned_judgment={
        "risk": "low",
        "summary": "A new scene.",
        "reasons": ["different situation"],
        "tips": ["keep the nod"],
    })
    assert result["risk"] == "low"
    assert result["comparisons"][0]["similarity"] < 0.45


def test_unattributed_media_is_flagged():
    flags = collect_flags("今天看到一个很好笑的画面。", "网上找的，来源不明")
    assert flags
