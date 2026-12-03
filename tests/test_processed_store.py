"""File dedupe store: reloadable, swappable, no message bodies."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.intake import ProcessedStore, default_store_path


class _MemoryBackend:
    def __init__(self):
        self.ids: set[str] = set()
        self.attempt_counts: dict[str, int] = {}

    def seen(self, key: str) -> bool:
        return key in self.ids

    def remember(self, key: str) -> None:
        self.ids.add(key)

    def forget(self, key: str) -> None:
        self.ids.discard(key)

    def attempts(self, key: str) -> int:
        return self.attempt_counts.get(key, 0)

    def record_attempt(self, key: str) -> int:
        self.attempt_counts[key] = self.attempts(key) + 1
        return self.attempt_counts[key]


def test_file_store_reloads_sent_ids(tmp_path):
    path = tmp_path / "ids.json"
    ProcessedStore(path=path).remember("iid:<one@test>")
    assert ProcessedStore(path=path).seen("iid:<one@test>") is True


def test_attempts_survive_forget_and_reload(tmp_path):
    path = tmp_path / "ids.json"
    store = ProcessedStore(path=path)
    assert store.record_attempt("iid:<two@test>") == 1
    store.remember("iid:<two@test>")
    store.forget("iid:<two@test>")
    assert store.seen("iid:<two@test>") is False
    reloaded = ProcessedStore(path=path)
    assert reloaded.seen("iid:<two@test>") is False
    assert reloaded.attempts("iid:<two@test>") == 1


def test_store_file_has_no_message_body(tmp_path):
    path = tmp_path / "ids.json"
    store = ProcessedStore(path=path)
    store.remember("iid:<three@test>")
    store.record_attempt("iid:<three@test>")
    text = path.read_text(encoding="utf-8")
    assert "Thanks for lunch" not in text
    payload = json.loads(text)
    assert payload["ids"] == ["iid:<three@test>"]
    assert payload["attempts"]["iid:<three@test>"] == 1


def test_corrupt_store_file_starts_empty(tmp_path):
    path = tmp_path / "ids.json"
    path.write_text("{not json", encoding="utf-8")
    store = ProcessedStore(path=path)
    assert store.seen("iid:<x@test>") is False
    store.remember("iid:<x@test>")
    assert ProcessedStore(path=path).seen("iid:<x@test>") is True


def test_default_store_path_follows_env(monkeypatch, tmp_path):
    target = tmp_path / "dedupe.json"
    monkeypatch.setenv("QUOTEGROUND_PROCESSED_STORE", str(target))
    assert default_store_path() == target


def test_relative_store_path_stays_inside_repo(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_PROCESSED_STORE", "data/custom-ids.json")
    assert default_store_path() == ROOT / "data" / "custom-ids.json"


def test_custom_backend_can_replace_the_json_file():
    backend = _MemoryBackend()
    store = ProcessedStore(backend=backend)
    store.mark_sent("iid:<swap@test>")
    assert store.seen("iid:<swap@test>") is True
    assert backend.ids == {"iid:<swap@test>"}
    store.forget("iid:<swap@test>")
    assert store.record_attempt("iid:<swap@test>") == 1
    assert store.seen("iid:<swap@test>") is False


def test_env_example_documents_store_and_retry_limit():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "QUOTEGROUND_PROCESSED_STORE" in text
    assert "QUOTEGROUND_SEND_RETRY_LIMIT" in text
