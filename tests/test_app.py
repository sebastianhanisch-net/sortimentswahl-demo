"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


# --- Zusatztests dieser Demo (Reiter 1, Handbeispiele): die Vorlage oben deckt nur den Standardreiter ab -------------------------------------
def test_reiter_flaeche_und_handbeispiele_laden_ohne_fehler():
    at = _fresh_app()
    at.session_state["tab_select"] = "Fläche zuteilen"
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    for key in ("preset_Handbeispiel H2", "preset_Mit Mindestpräsentation"):
        at.sidebar.button(key=key).click().run(timeout=TIMEOUT)
        assert not at.exception, (key, [str(e) for e in at.exception])
    for ziel in ("h1", "h2"):
        at.sidebar.selectbox(key="f_quelle").set_value(ziel).run(timeout=TIMEOUT)
        assert not at.exception, (ziel, [str(e) for e in at.exception])


def test_reiter_sortiment_handbeispiel_und_alle_fehlerarten_laden_ohne_fehler():
    at = _fresh_app()
    at.sidebar.selectbox(key="m_quelle").set_value("h3").run(timeout=TIMEOUT)
    assert not at.exception
    at.sidebar.selectbox(key="m_quelle").set_value("zufall").run(timeout=TIMEOUT)
    for art in ("beta_shift", "beta_noise", "v0", "marge", "geschmack"):
        for stufe in (1, 3):
            at.sidebar.selectbox(key="m_fehler_art").set_value(art).run(timeout=TIMEOUT)
            at.sidebar.slider(key="m_fehler_stufe").set_value(stufe).run(timeout=TIMEOUT)
            assert not at.exception, (art, stufe, [str(e) for e in at.exception])


def test_gegenprobe_und_simulation_im_expander_laufen():
    at = _fresh_app()
    at.button(key="enum_btn").click().run(timeout=TIMEOUT)
    assert not at.exception and any("stimmt in" in s.value for s in at.success)
    at.button(key="sim_btn").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert any(len(d.value) == 2 for d in at.dataframe)
