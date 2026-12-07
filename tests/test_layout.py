"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben, je Reiter.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden Regler des Reiters aus TAB_KEYS mit dem Preset). Die Tests unten stellen sicher,
dass wirklich JEDER Regler der Seitenleiste in SETTING_SPECS steht und jede Änderung die Hervorhebung aufhebt."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import srt_constants as C
import srt_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
TAB_FUER = {tab: i for i, tab in enumerate(C.TABS)}


def _app(tab=None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    if tab is not None and tab != C.DEFAULT_TAB:
        at.session_state["tab_select"] = tab
        at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at, tab) -> dict:
    """Button-Typ je Preset-Name (die Preset-Buttons der Seitenleiste des Reiters)."""
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS[tab]}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def _anderer_wert(spec, aktuell):
    if spec.options is not None:
        return next(o for o in spec.options if not P.same(o, aktuell))
    return spec.hi if not P.same(aktuell, spec.hi) else spec.lo


@pytest.mark.parametrize("tab", C.TABS)
def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich(tab):
    at = _app(tab)
    namen = list(C.PRESETS[tab])
    assert [b.label for b in at.sidebar.button][: len(namen)] == namen
    assert not [b for b in at.main.button if b.label in namen]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value and "Ausweichkäufe" in at.title[0].value


@pytest.mark.parametrize("tab", C.TABS)
def test_beim_start_ist_genau_das_standard_preset_hervorgehoben(tab):
    typen = _typen(_app(tab), tab)
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS[tab]))]


@pytest.mark.parametrize("tab,name", [(t, n) for t in C.TABS for n in C.PRESETS[t]])
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(tab, name):
    at = _app(tab)
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert [n for n, typ in _typen(at, tab).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at, tab).items() if typ == "primary"] == [name]


@pytest.mark.parametrize("tab", C.TABS)
def test_jeder_regler_der_seitenleiste_steht_in_setting_specs_und_im_reiter(tab):
    at = _app(tab)
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert schluessel == set(P.TAB_KEYS[tab]), schluessel ^ set(P.TAB_KEYS[tab])


@pytest.mark.parametrize("tab,state_key", [(t, k) for t in C.TABS for k in P.TAB_KEYS[t]])
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(tab, state_key):
    at = _app(tab)
    spec = P.SETTING_SPECS[state_key]
    regler = _regler(at, state_key)
    regler.set_value(_anderer_wert(spec, regler.value)).run()
    assert not at.exception, [str(e) for e in at.exception]
    name = next(iter(C.PRESETS[tab]))
    typen = _typen(at, tab)
    assert typen[name] != "primary"                          # das Standard-Preset ist nicht mehr hervorgehoben
    assert list(typen.values()).count("primary") <= 1       # höchstens ein anderes Preset, dessen Werte jetzt genau passen
    # erneutes Anklicken markiert wieder
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _typen(at, tab)[name] == "primary"


def test_handbeispiel_preset_sperrt_die_regler_der_zufallsinstanz():
    at = _app(C.TAB_SORTIMENT)
    at.sidebar.button(key="preset_Handbeispiel Brot, Müsli, Aufstrich (H3)").click().run()
    assert at.sidebar.slider(key="m_n").disabled and at.sidebar.slider(key="m_q0").disabled
    assert any("Handbeispiel H3 statt Zufallsinstanz" in c.value for c in at.caption)
