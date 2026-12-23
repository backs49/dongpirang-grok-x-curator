from datetime import datetime
from unittest.mock import Mock

import pytest

from content_queue import load_queue, queue_transaction, upsert_workspace_draft
from scripts import publish_worker


@pytest.mark.parametrize("live", [True, False])
def test_media_is_never_claimed_but_plain_text_follows_existing_path(tmp_path, monkeypatch, live):
    path = tmp_path / "queue.json"
    now = datetime(2026, 11, 28, 10)
    with queue_transaction(path) as data:
        photo = upsert_workspace_draft(data, None, "사진 글", "retrospective")
        photo["media_paths"] = ["content_queue/media/scene-test.png"]
        plain = upsert_workspace_draft(data, None, "텍스트 글", "retrospective")
        for row in (photo, plain):
            row.update(status="approved", slot=now.isoformat())

    publisher = Mock()
    publisher.post_text.return_value = {"id": "123"}
    logs = []
    monkeypatch.setattr(publish_worker, "log_event", logs.append)
    summary = publish_worker.run(now=now, live=live, queue_path=path, publisher=publisher)

    photo, plain = load_queue(path)["drafts"]
    assert photo["status"] == ("error" if live else "approved")
    assert photo.get("error_reason") == ("media_manual" if live else None)
    assert plain["status"] == ("published" if live else "approved")
    assert summary["posted"] == 1
    assert any(log["event"] == "media_manual_required" and log["draft_id"] == photo["id"]
               for log in logs)
    if live:
        publisher.post_text.assert_called_once_with("텍스트 글")
    else:
        publisher.post_text.assert_not_called()
