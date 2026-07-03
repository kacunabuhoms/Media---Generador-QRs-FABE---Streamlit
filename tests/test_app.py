from streamlit.testing.v1 import AppTest


def test_base_url_defaults_to_benavides_link():
    at = AppTest.from_file("app.py")
    at.run()

    assert at.text_input(key="base_url").value == (
        "https://www.benavides.com.mx/servicioalcliente/evaluacion?utm_source="
    )


def test_generate_uses_edited_base_url_and_shows_downloads():
    at = AppTest.from_file("app.py")
    at.run()

    at.text_input(key="base_url").set_value("https://custom.example.com/?id=")
    at.number_input(key="start").set_value(1)
    at.number_input(key="end").set_value(2)
    at.button(key="generate").click().run()

    assert len(at.get("download_button")) == 2
    records_df = at.session_state["last_records_df"]
    assert list(records_df["link"]) == [
        "https://custom.example.com/?id=1",
        "https://custom.example.com/?id=2",
    ]


def test_generate_swaps_reversed_range():
    at = AppTest.from_file("app.py")
    at.run()

    at.number_input(key="start").set_value(10)
    at.number_input(key="end").set_value(8)
    at.button(key="generate").click().run()

    records_df = at.session_state["last_records_df"]
    assert list(records_df["numero"]) == [8, 9, 10]
