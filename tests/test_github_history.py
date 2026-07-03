import base64
import io

import pandas as pd
import pytest

import github_history as gh


class FakeResponse:
    def __init__(self, status_code, json_data=None, text=""):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text

    def json(self):
        return self._json_data


def _excel_bytes(df: pd.DataFrame) -> bytes:
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False)
    return buffer.getvalue()


def test_fetch_history_parses_existing_file(monkeypatch):
    df = pd.DataFrame({"numero": [1, 2], "link": ["a", "b"], "fecha_generacion": ["t1", "t2"]})
    content_b64 = base64.b64encode(_excel_bytes(df)).decode("ascii")

    def fake_get(url, headers, params, timeout):
        return FakeResponse(200, json_data={"content": content_b64, "sha": "abc123"})

    monkeypatch.setattr(gh.requests, "get", fake_get)

    result_df, sha = gh.fetch_history("owner/repo", "data", "links_qr_fabe.xlsx", "token")

    assert list(result_df["numero"]) == [1, 2]
    assert sha == "abc123"


def test_fetch_history_returns_empty_when_missing(monkeypatch):
    def fake_get(url, headers, params, timeout):
        return FakeResponse(404)

    monkeypatch.setattr(gh.requests, "get", fake_get)

    result_df, sha = gh.fetch_history("owner/repo", "data", "links_qr_fabe.xlsx", "token")

    assert list(result_df.columns) == ["numero", "link", "fecha_generacion"]
    assert result_df.empty
    assert sha is None


def test_fetch_history_raises_on_unexpected_error(monkeypatch):
    def fake_get(url, headers, params, timeout):
        return FakeResponse(500, text="boom")

    monkeypatch.setattr(gh.requests, "get", fake_get)

    with pytest.raises(gh.GithubHistoryError):
        gh.fetch_history("owner/repo", "data", "links_qr_fabe.xlsx", "token")


def test_push_history_sends_sha_when_present(monkeypatch):
    captured = {}

    def fake_put(url, headers, json, timeout):
        captured["json"] = json
        return FakeResponse(200, json_data={"content": {"sha": "new-sha"}})

    monkeypatch.setattr(gh.requests, "put", fake_put)

    df = pd.DataFrame({"numero": [1], "link": ["a"], "fecha_generacion": ["t1"]})
    new_sha = gh.push_history(
        df, "existing-sha", "owner/repo", "data", "links_qr_fabe.xlsx", "token", "update"
    )

    assert captured["json"]["sha"] == "existing-sha"
    assert captured["json"]["branch"] == "data"
    assert new_sha == "new-sha"


def test_push_history_omits_sha_when_creating_new_file(monkeypatch):
    captured = {}

    def fake_put(url, headers, json, timeout):
        captured["json"] = json
        return FakeResponse(201, json_data={"content": {"sha": "first-sha"}})

    monkeypatch.setattr(gh.requests, "put", fake_put)

    df = pd.DataFrame({"numero": [1], "link": ["a"], "fecha_generacion": ["t1"]})
    new_sha = gh.push_history(
        df, None, "owner/repo", "data", "links_qr_fabe.xlsx", "token", "create"
    )

    assert "sha" not in captured["json"]
    assert new_sha == "first-sha"


def test_push_history_retries_once_on_conflict(monkeypatch):
    calls = {"put": 0, "get": 0}

    def fake_put(url, headers, json, timeout):
        calls["put"] += 1
        if calls["put"] == 1:
            return FakeResponse(409, text="conflict")
        return FakeResponse(200, json_data={"content": {"sha": "final-sha"}})

    def fake_get(url, headers, params, timeout):
        calls["get"] += 1
        empty_df = pd.DataFrame(columns=["numero", "link", "fecha_generacion"])
        content_b64 = base64.b64encode(_excel_bytes(empty_df)).decode("ascii")
        return FakeResponse(200, json_data={"content": content_b64, "sha": "fresh-sha"})

    monkeypatch.setattr(gh.requests, "put", fake_put)
    monkeypatch.setattr(gh.requests, "get", fake_get)

    df = pd.DataFrame({"numero": [1], "link": ["a"], "fecha_generacion": ["t1"]})
    new_sha = gh.push_history(
        df, "stale-sha", "owner/repo", "data", "links_qr_fabe.xlsx", "token", "update"
    )

    assert calls["put"] == 2
    assert calls["get"] == 1
    assert new_sha == "final-sha"


def test_push_history_raises_after_failed_retry(monkeypatch):
    def fake_put(url, headers, json, timeout):
        return FakeResponse(409, text="conflict")

    def fake_get(url, headers, params, timeout):
        empty_df = pd.DataFrame(columns=["numero", "link", "fecha_generacion"])
        content_b64 = base64.b64encode(_excel_bytes(empty_df)).decode("ascii")
        return FakeResponse(200, json_data={"content": content_b64, "sha": "fresh-sha"})

    monkeypatch.setattr(gh.requests, "put", fake_put)
    monkeypatch.setattr(gh.requests, "get", fake_get)

    df = pd.DataFrame({"numero": [1], "link": ["a"], "fecha_generacion": ["t1"]})
    with pytest.raises(gh.GithubHistoryError):
        gh.push_history(
            df, "stale-sha", "owner/repo", "data", "links_qr_fabe.xlsx", "token", "update"
        )


def test_find_overlap_returns_matching_rows():
    history_df = pd.DataFrame(
        {"numero": [1, 5, 20], "link": ["a", "b", "c"], "fecha_generacion": ["t1", "t2", "t3"]}
    )

    overlap = gh.find_overlap(history_df, start=1, end=10)

    assert list(overlap["numero"]) == [1, 5]


def test_find_overlap_empty_when_no_match():
    history_df = pd.DataFrame({"numero": [100], "link": ["a"], "fecha_generacion": ["t1"]})

    overlap = gh.find_overlap(history_df, start=1, end=10)

    assert overlap.empty
