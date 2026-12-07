"""Ausgeblendete Regler (KEPT-Muster, DEMO-PLAYBOOK §3): Streamlit löscht den Zustand nicht gezeichneter Regler. Die Werte des anderen Reiters
müssen darum den Reiterwechsel überstehen, auch wenn Permalink, Preset oder Zufalls-Seed-Knopf sie gesetzt haben, während der Reiter verborgen war."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

import srt_constants as C
import srt_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app(**query) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    for k, v in query.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _wechsle(at, tab):
    at.session_state["tab_select"] = tab
    at.run()
    assert not at.exception, [str(e) for e in at.exception]


def test_regler_wert_ueberlebt_den_reiterwechsel():
    at = _app()
    at.sidebar.slider(key="m_n").set_value(20).run()
    _wechsle(at, C.TAB_FLAECHE)
    at.sidebar.slider(key="f_n").set_value(9).run()
    _wechsle(at, C.TAB_SORTIMENT)
    assert at.sidebar.slider(key="m_n").value == 20
    _wechsle(at, C.TAB_FLAECHE)
    assert at.sidebar.slider(key="f_n").value == 9


def test_permalink_fuer_den_verborgenen_reiter_greift_beim_wechsel():
    at = _app(tab="sortiment", fn="9", fb="gross", mn="14")
    assert at.sidebar.slider(key="m_n").value == 14
    _wechsle(at, C.TAB_FLAECHE)
    assert at.sidebar.slider(key="f_n").value == 9 and at.sidebar.select_slider(key="f_beta").value == "gross"


def test_preset_des_anderen_reiters_bleibt_nach_dem_wechsel_hervorgehoben():
    at = _app()
    at.sidebar.button(key="preset_30 Artikel").click().run()
    _wechsle(at, C.TAB_FLAECHE)
    at.sidebar.button(key="preset_Mit Mindestpräsentation").click().run()
    _wechsle(at, C.TAB_SORTIMENT)
    assert at.sidebar.slider(key="m_n").value == 30
    assert [b.label for b in at.sidebar.button if b.proto.type == "primary"] == ["30 Artikel"]
    _wechsle(at, C.TAB_FLAECHE)
    assert at.sidebar.toggle(key="f_min").value is True
    assert [b.label for b in at.sidebar.button if b.proto.type == "primary"] == ["Mit Mindestpräsentation"]


def test_zufalls_seed_knopf_setzt_den_wert_und_merkt_ihn():
    at = _app()
    alt = at.sidebar.number_input(key="m_seed").value
    at.sidebar.button(key="rand_m").click().run()
    neu = at.sidebar.number_input(key="m_seed").value
    assert 0 <= neu <= C.SEED_MAX and neu != alt
    _wechsle(at, C.TAB_FLAECHE)
    _wechsle(at, C.TAB_SORTIMENT)
    assert at.sidebar.number_input(key="m_seed").value == neu


def test_kept_schluessel_stehen_fuer_jeden_regler_im_sitzungszustand():
    at = _app()
    for key in P.TAB_KEYS[C.TAB_SORTIMENT]:
        assert P.KEPT[key] in at.session_state, key
    _wechsle(at, C.TAB_FLAECHE)
    for key in P.SETTING_SPECS:
        assert P.KEPT[key] in at.session_state or key in P.TAB_KEYS[C.TAB_SORTIMENT], key


def test_adresszeile_spiegelt_reiter_und_einstellungen_des_gewaehlten_reiters():
    at = _app()
    assert at.query_params["tab"] == "sortiment" and at.query_params["mn"] == str(C.M_DEFAULT_N)
    _wechsle(at, C.TAB_FLAECHE)
    assert at.query_params["tab"] == "flaeche" and at.query_params["fn"] == str(C.F_DEFAULT_N)
    at.sidebar.slider(key="f_n").set_value(7).run()
    assert at.query_params["fn"] == "7"
