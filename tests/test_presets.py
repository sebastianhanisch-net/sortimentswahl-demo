"""Presets je Reiter: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, jedes Preset rechnet ohne Fehler."""

import pytest

import srt_constants as C
import srt_evaluation as ev
import srt_presets as P

ALLE = [(tab, name) for tab, presets in C.PRESETS.items() for name in presets]


def test_jedes_preset_hat_eine_hilfe_und_nur_bekannte_regler():
    namen = [n for _, n in ALLE]
    assert len(namen) == len(set(namen)), "Presetnamen müssen über die Reiter eindeutig sein (Schlüssel der Buttons)"
    assert set(namen) == set(C.PRESET_HELP)
    for tab, name in ALLE:
        assert C.PRESET_HELP[name]
        assert set(C.PRESETS[tab][name]) <= set(P.TAB_KEYS[tab]), name


def test_jeder_reiter_hat_ein_standard_preset_gleich_den_standardeinstellungen():
    for tab in C.TABS:
        erstes = next(iter(C.PRESETS[tab]))
        assert C.PRESETS[tab][erstes] == {}
        assert all(P.same(P.preset_value(tab, erstes, k), P.SETTING_SPECS[k].default) for k in P.TAB_KEYS[tab])
    assert ev.FSettings().n == C.F_DEFAULT_N and ev.MSettings().n == C.M_DEFAULT_N


def test_defaults_der_konstanten_gleich_den_defaults_der_regler():
    for k, v in {**C.DEFAULTS_FLAECHE, **C.DEFAULTS_SORTIMENT}.items():
        assert P.same(P.SETTING_SPECS[k].default, v), k


def test_presetwerte_liegen_in_den_reglergrenzen_oder_optionen():
    for tab, name in ALLE:
        for k in P.TAB_KEYS[tab]:
            v = P.preset_value(tab, name, k)
            assert P._snap(P.SETTING_SPECS[k], v) is not None, (name, k, v)
            assert P.same(P._snap(P.SETTING_SPECS[k], v), v), (name, k, v)


def test_jeder_regler_gehoert_zu_genau_einem_reiter():
    alle = [k for ks in P.TAB_KEYS.values() for k in ks]
    assert sorted(alle) == sorted(P.SETTING_SPECS) and len(alle) == len(set(alle))
    assert len({s.url_param for s in P.SETTING_SPECS.values()}) == len(P.SETTING_SPECS)      # Adressparameter eindeutig


def test_jedes_preset_unterscheidet_sich_von_jedem_anderen_im_reiter():
    for tab, presets in C.PRESETS.items():
        werte = [tuple(P.preset_value(tab, n, k) for k in P.TAB_KEYS[tab]) for n in presets]
        assert len(set(werte)) == len(werte), tab


def test_jedes_preset_rechnet_ohne_fehler_und_nennt_ein_ergebnis():
    for name, p in C.PRESETS[C.TAB_SORTIMENT].items():
        ms = ev.MSettings(**{k[2:]: p.get(k, P.SETTING_SPECS[k].default) for k in P.TAB_KEYS[C.TAB_SORTIMENT]})
        a = ev.analyse_sortiment(ms)
        assert a["best"] > 0 and a["rows"]["Optimum"]["loss"] == pytest.approx(0.0, abs=1e-9), name
        if "m_fehler_art" in p:
            assert "loss" in ev.live_error_example(ms)
    for name, p in C.PRESETS[C.TAB_FLAECHE].items():
        fs = ev.FSettings(**{("mindest" if k == "f_min" else k[2:]): p.get(k, P.SETTING_SPECS[k].default) for k in P.TAB_KEYS[C.TAB_FLAECHE]})
        if fs.quelle == "zufall":
            assert ev.analyse_flaeche(fs)["res"]["_opt"] > 0, name
        else:
            assert ev.hand_flaeche(fs.quelle)["opt"] > 0


def test_preset_wirkungen_sind_die_beschriebenen():
    """Die Presets sind nicht wirkungslos: Starke Substitution verliert mehr als Standard, Kaum Substitution und Gleiche Margen fast nichts."""
    def verlust(**kw):
        return ev.sample_sortiment(ev.MSettings(**kw), 20)["agg"]["sep"]["mean"]
    std = verlust()
    assert verlust(q0=0.05) > std > verlust(q0=0.9)
    assert verlust(marge=0) < 1.0 < std


def test_voreinstellungen_der_regler_stehen_in_den_optionen():
    for k, spec in P.SETTING_SPECS.items():
        assert P._snap(spec, spec.default) is not None, k
