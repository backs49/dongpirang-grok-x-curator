import fabrication_guard as fg

ORIGINAL = "오늘 배포하다가 커서가 꺼졌다 그냥 웃음만 나옴"

def test_new_digit_is_rejected_and_falls_back_to_original():
    out = "오늘 새벽 3시에 배포하다가 커서가 꺼졌다. 그냥 웃음만 나온다."
    text, r = fg.guard_or_fallback(out, ORIGINAL)
    assert not r.ok and r.new_numbers == ("3",)
    assert text == ORIGINAL

def test_digit_present_in_original_is_allowed():
    assert fg.check_fabrication("3번째 배포에서 터졌다.", "3번째 배포에서 터졌다").ok

def test_comma_and_fullwidth_digits_are_normalized():
    assert fg.check_fabrication("1000명", "1,000명").ok
    assert fg.check_fabrication("３번", "3번").ok

def test_korean_counted_number_is_rejected():
    r = fg.check_fabrication("배포를 세 번 하다가 커서가 꺼졌다", "배포하다가 커서가 꺼졌다")
    assert not r.ok and "세번" in r.new_numbers

def test_korean_number_spacing_variants_match():
    assert fg.check_fabrication("세 번 고쳤다", "세번 고쳤다").ok

def test_scene_word_is_not_a_number():
    assert fg.extract_numbers("하루 한 장면") == {"하루"}
    assert fg.extract_numbers("이번 주에") == set()

def test_new_latin_name_is_rejected():
    r = fg.check_fabrication("Notion에 적어 둔 메모가 사라졌다", "적어 둔 메모가 사라졌다")
    assert not r.ok and r.new_names == ("Notion",)

def test_latin_name_matches_case_and_punctuation_insensitively():
    assert fg.check_fabrication("Next.js 빌드가 느리다", "nextjs 빌드가 느리다").ok

def test_new_katakana_name_is_rejected():
    assert not fg.check_fabrication("スタバで書いた", "で書いた").ok

def test_josa_change_is_not_a_new_word():
    assert fg.new_hangul_words("커서를 껐다", ["커서 껐다"]) == []

def test_new_hangul_words_within_budget_pass_and_over_budget_fail():
    original = "비 온다"
    assert fg.check_fabrication("비 온다 우산", original).ok                       # 1개 ≤ 3
    assert not fg.check_fabrication("비 온다 우산 장화 버스 창문", original).ok   # 4개 > 3

def test_too_long_output_is_rejected():
    r = fg.check_fabrication(ORIGINAL + " " + "가" * 40, ORIGINAL, max_new_words=99)
    assert r.too_long and not r.ok

def test_empty_output_falls_back():
    text, r = fg.guard_or_fallback("   ", ORIGINAL)
    assert r.empty and text == ORIGINAL

def test_numbers_from_context_only_when_allowed():
    kw = dict(context=["월 20달러 요금제 얘기"], profile="reply_promote")
    assert not fg.check_fabrication("20달러면 비싸다", "비싸다", **kw).ok
    assert fg.check_fabrication("20달러면 비싸다", "비싸다", numbers_from_context=True, **kw).ok

def test_names_from_context_are_allowed():
    assert fg.check_fabrication("Claude 한도 얘기 보고 든 생각. 비싸다",
                                "비싸다", context=["Claude 한도가 줄었다"],
                                profile="reply_promote").ok

def test_returned_text_is_not_nfkc_normalized():
    text, r = fg.guard_or_fallback("그냥 웃음만…", "그냥 웃음만…")
    assert r.ok and text == "그냥 웃음만…"

def test_unknown_profile_raises():
    import pytest
    with pytest.raises(ValueError):
        fg.check_fabrication("a", "a", profile="nope")

def test_as_dict_shape():
    d = fg.check_fabrication("같다", "같다").as_dict()
    assert set(d) == {"version", "ok", "new_numbers", "new_names", "new_words", "too_long", "empty"}
