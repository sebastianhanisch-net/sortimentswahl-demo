"""Gefrorene Messtabellen (srt_tab_*.json): Aufbau, Zählungen, Querverbindungen und Stichproben-Neuberechnung einzelner Zellen.

Die vollständige Neuberechnung ist `python tools/srt_make_tables.py --check` (rund 3 Minuten, einmal je Bau und nach jeder Änderung an Instanzen oder
Verfahren); hier werden einzelne Zellen jeder Tabelle in Sekunden neu gerechnet."""

import json

import numpy as np
import pytest

import srt_constants as C
import srt_experiments as X
import srt_frozen as F
import srt_sep as S


def test_alle_vier_dateien_sind_gueltiges_json_mit_der_basis_der_konstanten():
    for name, path in F.FILES.items():
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["meta"]["basis"] == C.BASIS, name


def test_flaeche_sieben_zeilen_je_900_instanzen():
    z = F.load("flaeche")["zeilen"]
    assert sorted(z) == sorted(F.flaeche_key(f, b) for f, b in C.F_ROWS)
    for key, row in z.items():
        for rule, st in row["regeln"].items():
            assert st["n"] == len(C.F_GRID_N) * len(C.F_TIGHT) * C.F_REPS == 900, (key, rule)
        assert len(row["zellen"]) == 9
        assert 0 <= row["regeln"]["greedy"]["n_exact"] <= 900 and row["regeln"]["greedy"]["exact"] == pytest.approx(row["regeln"]["greedy"]["n_exact"] / 900)


def test_mnl_tabellen_vollstaendig():
    d = F.load("mnl")
    assert len(d["haupt"]) == len(C.M_GRID_N) * len(C.M_BETA) * len(C.M_GRID_SFAC) == 45
    assert len(d["q0"]) == len(C.M_BETA) * len(C.M_Q0_GRID) == 21
    assert sorted(d["marge"]) == [str(i) for i in range(len(C.M_MARGE))]
    for c in d["haupt"].values():
        assert c["sep"]["n"] == C.M_REPS
    for c in list(d["q0"].values()) + list(d["marge"].values()):
        assert c["sep"]["n"] == C.M_SERIES_REPS
    assert d["spitze"]["12"]["instanzen"] == 100 and d["spitze"]["20"]["instanzen"] == 50
    assert d["klassisch"]["K|None"]["instanzen"] == C.M_KLASSISCH_REPS


def test_hilfsfunktionen_finden_jede_zelle_die_die_app_abfragt():
    for n in C.M_GRID_N:
        for b in C.M_BETA:
            for s in C.M_GRID_SFAC:
                assert F.haupt_cell(n, b, s) is not None
    for b in C.M_BETA:
        for q in C.M_Q0_GRID:
            assert F.q0_cell(b, q) is not None
        for s in C.M_GRID_SFAC:
            assert F.regeln_cell(b, s) is not None
    for i in range(len(C.M_MARGE)):
        assert F.marge_cell(i) is not None
    for art in C.FEHLER_ARTEN[:4]:
        for p in C.FEHLER_STUFEN[art]:
            assert F.fehler_row(art, p) is not None, (art, p)
    for h in C.GEMISCHT_H:
        assert F.gemischt_row(h) is not None
    assert F.haupt_cell(7, "0.2-0.9", 1.75) is None      # nicht im Raster -> None, kein Fehler


def test_fehler_tabelle_beta_shift_beide_vorzeichen_und_v0_beide_richtungen():
    b14 = F.load("fehler")["b14"]
    for p in C.FEHLER_BETA_SHIFTS:
        assert f"beta_shift|{p}" in b14
    for f in C.FEHLER_V0_FAKTOREN:
        assert f"v0|{f}" in b14
    for k, st in b14.items():
        assert st["n"] == C.FEHLER_REPS and st["mean"] >= 0 and st["max"] >= st["mean"] - 1e-9


def test_stichprobe_haupt_zellen_neu_gerechnet_gleich_der_datei():
    for n, b, s in ((8, "0.2-0.9", 1.25), (12, "0.5-0.9", 1.75), (30, "0.2-0.5", 2.5)):
        neu = X._round(X.mnl_cell(C.P_MNL_HAUPT, n, s, C.M_BETA[b], 0.3, (0.3, 1.5), C.M_REPS))
        alt = F.haupt_cell(n, b, s)
        for k in ("sep", "prop", "ratio", "rec"):
            assert neu[k]["mean"] == pytest.approx(alt[k]["mean"], abs=1e-5), (n, b, s, k)
            assert neu[k]["n_exact"] == alt[k]["n_exact"]
        assert neu["del_opt"] == pytest.approx(alt["del_opt"], abs=1e-5)


def test_stichprobe_q0_und_margenreihe_neu_gerechnet():
    neu = X._round(X.mnl_cell(C.P_MNL_Q0, C.M_SERIES_N, C.M_SERIES_SFAC, C.M_BETA["0.2-0.9"], 0.9, (0.3, 1.5), C.M_SERIES_REPS))
    assert neu["sep"]["mean"] == pytest.approx(F.q0_cell("0.2-0.9", 0.9)["sep"]["mean"], abs=1e-5)
    neu = X._round(X.mnl_cell(C.P_MNL_MARGE, C.M_SERIES_N, C.M_SERIES_SFAC, (0.2, 0.9), 0.3, C.M_MARGE[0], C.M_SERIES_REPS))
    assert neu["sep"]["mean"] == pytest.approx(F.marge_cell(0)["sep"]["mean"], abs=1e-5)


def test_stichprobe_spitze_neu_gerechnet():
    neu = X.spitze_row(12, 100)
    alt = F.load("mnl")["spitze"]["12"]
    assert neu["spitze"] == alt["spitze"] and neu["instanzen"] == 100


def test_stichprobe_flaeche_zelle_neu_gerechnet():
    row = F.flaeche_row("B", "mittel")
    tuned = row["abstimmung"]
    verluste = {"prop_std": [], "ratio_std": [], "greedy": [], "greedy_einzel": []}
    for r in range(C.F_REPS):
        inst = X.sep_instance(C.P_FLAECHE_BEWERTUNG, "B", C.F_BETA["mittel"], 15, 0.5, r)
        res = S.rule_losses(inst, tuple(tuned["prop"]), tuned["ratio"])
        for k in verluste:
            verluste[k].append(res[k])
    for k, v in verluste.items():
        assert float(np.mean(v)) == pytest.approx(row["zellen"]["15|0.5"][k], abs=1e-5), k


def test_stichprobe_klassisch_kleine_fassung_ohne_gegenfaelle():
    k = X.klassisch_rows(6, 40)
    assert k["K|None"]["nicht_optimal"] == 0 and k["K|None"]["instanzen"] == 40
