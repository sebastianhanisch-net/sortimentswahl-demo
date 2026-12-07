"""Handbeispiele H1 bis H4b: jede Zahl wird hier mit Brüchen (`fractions`) und Aufzählung neu gerechnet und mit der Bibliothek der Demo verglichen.

Die Handwerte stehen im Plan (H1 36/35/33, H2 21/14, H3 8/7, 5/4, 16/11, 149/119, 9/64, 21/32, H3b 20/313, H4 61/17, 7/2, 45/13)."""

import itertools
import math
from fractions import Fraction as Fr

import numpy as np
import pytest

import srt_constants as C
import srt_evaluation as ev
import srt_mnl as M
import srt_sep as S


# ------------------------------------------------------------------ H1 und H2: Flächenzuteilung
def _brute_tables(tables, cap):
    """Aufzählung aller Belegungen (None = nicht führbar); Rückgabe (Optimum, Belegung)."""
    names = list(tables)
    best, arg = -1, None
    for combo in itertools.product(*[range(len(tables[k])) for k in names]):
        if sum(combo) > cap:
            continue
        vals = [tables[k][s] for k, s in zip(names, combo)]
        if any(v is None for v in vals):
            continue
        if sum(vals) > best:
            best, arg = sum(vals), combo
    return best, arg


def test_h1_optimum_und_beide_faustregeln_von_hand():
    opt, arg = _brute_tables(C.H1_TABLES, C.H1_S)
    assert opt == 36 and arg == (3, 1, 1)
    # von Hand: proportional zum Gewinn bei einem Facing (10 : 8 : 6) -> 2, 2, 1; Marge je Fläche zuerst: A bis zur Obergrenze 4, B 1
    assert C.H1_TABLES["A"][2] + C.H1_TABLES["B"][2] + C.H1_TABLES["C"][1] == 17 + 12 + 6 == 35
    assert C.H1_TABLES["A"][4] + C.H1_TABLES["B"][1] == 25 + 8 == 33
    h = ev.hand_flaeche("h1")
    assert h["value"]["Optimum"] == 36
    assert h["value"]["Marginal-Greedy mit Sprüngen"] == 36 and h["value"]["Marginal-Greedy, Einzelschritt"] == 36
    assert h["value"]["proportional zum Gewinn bei einem Facing"] == 35
    assert h["value"]["Marge je Fläche zuerst"] == 33
    assert h["loss"]["proportional zum Gewinn bei einem Facing"] == pytest.approx(100 / 36)       # 2,8 %
    assert h["loss"]["Marge je Fläche zuerst"] == pytest.approx(300 / 36)                           # 8,3 %


def test_h1_zuwaechse_fallen():
    for t in C.H1_TABLES.values():
        gains = [b - a for a, b in zip(t, t[1:])]
        assert gains == sorted(gains, reverse=True)


def test_h2_mindestpraesentation_bricht_den_greedy():
    opt, arg = _brute_tables(C.H2_TABLES, C.H2_S)
    assert opt == 21 and arg == (3, 1)
    h = ev.hand_flaeche("h2")
    assert h["value"]["Optimum"] == 21
    assert h["value"]["Marginal-Greedy mit Sprüngen"] == 14
    assert h["value"]["Marginal-Greedy, Einzelschritt"] == 14
    assert h["loss"]["Marginal-Greedy mit Sprüngen"] == pytest.approx(100 * 7 / 21)                # 33,3 %
    assert list(h["alloc"]["Marginal-Greedy mit Sprüngen"]) == [0, 2]


# ------------------------------------------------------------------ H3: Kannibalisierung (MNL)
V3 = [[Fr(x) for x in row] for row in C.H3_V]
M3 = [Fr(x) for x in C.H3_M]


def _gewinn(alloc, v0=Fr(3)):
    x = [V3[j][s] for j, s in enumerate(alloc)]
    return sum(m * xi for m, xi in zip(M3, x)) / (v0 + sum(x))


def test_h3_siebzehn_belegungen_und_die_handwerte():
    belegungen = [a for a in itertools.product(range(3), repeat=3) if sum(a) <= 3]
    assert len(belegungen) == 17
    assert _gewinn((1, 1, 1)) == Fr(8, 7)
    assert _gewinn((1, 0, 2)) == Fr(5, 4)
    best = max(belegungen, key=_gewinn)
    assert best == (0, 1, 2) and _gewinn(best) == Fr(16, 11)
    # kein anderer Plan erreicht das Optimum
    assert sorted(_gewinn(a) for a in belegungen)[-2] < Fr(16, 11)


def test_h3_bibliothek_stimmt_mit_den_brüchen_ueberein(h3):
    inst, V = h3
    best, alloc, steps = M.mnl_exact(inst, V)
    assert alloc.tolist() == [0, 1, 2] and best == pytest.approx(16 / 11) and steps == 3
    assert M.profit(inst, V, np.array([1, 1, 1])) == pytest.approx(8 / 7)
    ref = M.ref_plan(3, 3, 2)
    assert ref.tolist() == [1, 1, 1]
    sep, tb, pred = M.separable_plan(inst, V, ref)
    assert sep.tolist() == [1, 0, 2]
    assert pred == pytest.approx(149 / 119)                       # vorhergesagt
    assert M.profit(inst, V, sep) == pytest.approx(5 / 4)          # wahrer Wert
    # die Einzelexperimente von Hand: A 3/7 und 1/2, B 1/7 und 4/15, C 4/7 und 14/17
    soll = [(3 / 7, 1 / 2), (1 / 7, 4 / 15), (4 / 7, 14 / 17)]
    for j in range(3):
        assert tb[j, 1] == pytest.approx(soll[j][0]) and tb[j, 2] == pytest.approx(soll[j][1])


def test_h3_vorhergesagte_summe_149_119_als_bruch():
    # Tabellenwerte des Einzelexperiments als Brüche: Artikel A bei 0 Facings: 0, B bei 2: 4/15, C bei 2: 14/17 ...
    x_ref = [V3[j][1] for j in range(3)]
    total = sum(x_ref)
    tabelle = lambda j, s: M3[j] * V3[j][s] / (3 + (total - x_ref[j]) + V3[j][s]) if s else Fr(0)
    assert tabelle(0, 1) + tabelle(1, 0) + tabelle(2, 2) == Fr(3, 7) + 0 + Fr(14, 17) == Fr(149, 119)


def test_h3_beide_zaehleinheiten_14_1_gegen_65_6(h3):
    inst, V = h3
    verlust = 1 - Fr(5, 4) / Fr(16, 11)
    assert verlust == Fr(9, 64)
    zuwachs = Fr(16, 11) - Fr(8, 7)
    assert zuwachs == Fr(24, 77)
    geholt = Fr(5, 4) - Fr(8, 7)
    assert geholt == Fr(3, 28)
    assert geholt / zuwachs == Fr(11, 32) and 1 - geholt / zuwachs == Fr(21, 32)
    assert float(verlust) * 100 == pytest.approx(14.0625) and float(1 - geholt / zuwachs) * 100 == pytest.approx(65.625)
    # die Bibliothek
    a = M.analyse_plans(inst, V)
    assert a["rows"]["Übersieht Ausweichkäufe (separabel)"]["loss"] == pytest.approx(100 * 9 / 64)
    ref, sep, opt = (a["rows"][k]["profit"] for k in ("Ausgangsplan", "Übersieht Ausweichkäufe (separabel)", "Optimum"))
    assert 100 * (1 - (sep - ref) / (opt - ref)) == pytest.approx(100 * 21 / 32)


def test_h3_kundschaft_kaufanteil_und_log_summe(h3):
    inst, V = h3
    a = M.analyse_plans(inst, V)
    sep, opt = a["rows"]["Übersieht Ausweichkäufe (separabel)"], a["rows"]["Optimum"]
    assert sep["buy"] == pytest.approx(13 / 16) and opt["buy"] == pytest.approx(8 / 11)       # 81,3 % gegen 72,7 %
    assert sep["logsum"] == pytest.approx(math.log(16 / 3), abs=1e-12)                          # 1,67
    assert opt["logsum"] == pytest.approx(math.log(11 / 3), abs=1e-12)                          # 1,30
    assert round(sep["logsum"], 2) == 1.67 and round(opt["logsum"], 2) == 1.30


def test_h3_auslisten_zaehlt_null_facings(h3):
    inst, V = h3
    a = M.analyse_plans(inst, V)
    assert a["rows"]["Optimum"]["delisted"] == 1 and a["rows"]["Optimum"]["alloc"][0] == 0    # Standardbrot fliegt raus
    assert a["rows"]["Optimum"]["delisted"] == int(sum(1 for s in a["rows"]["Optimum"]["alloc"] if s == 0))


def test_h3_dinkelbach_schritte_5_4_dann_16_11(h3):
    inst, V = h3
    # von Hand: lambda0 = 0: größte Summe m*V ist (1, 0, 2) mit 20 -> lambda1 = 20/16 = 5/4
    summen = {a: sum(M3[j] * V3[j][s] for j, s in enumerate(a)) for a in itertools.product(range(3), repeat=3) if sum(a) <= 3}
    assert max(summen.items(), key=lambda kv: kv[1])[0] == (1, 0, 2) and max(summen.values()) == 20
    lam1 = Fr(20, 16)
    assert lam1 == Fr(5, 4)
    rest1 = max(sum((M3[j] - lam1) * V3[j][s] for j, s in enumerate(a)) for a in summen) - lam1 * 3
    assert rest1 == Fr(9, 4) > 0
    best1 = max(summen, key=lambda a: sum((M3[j] - lam1) * V3[j][s] for j, s in enumerate(a)))
    assert best1 == (0, 1, 2) and _gewinn(best1) == Fr(16, 11)
    path = M.dinkelbach_path(inst, V)
    assert len(path) == 3
    assert path[0][0] == 0.0 and path[1][0] == pytest.approx(5 / 4) and path[2][0] == pytest.approx(16 / 11)
    assert path[1][1] == pytest.approx(9 / 4) and abs(path[2][1]) < 1e-12


def test_h3b_ohne_substitution_kein_verlust():
    """Nichtkauf-Gewicht 300 statt 3: separabel und MNL wählen beide (1, 0, 2), Gewinn 20/313, Verlust 0."""
    inst = {"m": np.array(C.H3_M, float), "v0": 300.0, "S": 3, "n": 3, "u": 2}
    V = np.array(C.H3_V, float)
    best, alloc, _ = M.mnl_exact(inst, V)
    assert alloc.tolist() == [1, 0, 2] and best == pytest.approx(20 / 313)
    sep, _, _ = M.separable_plan(inst, V, M.ref_plan(3, 3, 2))
    assert sep.tolist() == [1, 0, 2]
    assert M.loss_pct(inst, V, sep, best) == pytest.approx(0.0, abs=1e-12)
    # per Brüchen
    g = lambda a: _gewinn(a, Fr(300))
    assert max((a for a in itertools.product(range(3), repeat=3) if sum(a) <= 3), key=g) == (1, 0, 2) and g((1, 0, 2)) == Fr(20, 313)


# ------------------------------------------------------------------ H4: umsatzgeordnet
def test_h4_klassisches_sortiment_von_hand():
    rev, att, v0 = [Fr(8), Fr(5), Fr(4), Fr(2)], [Fr(5), Fr(1), Fr(4), Fr(3)], Fr(7)
    prof = lambda s: sum(rev[j] * att[j] for j in s) / (v0 + sum(att[j] for j in s))
    assert prof((0, 1, 2)) == Fr(61, 17)
    assert prof((0, 2)) == Fr(7, 2)
    assert prof((0, 1)) == Fr(45, 13)
    teilmengen = [s for k in range(1, 5) for s in itertools.combinations(range(4), k)]
    assert max(teilmengen, key=prof) == (0, 1, 2)
    assert max((s for s in teilmengen if len(s) <= 2), key=prof) == (0, 2)
    # die beste umsatzgeordnete Menge mit höchstens 2 Artikeln ist {1, 2} und nicht optimal
    assert max([(0,), (0, 1)], key=prof) == (0, 1) and prof((0, 1)) < prof((0, 2))
    h = ev.hand_h4()
    assert h["free"] == ((0, 1, 2), Fr(61, 17)) and h["two"] == ((0, 2), Fr(7, 2)) and h["ordered_two"] == ((0, 1), Fr(45, 13))


def test_h4_mnl_loeser_findet_dieselben_mengen():
    """Der MNL-Löser mit einem Facing je Artikel ist das klassische Sortimentsproblem (Mengenwahl) und muss H4 treffen."""
    V = np.array([[0, 5], [0, 1], [0, 4], [0, 3]], float)
    for S_, soll, mengen in ((4, 61 / 17, [1, 1, 1, 0]), (2, 7 / 2, [1, 0, 1, 0])):
        inst = {"m": np.array([8, 5, 4, 2], float), "v0": 7.0, "S": S_, "n": 4, "u": 1}
        best, alloc, _ = M.mnl_exact(inst, V)
        assert best == pytest.approx(soll) and alloc.tolist() == mengen


def test_h4b_elastizitaet_ist_beta_mal_eins_minus_kaufanteil():
    """Absatzelastizität im MNL: d ln p_j / d ln s_j = beta_j (1 - p_j) (finite Differenz mit reellen Facings), nicht beta_j."""
    v, beta, v0 = np.array([1.3, 0.8, 2.0]), np.array([0.4, 0.7, 0.5]), 1.1

    def p(s):
        x = v * s ** beta
        return x / (v0 + x.sum())

    s0 = np.array([2.0, 3.0, 1.5])
    h = 1e-6
    for j in range(3):
        up, down = s0.copy(), s0.copy()
        up[j] *= 1 + h
        down[j] *= 1 - h
        el = (math.log(p(up)[j]) - math.log(p(down)[j])) / (math.log(1 + h) - math.log(1 - h))
        assert el == pytest.approx(beta[j] * (1 - p(s0)[j]), rel=1e-6)
        assert abs(el - beta[j]) > 0.01     # und eben nicht beta selbst


def test_separable_absatzkurve_hat_elastizitaet_beta():
    """Reiter 1: Absatz a * s^beta hat die Elastizität beta (doppelte Fläche: Absatz mal 2^beta; beta = 0,17 heißt rund 12,5 % mehr)."""
    assert 2 ** 0.17 == pytest.approx(1.125, abs=0.001)
    assert (2.0 * 4 ** 0.5) / (2.0 * 2 ** 0.5) == pytest.approx(2 ** 0.5)
