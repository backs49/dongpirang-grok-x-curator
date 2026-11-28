import pytest

from grok_client import GrokClient


class FakeProvider:
    reasoning_effort = "medium"

    def __init__(self, result):
        self.result = result
        self.calls = []

    def generate_json(self, system, user):
        self.calls.append((system, user, self.reasoning_effort))
        return self.result


@pytest.mark.parametrize("added", ["새벽 2시,", "Cursor", "カタカナ", "친구를 만나 커피를 마시고 산책했다."])
def test_fabricated_details_fall_back(added):
    original = "퇴근길에 노을을 봤다."
    provider = FakeProvider({"text": f"{added} {original}"})
    result = GrokClient(provider=provider).polish_owner_text(original)
    assert result["fallback"] is True
    assert result["polished"] == original
    assert result["changed"] is False


@pytest.mark.parametrize("edited, changed", [("준비가 됐다.", True), ("준비가 됬다.", False)])
def test_polish_uses_low_effort_without_voice_examples(monkeypatch, edited, changed):
    import voice_card

    monkeypatch.setattr(voice_card, "build_voice_block", lambda *args, **kwargs: "VOICE_SENTINEL")
    provider = FakeProvider({"text": edited})
    result = GrokClient(provider=provider).polish_owner_text("준비가 됬다.")
    assert result["polished"] == edited
    assert result["changed"] is changed
    assert result["fallback"] is False
    [(system, user, effort)] = provider.calls
    assert "VOICE_SENTINEL" not in system
    assert user.endswith("준비가 됬다.")
    assert effort == "low"
    assert provider.reasoning_effort == "medium"


def test_polish_error_contract():
    error = {"error": "offline"}
    provider = FakeProvider(error)
    grok = GrokClient(provider=provider)
    assert grok.polish_owner_text(" ") == {"error": "text_required"}
    assert provider.calls == []
    assert grok.polish_owner_text("초안") is error
    provider.result = ["invalid"]
    assert set(grok.polish_owner_text("초안")) == {"error"}
