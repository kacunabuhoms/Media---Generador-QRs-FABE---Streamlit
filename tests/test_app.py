import pandas as pd
from streamlit.testing.v1 import AppTest

import github_history

EMPTY_HISTORY = pd.DataFrame(columns=["numero", "link", "fecha_generacion"])


def _patch_history(monkeypatch, history_df=None, pushed_calls=None):
    if history_df is None:
        history_df = EMPTY_HISTORY

    def fake_fetch_history(repo, branch, path, token):
        return history_df.copy(), "sha-123"

    def fake_push_history(df, sha, repo, branch, path, token, message):
        if pushed_calls is not None:
            pushed_calls.append(df.copy())
        return "sha-456"

    monkeypatch.setattr(github_history, "fetch_history", fake_fetch_history)
    monkeypatch.setattr(github_history, "push_history", fake_push_history)


def test_base_url_defaults_to_benavides_link(monkeypatch):
    _patch_history(monkeypatch)

    at = AppTest.from_file("app.py")
    at.secrets["GITHUB_TOKEN"] = "fake-token"
    at.run()

    assert at.text_input(key="base_url").value == (
        "https://www.benavides.com.mx/servicioalcliente/evaluacion?utm_source="
    )


def test_generate_uses_edited_base_url(monkeypatch):
    pushed = []
    _patch_history(monkeypatch, pushed_calls=pushed)

    at = AppTest.from_file("app.py")
    at.secrets["GITHUB_TOKEN"] = "fake-token"
    at.run()

    at.text_input(key="base_url").set_value("https://custom.example.com/?id=")
    at.number_input(key="start").set_value(1)
    at.number_input(key="end").set_value(2)
    at.button(key="generate").click().run()

    assert list(pushed[0]["link"]) == [
        "https://custom.example.com/?id=1",
        "https://custom.example.com/?id=2",
    ]


def test_blocks_overlapping_range_without_override(monkeypatch):
    history = pd.DataFrame(
        {
            "numero": [5],
            "link": ["https://www.benavides.com.mx/servicioalcliente/evaluacion?utm_source=5"],
            "fecha_generacion": ["2026-01-01T00:00:00"],
        }
    )
    pushed = []
    _patch_history(monkeypatch, history_df=history, pushed_calls=pushed)

    at = AppTest.from_file("app.py")
    at.secrets["GITHUB_TOKEN"] = "fake-token"
    at.run()

    at.number_input(key="start").set_value(1)
    at.number_input(key="end").set_value(10)
    at.button(key="generate").click().run()

    assert len(at.error) == 1
    assert "5" in at.error[0].value
    assert pushed == []


def test_allows_overlapping_range_with_override(monkeypatch):
    history = pd.DataFrame(
        {
            "numero": [5],
            "link": ["https://www.benavides.com.mx/servicioalcliente/evaluacion?utm_source=5"],
            "fecha_generacion": ["2026-01-01T00:00:00"],
        }
    )
    pushed = []
    _patch_history(monkeypatch, history_df=history, pushed_calls=pushed)

    at = AppTest.from_file("app.py")
    at.secrets["GITHUB_TOKEN"] = "fake-token"
    at.run()

    at.number_input(key="start").set_value(1)
    at.number_input(key="end").set_value(10)
    at.checkbox(key="override").set_value(True)
    at.button(key="generate").click().run()

    assert len(at.error) == 0
    assert len(pushed) == 1
