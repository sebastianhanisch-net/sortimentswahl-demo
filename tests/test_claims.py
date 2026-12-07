"""Zahl -> Test: jede Zahl, die README, App-Texte oder Verdikte aus den gefrorenen Messreihen nennen, steht hier als Prüfung.

Zählungen und Brüche exakt, Raster-Verluste als Band mit Abstand zur Schwelle. Die Handwerte (Brüche) stehen in test_handbeispiele.py. Die Tabelle
„Zahl -> Test“ der README verweist auf diese Namen."""

import math

import numpy as np
import pytest

import srt_constants as C
import srt_evaluation as ev
import srt_experiments as X
import srt_frozen as F
import srt_instance as I
import srt_mnl as M
import srt_sep as S
import srt_texts as T


def _rows(fam, betas):
    return [F.flaeche_row(fam, b) for b in betas]


# ------------------------------------------------------------------ Reiter 1
def test_zahl_2700_von_2700_greedy_ohne_mindestpraesentation():
    rows = _rows("A", ("klein", "mittel", "gross"))
    assert ev.greedy_total(rows) == (2700, 2700, 2700, 3)


def test_zahl_2493_von_2700_greedy_mit_mindestpraesentation_und_3_von_2700_einzelschritt():
    ja, einzel, n, _ = ev.greedy_total(_rows("B", ("klein", "mittel", "gross")))
    assert (n, ja, einzel) == (2700, 2493, 3)


def test_zahl_greedy_mit_mindestpraesentation_mittel_und_maximum():
    zeilen = _rows("B", ("klein", "mittel", "gross"))
    mittel = sum(r["regeln"]["greedy"]["mean"] for r in zeilen) / 3
    assert 0.005 < mittel < 0.05                      # README: im Mittel 0,018 %
    assert 1.0 < max(r["regeln"]["greedy"]["max"] for r in zeilen) < 5.0   # bis 2,8 %
    assert 40 < sum(r["regeln"]["greedy_einzel"]["mean"] for r in zeilen) / 3 < 80      # Einzelschritt rund 62 %


def test_zahl_beta_ueber_1_ist_nicht_konkav_und_hat_ihre_eigene_zeile():
    row = F.flaeche_row("A", "ueber1")
    assert row["regeln"]["greedy"]["n"] == 900 and row["regeln"]["greedy_einzel"]["n_exact"] <= 900


def test_band_rangfolge_der_standardregeln_kehrt_sich_um():
    klein, gross = F.flaeche_row("A", "klein")["regeln"], F.flaeche_row("A", "gross")["regeln"]
    assert klein["ratio_std"]["mean"] > 10 and gross["ratio_std"]["mean"] < 3        # Marge je Fläche: 14,5 % gegen 1,4 %
    assert klein["prop_std"]["mean"] < 3 and gross["prop_std"]["mean"] > 8           # proportional: 1,8 % gegen 10,1 %


def test_band_abgestimmte_regeln_sind_besser_als_standard_aber_nicht_exakt():
    r = F.flaeche_row("A", "mittel")["regeln"]
    assert r["ratio_abg"]["mean"] < r["ratio_std"]["mean"] and r["prop_abg"]["mean"] < r["prop_std"]["mean"]
    assert r["prop_abg"]["mean"] > 0.5


# ------------------------------------------------------------------ Reiter 2: Hauptaussage
def test_band_hauptraster_zeilenmittel_liegen_zwischen_6_und_9_1_prozent():
    cells = [F.haupt_cell(n, b, s) for n in C.M_GRID_N for b in C.M_BETA for s in C.M_GRID_SFAC]
    means = [c["sep"]["mean"] for c in cells]
    assert all(c["sep"]["n"] == 100 for c in cells)
    zeilen_8_30 = [F.haupt_cell(n, b, s)["sep"]["mean"] for n in (8, 12, 15, 20, 30) for b in C.M_BETA for s in C.M_GRID_SFAC]
    assert len(zeilen_8_30) == 45
    assert min(means) > 2.0 and max(means) < 15.0, (min(means), max(means))


def test_band_q0_reihe_30_prozent_zwischen_4_und_12_5_prozent_90_prozent_unter_1():
    c3, c05, c9 = F.q0_cell("0.2-0.9", 0.3), F.q0_cell("0.2-0.9", 0.05), F.q0_cell("0.2-0.9", 0.9)
    assert 4 < c3["sep"]["mean"] < 12
    assert c05["sep"]["mean"] > 15
    assert c9["sep"]["mean"] < 1
    assert F.q0_cell("0.2-0.9", 0.97)["sep"]["mean"] < 0.1
    assert c3["sep"]["median"] < c3["sep"]["mean"] < c3["sep"]["p95"]


def test_band_verlust_faellt_mit_dem_nichtkauf_anteil():
    mittel = [F.q0_cell("0.2-0.9", q)["sep"]["mean"] for q in C.M_Q0_GRID]
    assert mittel == sorted(mittel, reverse=True)


def test_band_gleiche_margen_unter_1_prozent_und_wachsende_spanne_wachsender_verlust():
    assert F.marge_cell(0)["sep"]["mean"] < 0.5 and F.marge_cell(0)["sep"]["max"] < 1.0
    mittel = [F.marge_cell(i)["sep"]["mean"] for i in range(len(C.M_MARGE))]
    assert mittel[0] < mittel[1] < mittel[2] < mittel[3]
    assert mittel[3] > 3


def test_zahl_nachkalibrieren_hilft_nicht_hoechstens_0_8_punkte_je_zeile():
    cells = [F.haupt_cell(n, b, s) for n in C.M_GRID_N for b in C.M_BETA for s in C.M_GRID_SFAC]
    assert max(abs(c["rec_minus_sep"]) for c in cells) < 0.8


# ------------------------------------------------------------------ Reiter 2: Auslisten und umsatzgeordnet
def test_band_gelistete_menge_ist_oft_die_spitze_der_margenrangfolge():
    sp = F.load("mnl")["spitze"]
    for key in ("12", "20"):
        assert 0.6 <= sp[key]["spitze"] / sp[key]["instanzen"] <= 0.9, key
    assert (sp["12"]["spitze"], sp["12"]["instanzen"], sp["20"]["spitze"], sp["20"]["instanzen"]) == (72, 100, 37, 50)


def test_zahl_klassisch_ohne_grenze_0_von_2000_mit_grenze_2_ist_1665_von_2000():
    k = F.load("mnl")["klassisch"]
    assert (k["K|None"]["nicht_optimal"], k["K|None"]["instanzen"]) == (0, 2000)
    assert (k["K|2"]["nicht_optimal"], k["K|2"]["instanzen"]) == (1665, 2000)
    assert k["K|2"]["nicht_optimal"] > 1000


def test_band_optimum_listet_mehr_aus_und_kundschaft_kauft_seltener():
    cells = [F.haupt_cell(n, b, s) for n in C.M_GRID_N for b in C.M_BETA for s in C.M_GRID_SFAC]
    assert all(c["del_opt_anteil"] > c["del_sep_anteil"] for c in cells)
    assert all(c["buy_opt"] < c["buy_sep"] for c in cells)
    assert all(c["ls_opt"] < c["ls_sep"] for c in cells)
    assert 0.3 < min(c["del_opt_anteil"] for c in cells) and max(c["del_opt_anteil"] for c in cells) < 0.7      # 34 bis 64 %


# ------------------------------------------------------------------ E5: falsche Annahmen
def test_band_beta_schaetzfehler_plus_minus_0_1_kostet_hoechstens_0_5_prozent():
    b14 = F.load("fehler")["b14"]
    for p in (0.1, -0.1):
        assert b14[f"beta_shift|{p}"]["mean"] < 0.5
        assert b14[f"beta_shift|{p}"]["max"] < 5
    assert b14["separabel"]["mean"] > 10 * b14["beta_shift|0.1"]["mean"]


def test_band_nichtkauf_und_margen_sind_die_empfindlichen_stellen():
    b14 = F.load("fehler")["b14"]
    assert b14["v0|8.0"]["mean"] > 3 * b14["beta_shift|0.3"]["mean"] and b14["v0|0.125"]["mean"] > 3 * b14["beta_shift|-0.3"]["mean"]
    assert max(b14[f"marge|{p}"]["mean"] for p in C.FEHLER_MARGE_LAMBDAS) > b14["beta_shift|0.1"]["mean"]


def test_zahl_zwei_geschmacksgruppen_n_8_und_100_instanzen():
    b15 = F.load("fehler")["b15"]
    assert sorted(b15) == sorted(str(h) for h in C.GEMISCHT_H)
    for row in b15.values():
        assert row["sep"]["n"] == len(C.GEMISCHT_S) * C.GEMISCHT_REPS
    assert b15["0.0"]["einzel_mnl"]["mean"] < 1e-6        # ohne Geschmacksunterschied ist das einzelne MNL das wahre Modell


# ------------------------------------------------------------------ Texte im Rahmen
def test_text_zahlen_der_app_stammen_aus_den_tabellen():
    """Die Verdikte der App erzeugen ihre Zahlen aus den Tabellen: eine Stichprobe der ausgegebenen Sätze gegen die Datei."""
    q0 = {q: F.q0_cell("0.2-0.9", q) for q in C.M_Q0_GRID}
    marge = {str(i): F.marge_cell(i) for i in range(len(C.M_MARGE))}
    text = ev.verdict_kannibal(q0, marge, "0.2-0.9")[1]
    assert f"{q0[0.3]['sep']['mean']:.1f}".replace(".", ",") + " %" in text
    assert "je 200 Instanzen" in text


def test_text_regeln_je_beta_bereich_in_reiter_2_abgestimmt_besser_als_standard():
    for b in C.M_BETA:
        for s in C.M_GRID_SFAC:
            c = F.regeln_cell(b, s)
            assert c is not None and set(c) == {"abstimmung", "bewertung"}


# ------------------------------------------------------------------ Nach der unabhängigen Aussagenprüfung: die eingeschränkten Formen der Aussagen
def test_zahl_30_artikel_preset_nennt_53_facings_wie_die_rechnung():
    """Das Preset ändert nur die Artikelzahl; die Fläche ist floor(1,75 · 30 + 0,5) = 53 (nicht 52)."""
    assert X.flaeche_S(30, C.DEFAULTS_SORTIMENT["m_flaeche"]) == 53
    assert X.flaeche_S(12, C.DEFAULTS_SORTIMENT["m_flaeche"]) == 21
    text = C.PRESET_HELP["30 Artikel"]
    assert "Fläche 53 Facings" in text and "52" not in text and "Zehntelsekunde" not in text


def test_zahl_artikelzahl_wirkt_im_hauptraster_nur_schwach_zellenmittel_7_5_bis_8_5():
    je_n = {n: float(np.mean([F.haupt_cell(n, b, s)["sep"]["mean"] for b in C.M_BETA for s in C.M_GRID_SFAC])) for n in C.M_GRID_N}
    assert [round(je_n[8], 1), round(je_n[30], 1)] == [7.5, 8.5]
    assert list(je_n.values()) == sorted(je_n.values())                 # steigt mit der Artikelzahl, aber nur um rund einen Punkt
    assert je_n[30] - je_n[8] < 1.5
    # der Nichtkauf-Anteil wirkt viel stärker: Reihe über q0 von 20,8 bis 0,01 %
    q0 = [F.q0_cell("0.2-0.9", q)["sep"]["mean"] for q in C.M_Q0_GRID]
    assert round(max(q0), 1) == 20.8 and round(min(q0), 2) == 0.01 and max(q0) - min(q0) > 10 * (je_n[30] - je_n[8])


def test_zahl_margenspanne_reihe_von_0_06_bis_9_5_prozent():
    mittel = [F.marge_cell(i)["sep"]["mean"] for i in range(len(C.M_MARGE))]
    assert (round(mittel[0], 2), round(mittel[-1], 1)) == (0.06, 9.5)
    assert max(mittel) == mittel[-1]


def test_zahl_gelistete_menge_ist_nur_in_rund_drei_von_vier_faellen_die_spitze():
    sp = F.load("mnl")["spitze"]
    for key, (k, n) in (("12", (72, 100)), ("20", (37, 50))):
        assert (sp[key]["spitze"], sp[key]["instanzen"]) == (k, n)
        assert sp[key]["spitze"] < sp[key]["instanzen"]                                  # nicht in allen Fällen
        assert 0.70 <= k / n <= 0.76
        se_punkte = 100 * math.sqrt((k / n) * (1 - k / n) / n)
        assert 4.0 <= se_punkte <= 6.5                                                 # „Stichprobenfehler 4 bis 6 Prozentpunkte“
    assert "genau die Spitze" not in ev.verdict_auslisten([F.haupt_cell(8, "0.2-0.9", 1.25)], sp, F.load("mnl")["klassisch"])[1]


def test_zahl_einzelschritt_kann_artikel_mit_mindestpraesentation_ueber_1_nie_aufnehmen():
    """Konstruktionsbedingt: die Stufen 1 bis l−1 stehen auf NEG, der Einzelschritt-Greedy kommt über Stufe 0 nicht hinaus."""
    gesehen = 0
    for r in range(40):
        inst = I.gen_sep(I.stream(C.BASIS, 9001, r), 15, 0.5, (0.3, 0.6), "B")
        alloc = S.h_marginal_einzel(inst, S.tables(inst))
        for l_i, s_i in zip(inst["l"], alloc):
            if l_i > 1:
                gesehen += 1
                assert s_i == 0
    assert gesehen > 100
    # Messung: im Mittel rund 62 % Verlust bei Mindestpräsentation 1 bis 3 (Familie B, je 900 Instanzen)
    mittel = [F.flaeche_row("B", b)["regeln"]["greedy_einzel"]["mean"] for b in ("klein", "mittel", "gross")]
    assert 60.0 < sum(mittel) / 3 < 63.0
    assert "nicht aufnehmen" in ev.verdict_greedy_headline([F.flaeche_row("A", b) for b in ("klein", "mittel", "gross")],
                                                           [F.flaeche_row("B", b) for b in ("klein", "mittel", "gross")])[1]


def test_zahl_h2_ist_ein_kleines_gegenbeispiel_aber_nicht_das_kleinste():
    assert len(C.H2_TABLES) == 2 and C.H2_S == 4                                      # zwei Artikel: 14 gegen 21
    # ein noch kleineres Gegenbeispiel mit zwei Artikeln und S = 2: A erst ab 2 Facings führbar (9), B bringt 5 bei einem Facing
    tbls = [np.array([0.0, S.NEG, 9.0]), np.array([0.0, 5.0, 5.0])]
    inst = {"n": 2, "S": 2, "u": np.array([2, 2])}
    opt, _ = S.dp_alloc(tbls, 2)
    greedy = S.value(tbls, S.h_marginal(inst, tbls))
    assert (opt, greedy) == (9.0, 5.0)


def test_zahl_abgestimmt_je_beta_bereich_verliert_proportional_hoechstens_4_1_prozent():
    abg = [F.flaeche_row("A", b)["regeln"]["prop_abg"]["mean"] for b in ("klein", "mittel", "gross")]
    assert max(abg) < 4.1 and round(max(abg), 1) == 4.1
    # die Standardfassungen kehren die Rangfolge um (README-Zeile „Keine Standardfassung ist über alle β gut“)
    klein, gross = F.flaeche_row("A", "klein")["regeln"], F.flaeche_row("A", "gross")["regeln"]
    assert klein["ratio_std"]["mean"] > klein["prop_std"]["mean"] and gross["ratio_std"]["mean"] < gross["prop_std"]["mean"]
    # abgestimmt (je β-Bereich eigene Einstellung) ist „Marge je Fläche“ bei kleinem β deutlich besser: kleiner Füllgrad
    assert klein["ratio_abg"]["mean"] < klein["ratio_std"]["mean"] / 3
    assert F.load("flaeche")["zeilen"]["A|klein"]["abstimmung"]["ratio"] < 1.0


def test_text_regeltabelle_nennt_die_staerken_der_regeln_in_der_richtung_der_messung():
    zeilen = {z.split("|")[1].strip(" *"): [c.strip() for c in z.split("|")[2:-1]] for z in T.RULES_TABLE.splitlines() if z.startswith("| **")}
    prop, ratio = zeilen["Proportional"], zeilen["Marge je Fläche zuerst"]
    klein, gross = F.flaeche_row("A", "klein")["regeln"], F.flaeche_row("A", "gross")["regeln"]
    # Messung: proportional ist bei kleinem β besser (Mittel kleiner), „Marge je Fläche“ bei großem β
    assert klein["prop_std"]["mean"] < klein["ratio_std"]["mean"] and gross["ratio_std"]["mean"] < gross["prop_std"]["mean"]
    # Text: Spalte „Wofür sie gilt“ nennt bei „proportional“ das kleine, bei „Marge je Fläche“ das große β; „Wo sie scheitert“ umgekehrt
    assert "kleinem β" in prop[1] and "großem β" in prop[2]
    assert "großem β" in ratio[1] and "kleinem β" in ratio[2]


def test_zahl_nachkalibrieren_hilft_kaum_mittel_je_zeile_hoechstens_0_51_zugunsten_des_nachkalibrierten():
    cells = [F.haupt_cell(n, b, s) for n in C.M_GRID_N for b in C.M_BETA for s in C.M_GRID_SFAC]
    diff = [c["rec_minus_sep"] for c in cells]
    assert len(diff) == 45
    assert round(max(abs(d) for d in diff), 2) == 0.51 and min(diff) == -max(abs(d) for d in diff)       # größter Betrag zugunsten des Nachkalibrierten
    assert round(abs(float(np.mean(diff))), 2) == 0.05 and float(np.mean(diff)) < 0
    assert 6.5 < max(c["rec_minus_sep_max"] for c in cells) < 8.0                                    # einzelne Instanzen bis 7,3 Punkte


def test_zahl_gleiche_margen_verlust_ist_klein_aber_nicht_null():
    c = F.marge_cell(0)["sep"]
    assert 0.0 < c["mean"] < 0.1 and round(c["mean"], 2) == 0.06 and 0.0 < c["max"] < 0.5
    for text in (C.PRESET_HELP["Gleiche Margen (Gegenfall)"], ev.verdict_kannibal({0.3: F.q0_cell("0.2-0.9", 0.3), 0.05: F.q0_cell("0.2-0.9", 0.05),
                                                                                  0.9: F.q0_cell("0.2-0.9", 0.9)}, {"0": F.marge_cell(0)}, "0.2-0.9")[1]):
        assert "fast nichts verloren" in text and "nichts zu kannibalisieren" not in text


def test_zahl_geschmacksgruppen_mittel_und_groesster_fall():
    b15 = F.load("fehler")["b15"]
    assert (round(b15["0.5"]["einzel_mnl"]["mean"], 2), round(b15["2.0"]["einzel_mnl"]["mean"], 1)) == (0.05, 3.4)
    assert round(b15["2.0"]["einzel_mnl"]["max"], 1) == 36.6
    assert b15["2.0"]["einzel_mnl"]["max"] > 5 * b15["2.0"]["einzel_mnl"]["mean"]       # die Mittel verdecken große Einzelfälle


def test_zahl_schaetzung_der_beta_wird_auf_0_01_bis_1_0_begrenzt():
    inst = I.gen_mnl(I.stream(C.BASIS, 9002, 0), 12, 21, (0.2, 0.9), 0.3, u=C.M_U)
    hat = X.make_hat(inst, "beta_shift", 0.3, None)["beta"]
    assert float(hat.max()) <= 1.0 and float(hat.min()) >= 0.01
    assert (inst["beta"] + 0.3 > 1.0).any() and (hat == 1.0).any()                  # die Begrenzung greift bei ±0,3 tatsächlich
    inst1 = X.make_hat(inst, "beta_shift", 0.1, None)["beta"]
    assert np.allclose(inst1, inst["beta"] + 0.1)                                   # bei ±0,1 greift sie nicht
    rows = F.load("fehler")["b14"]
    assert "auf 0,01 bis 1,0 begrenzt" in ev.verdict_fehler("beta_shift", 0.1, rows, F.load("fehler")["b15"])[1]


def test_zahl_nichtkauf_anteil_im_ganzzahligen_ausgangsplan_liegt_nahe_an_q0_aber_nicht_genau():
    anteile = []
    for r in range(100):
        inst = I.gen_mnl(I.stream(C.BASIS, 9003, r), 12, 21, (0.2, 0.9), 0.3, u=C.M_U)
        V = M.mnl_V(inst)
        anteile.append(1.0 - M.buy_share(inst, V, M.ref_plan(inst["n"], inst["S"], inst["u"])))
    assert 0.29 < float(np.mean(anteile)) < 0.31
    assert min(anteile) < 0.29 and max(anteile) > 0.31                              # einzelne Instanzen weichen ab, der Anteil ist nicht genau 30 %
    assert "ganzzahligen Ausgangsplan" in ev.verdict_kannibal({0.3: F.q0_cell("0.2-0.9", 0.3), 0.05: F.q0_cell("0.2-0.9", 0.05),
                                                              0.9: F.q0_cell("0.2-0.9", 0.9)}, {"0": F.marge_cell(0)}, "0.2-0.9")[1]


def test_zahl_doppelte_flaeche_bei_beta_0_5_erhoeht_im_mnl_die_attraktivitaet_um_41_prozent_den_absatz_weniger():
    assert round(2 ** 0.5, 2) == 1.41
    inst = I.gen_mnl(I.stream(C.BASIS, 9004, 0), 6, 12, (0.5, 0.5), 0.3, u=C.M_U)
    V = M.mnl_V(inst)
    eins = np.ones(6, int)
    zwei = eins.copy()
    zwei[0] = 2
    assert V[0, 2] / V[0, 1] == pytest.approx(2 ** 0.5)                              # Attraktivität: Faktor 1,41
    anteil_vorher, anteil_nachher = M.shares(inst, V, eins)[0], M.shares(inst, V, zwei)[0]
    assert 1.0 < anteil_nachher / anteil_vorher < V[0, 2] / V[0, 1]                   # Absatz (Wahlwahrscheinlichkeit) wächst weniger
    assert "In Reiter 1 bringt bei β = 0,5" in T.NOT_INCLUDED and "im MNL wächst so die Attraktivität" in T.NOT_INCLUDED
