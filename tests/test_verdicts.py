"""Verdikte an von Hand gesetzten Zeilen (DEMO-PLAYBOOK §12): jede Schwelle und jede genannte Zahl steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt Zeilen, nicht Seeds."""

import numpy as np
import pytest

import srt_evaluation as ev
import srt_frozen as F


def _st(mean, n=900, mx=None, n_exact=0, gt1=0.0):
    return {"n": n, "mean": mean, "max": mx if mx is not None else mean * 3, "n_exact": n_exact, "gt1": gt1, "se": 0.1, "median": mean, "p95": mean * 2, "exact": n_exact / n}


def _row(prop=3.5, ratio=7.2, prop_abg=1.5, ratio_abg=5.4, greedy=None, einzel=None, n=900):
    return {"regeln": {"prop_std": _st(prop, n), "ratio_std": _st(ratio, n), "prop_abg": _st(prop_abg, n), "ratio_abg": _st(ratio_abg, n),
                       "greedy": greedy or _st(0.0, n, 0.0, n), "greedy_einzel": einzel or _st(0.0, n, 0.0, n)}}


# ------------------------------------------------------------------ Reiter 1
def test_regeln_ohne_zeile_sagt_keine_messreihe():
    kind, text = ev.verdict_flaeche_regeln(None, "A", "mittel")
    assert kind == "info" and "keine gefrorene Messreihe" in text


def test_regeln_nennt_alle_vier_zahlen_und_die_zahl_der_instanzen():
    kind, text = ev.verdict_flaeche_regeln(_row(), "A", "mittel")
    assert kind == "info"
    for s in ("7,2 %", "5,4 %", "3,5 %", "1,5 %", "900 Instanzen", "ohne Mindestpräsentation (Familie A)", "β 0,3 bis 0,6"):
        assert s in text, s
    assert "mit Mindestpräsentation 1 bis 3 (Familie B)" in ev.verdict_flaeche_regeln(_row(), "B", "mittel")[1]


def test_rangfolge_kehrt_sich_um():
    klein, gross = _row(prop=1.8, ratio=14.5), _row(prop=10.1, ratio=1.4)
    kind, text = ev.verdict_flaeche_rangfolge(klein, gross)
    assert kind == "info" and "die Rangfolge kehrt sich um." in text and "andersherum" not in text
    for s in ("14,5 %", "1,4 %", "1,8 %", "10,1 %", "je 900 Instanzen"):
        assert s in text


def test_rangfolge_andersherum_und_ohne_wechsel():
    assert "andersherum als erwartet" in ev.verdict_flaeche_rangfolge(_row(prop=9, ratio=2), _row(prop=2, ratio=9))[1]
    assert "wechselt zwischen kleiner und großer Krümmung nicht" in ev.verdict_flaeche_rangfolge(_row(prop=2, ratio=9), _row(prop=3, ratio=8))[1]
    assert "fehlen" in ev.verdict_flaeche_rangfolge(None, _row())[1]


def test_rangfolge_gleichstand_zaehlt_nicht_als_umkehr():
    assert "nicht" in ev.verdict_flaeche_rangfolge(_row(prop=5, ratio=5), _row(prop=4, ratio=4))[1].split(".")[0]


def test_greedy_alle_exakt_ist_success_sonst_info():
    kind, text = ev.verdict_greedy(_row(), "A", "mittel", "sprung")
    assert kind == "success" and "in 900 von 900 Instanzen exakt" in text and "Mit Mindestpräsentation ist der Greedy nicht beweisbar" not in text
    row = _row(greedy=_st(0.02, 900, 2.8, 840, 0.01), einzel=_st(61.8, 900, 90.0, 1, 0.99))
    kind, text = ev.verdict_greedy(row, "B", "mittel", "sprung")
    assert kind == "info" and "in 840 von 900 Instanzen exakt" in text and "0,020 %" in text and "größter Verlust 2,8 %" in text and "über 1 % in 1,0 %" in text
    assert "33,3 % Verlust" in text
    kind, text = ev.verdict_greedy(row, "B", "mittel", "einzel")
    assert "Einzelschritt" in text and "in 1 von 900 Instanzen exakt" in text and "61,800 %" in text


def test_greedy_beta_ueber_1_nennt_die_warnung_nur_in_familie_a():
    row = _row(greedy=_st(0.1, 900, 1.0, 800))
    assert "nicht mehr gesichert" in ev.verdict_greedy(row, "A", "ueber1", "einzel")[1]
    assert "nicht mehr gesichert" not in ev.verdict_greedy(row, "B", "gross", "einzel")[1]
    assert "nicht mehr gesichert" not in ev.verdict_greedy(row, "A", "gross", "einzel")[1]
    assert ev.verdict_greedy(None, "A", "klein", "sprung")[0] == "info"


def test_greedy_zaehlung_und_ueberschrift_an_gesetzten_zeilen():
    a = [_row(), _row(), _row()]
    b = [_row(greedy=_st(0.02, 900, 2.8, 831), einzel=_st(61.0, 900, 80.0, 1)) for _ in range(3)]
    assert ev.greedy_total(a) == (2700, 2700, 2700, 3)
    assert ev.greedy_total(b) == (2493, 3, 2700, 3)
    assert ev.greedy_total([None, a[0]])[3] == 1
    kind, text = ev.verdict_greedy_headline(a, b)
    assert kind == "success"
    for s in ("2700 von 2700 Instanzen exakt", "(Einzelschritt-Fassung: 2700 von 2700)", "2493 von 2700", "0,020 %", "bis 2,8 %", "61,0 % Verlust", "3 von 2700 exakt", "Je 900 Instanzen"):
        assert s in text, s
    assert ev.verdict_greedy_headline([], b)[0] == "info"


# ------------------------------------------------------------------ Reiter 2
def _cell(sep, n=200, **kw):
    c = {"sep": _st(sep, n), "del_opt_anteil": 0.5, "del_sep_anteil": 0.2, "buy_opt": 0.65, "buy_sep": 0.72}
    c["sep"]["median"] = sep - 1
    c["sep"]["p95"] = sep + 10
    c.update(kw)
    return c


def test_kannibalisierung_nennt_die_zahlen_der_reihen():
    q0 = {0.3: _cell(8.2), 0.05: _cell(20.8), 0.9: _cell(0.11)}
    marge = {"0": _cell(0.06)}
    kind, text = ev.verdict_kannibal(q0, marge, "0.2-0.9")
    assert kind == "info"
    for s in ("im Mittel 8,2 %", "Median 7,2 %", "95-%-Quantil 18,2 %", "bei 5 % Nichtkauf 20,8 %", "bei 90 % 0,11 %", "gleichen Margen sind es 0,06 %", "β 0,2 bis 0,9", "je 200 Instanzen"):
        assert s in text, s
    assert "fehlen" in ev.verdict_kannibal({}, marge, "0.2-0.9")[1]


def test_haupt_bereich_nennt_min_max_und_standardfehler():
    cells = [_cell(6.0), _cell(9.1)]
    cells[0]["sep"]["se"], cells[1]["sep"]["se"] = 0.2, 0.6
    text = ev.verdict_haupt_bereich(cells)[1]
    assert "zwischen 6,0 und 9,1 %" in text and "0,2 bis 0,6 Prozentpunkte" in text and "je 200 Instanzen" in text


def test_auslisten_bereiche_und_zaehlungen():
    cells = [_cell(7, del_opt_anteil=0.34, del_sep_anteil=0.02, buy_opt=0.63, buy_sep=0.71), _cell(8, del_opt_anteil=0.64, del_sep_anteil=0.49, buy_opt=0.69, buy_sep=0.75)]
    sp = {"12": {"spitze": 72, "instanzen": 100}, "20": {"spitze": 37, "instanzen": 50}}
    kl = {"K|None": {"nicht_optimal": 0, "instanzen": 2000}, "K|2": {"nicht_optimal": 1665, "instanzen": 2000}}
    kind, text = ev.verdict_auslisten(cells, sp, kl)
    assert kind == "info"
    for s in ("34 bis 64 % der Artikel", "2 bis 49 %", "Kaufanteil 0,63 bis 0,69 gegen 0,71 bis 0,75", "72 von 100", "37 von 50", "0 von 2000 Gegenfällen", "1665 von 2000", "kein Messbefund über Kundschaft"):
        assert s in text, s


def _fehler_rows():
    r = {"separabel": _st(8.0, 200, 30.0)}
    for art, par in (("beta_shift", 0.1), ("beta_shift", -0.1), ("beta_noise", 0.05), ("v0", 2.0), ("v0", 0.5), ("marge", 0.5)):
        r[f"{art}|{par}"] = _st(0.11 if par in (0.1, 0.05) else 0.13, 200, 1.7 if par > 0 else 1.2)
    return r


def test_fehler_je_art_nennt_zahl_und_vergleich():
    rows = _fehler_rows()
    k, t = ev.verdict_fehler("beta_shift", 0.1, rows, {})
    assert "0,11 % bzw. 0,13 %" in t and "größter Fall 1,7 %" in t and "verliert 8,0 %" in t and "200 Instanzen" in t and "nicht gemessen" in t
    t = ev.verdict_fehler("beta_noise", 0.05, rows, {})[1]
    assert "Streuung 0,05" in t and "0,11 %" in t
    t = ev.verdict_fehler("v0", 2.0, rows, {})[1]
    assert "Faktor 2" in t and "0,11 % bzw. 0,13 %" not in t.split("kostet")[0]
    t = ev.verdict_fehler("marge", 0.5, rows, {})[1]
    assert "Glättung 50 %" in t and "100 % heißt: alle Margen als gleich angenommen" in t


def test_fehler_geschmack_nennt_beide_verluste():
    b15 = {"1.5": {"einzel_mnl": _st(0.4, 100, 3.2), "sep": _st(7.7, 100, 20.0)}}
    k, t = ev.verdict_fehler("geschmack", 1.5, {}, b15)
    assert "Streuung 1,5" in t and "im Mittel 0,40 %" in t and "größter Fall 3,2 %" in t and "7,7 %" in t and "8 Artikel, 100 Instanzen" in t


def test_fehler_gegen_die_gefrorene_tabelle_alle_arten_und_stufen():
    """Jede Auswahl des Reglers hat eine gefrorene Messzeile (kein KeyError im Verdikt)."""
    import srt_constants as C
    rows, b15 = F.load("fehler")["b14"], F.load("fehler")["b15"]
    for art in C.FEHLER_ARTEN:
        for par in C.FEHLER_STUFEN[art]:
            kind, text = ev.verdict_fehler(art, par, rows, b15)
            assert kind == "info" and "%" in text


def test_vergleichssatz_drei_zweige():
    a = [3.0] * 30
    assert "verliert mehr als B" in ev.compare_sentence("A", a, "B", [1.0, 1.1] * 15)
    assert "verliert weniger als B" in ev.compare_sentence("A", [1.0, 1.1] * 15, "B", a)
    t = ev.compare_sentence("A", [1.0, 3.0, 1.0, 3.0], "B", [2.0, 2.0, 2.0, 2.0])
    assert "nicht außerhalb der Streuung" in t and "4 Instanzen" in t and "Differenz im Mittel 0,00" in t
    assert "95-%-Intervall" in t


def test_vergleichssatz_schwelle_ist_das_intervall_nicht_der_mittelwert():
    rng = np.random.default_rng(3)                      # fester Seed
    a = list(rng.normal(1.0, 5.0, 8))
    b = [0.0] * 8
    assert "nicht außerhalb der Streuung" in ev.compare_sentence("A", a, "B", b)          # Mittel positiv, Intervall enthält 0


def test_h4_und_hand_flaeche_liefern_dieselben_ergebnisse_wie_im_text():
    from fractions import Fraction
    assert ev.hand_h4()["two"][1] == Fraction(7, 2)
    assert ev.hand_flaeche("h2")["opt"] == 21
