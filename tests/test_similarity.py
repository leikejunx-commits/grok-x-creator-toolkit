from toolkit.similarity import normalize, similarity


def test_identical_texts_score_one():
    text = "今天去超市买米，收银员问我办不办会员。"
    assert similarity(text, text) == 1.0


def test_identical_after_punctuation_and_case():
    assert similarity("Hello, 世界！", "hello 世界") == 1.0


def test_unrelated_texts_score_low():
    a = "今天去超市买米"
    b = "火箭发射成功了"
    assert similarity(a, b) < 0.3


def test_near_duplicate_scores_high():
    a = "今天超市买了一袋米，收银员问我办不办会员。"
    b = "今天超市买了一袋米，收银员问我要不要办会员。"
    assert similarity(a, b) > 0.7


def test_empty_pairs():
    assert similarity("", "") == 1.0
    assert similarity("你好", "") == 0.0
    assert normalize("  ") == ""
