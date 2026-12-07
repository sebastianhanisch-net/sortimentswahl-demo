"""Einstellungen, Live-Rechnungen und Verdikte (reine Funktionen `verdict_*` -> (Art, Text), Art = Streamlit-Methode info/success/warning).

Alle Zahlen in den Verdikten stammen aus den gefrorenen Messtabellen (srt_tab_*.json, Instanzzahl und Raster stehen im Text) oder aus der
gerade gerechneten Instanz bzw. Live-Stichprobe. Alle Daten sind erfunden (Modellannahmen einer erfundenen Filiale), keine Handelsdaten."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

import srt_constants as C
import srt_experiments as X
import srt_instance as I
import srt_mnl as M
import srt_sep as S
from srt_frozen import fmt


# ------------------------------------------------------------------ Einstellungen
@dataclass(frozen=True)
class FSettings:
    """Reiter 1: Fläche zuteilen."""
    quelle: str = "zufall"
    beta: str = "mittel"
    mindest: bool = False
    n: int = C.F_DEFAULT_N
    tight: float = 0.5
    greedy: str = "sprung"
    seed: int = C.DEFAULT_SEED

    @property
    def family(self) -> str:
        return "B" if self.mindest else "A"


@dataclass(frozen=True)
class MSettings:
    """Reiter 2: Sortiment und Kannibalisierung."""
    quelle: str = "zufall"
    n: int = C.M_DEFAULT_N
    flaeche: float = 1.75
    beta: str = "0.2-0.9"
    q0: float = C.M_DEFAULT_Q0
    marge: int = 4
    fehler_art: str = "beta_shift"
    fehler_stufe: int = 1
    seed: int = C.DEFAULT_SEED


# ------------------------------------------------------------------ Reiter 1: Live-Rechnung
def _prep(tables: dict) -> list[np.ndarray]:
    return [np.array([S.NEG if x is None else float(x) for x in t]) for t in tables.values()]


def hand_flaeche(which: str) -> dict:
    """Handbeispiel H1 oder H2 (Zahlen von Hand nachrechenbar): Optimum, Marginal-Greedy in beiden Fassungen und die zwei Faustregeln von Hand."""
    tables = C.H1_TABLES if which == "h1" else C.H2_TABLES
    S_ = C.H1_S if which == "h1" else C.H2_S
    names = list(tables)
    tb = _prep(tables)
    inst = {"n": len(tb), "S": S_, "u": np.array([len(t) - 1 for t in tb])}
    opt, al_opt = S.dp_alloc(tb, S_)
    out = {"names": names, "tables": tables, "S": S_, "opt": opt, "alloc": {"Optimum": al_opt}, "value": {"Optimum": opt}}
    for key, al in (("Marginal-Greedy mit Sprüngen", S.h_marginal(inst, tb)), ("Marginal-Greedy, Einzelschritt", S.h_marginal_einzel(inst, tb))):
        out["alloc"][key] = al
        out["value"][key] = S.value(tb, al)
    if all(t[1] is not None for t in tables.values()):
        w = np.array([float(t[1]) for t in tables.values()])
        al_prop = S.repair(len(tb), S_, np.ones(len(tb), int), inst["u"], S_ * w / w.sum())
        order = np.argsort(-w, kind="stable")
        al_ratio = np.zeros(len(tb), int)
        free = S_
        for i in order:
            take = min(int(inst["u"][i]), free)
            al_ratio[i] = take
            free -= take
        out["alloc"]["proportional zum Gewinn bei einem Facing"] = al_prop
        out["alloc"]["Marge je Fläche zuerst"] = al_ratio
        for key in ("proportional zum Gewinn bei einem Facing", "Marge je Fläche zuerst"):
            out["value"][key] = S.value(tb, out["alloc"][key])
    out["loss"] = {k: 100.0 * (1.0 - v / opt) for k, v in out["value"].items()}
    return out


def analyse_flaeche(fs: FSettings) -> dict:
    """Eine Zufallsinstanz des Reiters 1 mit allen Regeln (Standard und abgestimmt, Einstellung aus der gefrorenen Tabelle) und dem exakten Optimum."""
    from srt_frozen import flaeche_row
    beta_rng = C.F_BETA[fs.beta]
    inst = X.live_sep_instance(fs.family, beta_rng, fs.n, fs.tight, fs.seed)
    row = flaeche_row(fs.family, fs.beta)
    tuned = row["abstimmung"] if row else {"prop": list(S.PROP_STANDARD), "ratio": S.RATIO_STANDARD}
    res = S.rule_losses(inst, (tuned["prop"][0], tuned["prop"][1]), tuned["ratio"])
    tb = S.tables(inst)
    return {"inst": inst, "tuned": tuned, "res": res, "tables": tb, "has_tuned": row is not None}


FLAECHE_RULE_LABEL = {
    "optimum": "Exaktes Optimum (DP)",
    "prop_std": "Proportional (Standard)",
    "prop_abg": "Proportional (abgestimmt)",
    "ratio_std": "Marge je Fläche zuerst (Standard)",
    "ratio_abg": "Marge je Fläche zuerst (abgestimmt)",
    "greedy": "Marginal-Greedy mit Sprüngen",
    "greedy_einzel": "Marginal-Greedy, Einzelschritt",
}


def sample_flaeche(fs: FSettings, count: int = C.F_LIVE_SAMPLE) -> dict:
    """Live-Stichprobe: `count` Instanzen mit den Einstellungen der Seitenleiste (eigener Zufallsstrom), Verluste je Regel."""
    from srt_frozen import flaeche_row
    row = flaeche_row(fs.family, fs.beta)
    tuned = row["abstimmung"] if row else {"prop": list(S.PROP_STANDARD), "ratio": S.RATIO_STANDARD}
    beta_rng = C.F_BETA[fs.beta]
    out = {k: [] for k in FLAECHE_RULE_LABEL if k != "optimum"}
    for r in range(count):
        rng = I.stream(C.BASIS, C.P_LIVE_STICHPROBE, 1, fs.seed, 0 if fs.family == "A" else 1, X.beta_code(beta_rng), fs.n, int(round(fs.tight * 10)), r)
        inst = I.gen_sep(rng, fs.n, fs.tight, beta_rng, fs.family)
        res = S.rule_losses(inst, (tuned["prop"][0], tuned["prop"][1]), tuned["ratio"])
        for k in out:
            out[k].append(res[k])
    return out


# ------------------------------------------------------------------ Reiter 2: Live-Rechnung
def hand_sortiment() -> tuple[dict, np.ndarray]:
    """Handbeispiel H3: drei Artikel, drei Facings, höchstens zwei je Artikel, Nichtkauf-Gewicht 3."""
    inst = {"m": np.array(C.H3_M, float), "v0": float(C.H3_V0), "S": C.H3_S, "n": 3, "u": C.H3_U}
    V = np.array(C.H3_V, float)
    return inst, V


def mnl_settings_instance(ms: MSettings) -> dict:
    return X.live_mnl_instance(ms.n, ms.flaeche, C.M_BETA[ms.beta], ms.q0, C.M_MARGE[ms.marge], ms.seed)


def analyse_sortiment(ms: MSettings) -> dict:
    """Eine Instanz des Reiters 2 mit allen Plänen (exaktes Optimum, Ausgangsplan, separabel, nachkalibriert, Standardregeln)."""
    if ms.quelle == "h3":
        inst, V = hand_sortiment()
    else:
        inst = mnl_settings_instance(ms)
        V = M.mnl_V(inst)
    a = M.analyse_plans(inst, V)
    a.update({"inst": inst, "V": V, "path": M.dinkelbach_path(inst, V)})
    return a


def sample_sortiment(ms: MSettings, count: int = C.M_LIVE_SAMPLE) -> dict:
    """Live-Stichprobe: `count` Instanzen mit den Einstellungen der Seitenleiste; Verluste je Regel und Kennzahlen."""
    evals = []
    beta_rng, marge = C.M_BETA[ms.beta], C.M_MARGE[ms.marge]
    for r in range(count):
        rng = I.stream(C.BASIS, C.P_LIVE_STICHPROBE, 2, ms.seed, ms.n, int(round(ms.flaeche * 100)), X.beta_code(beta_rng),
                       int(round(ms.q0 * 100)), int(round(marge[0] * 10)), int(round(marge[1] * 10)), r)
        inst = I.gen_mnl(rng, ms.n, X.flaeche_S(ms.n, ms.flaeche), beta_rng, ms.q0, u=C.M_U, m_rng=marge)
        evals.append(X.eval_mnl(inst))
    return {"evals": evals, "agg": X.aggregate_mnl(evals)}


def error_param(ms: MSettings) -> float:
    return C.FEHLER_STUFEN[ms.fehler_art][ms.fehler_stufe - 1]


def live_error_example(ms: MSettings) -> dict:
    """E5 live: Planen mit falschen Annahmen auf der Instanz der Seitenleiste, bewertet unter der wahren Welt. Geschmacksgruppen nur mit 8 Artikeln (Aufzählung)."""
    art, par = ms.fehler_art, error_param(ms)
    if art == "geschmack":
        rng = I.stream(C.BASIS, C.P_LIVE_INSTANZ, 3, ms.seed, int(round(par * 10)))
        S_ = min(max(X.flaeche_S(C.GEMISCHT_N, ms.flaeche), 1), C.GEMISCHT_N * C.M_U)
        inst = I.gen_mnl(rng, C.GEMISCHT_N, S_, C.M_BETA[ms.beta], ms.q0, u=C.M_U, m_rng=C.M_MARGE[ms.marge])
        Vg = X.mixed_world(inst, par, rng)
        res = X.mixed_losses(inst, Vg)
        return {"art": art, "par": par, "n": inst["n"], "S": inst["S"], "loss": res["einzel_mnl"], "sep": res["sep"], "del_true": res["del_true"], "del_fit": res["del_fit"]}
    inst = mnl_settings_instance(ms)
    V = M.mnl_V(inst)
    best, _, _ = M.mnl_exact(inst, V)
    ref = M.ref_plan(inst["n"], inst["S"], C.M_U)
    sep, _, _ = M.separable_plan(inst, V, ref)
    hat_rng = I.stream(C.BASIS, C.P_LIVE_INSTANZ, 4, ms.seed, int(round(abs(par) * 1000)))
    loss = X.loss_with_error(inst, art, par, hat_rng)
    return {"art": art, "par": par, "n": inst["n"], "S": inst["S"], "loss": loss, "sep": M.loss_pct(inst, V, sep, best)}


# ------------------------------------------------------------------ Vergleichstext mit Intervall
def compare_sentence(name_a: str, a, name_b: str, b) -> str:
    """„A verliert mehr/weniger als B“ nur, wenn das 95-%-Intervall der gepaarten Differenz die Null ausschließt."""
    mean, lo, hi = X.paired_ci(a, b)
    if lo > 0:
        verb = f"verliert mehr als {name_b}"
    elif hi < 0:
        verb = f"verliert weniger als {name_b}"
    else:
        verb = f"unterscheidet sich von {name_b} in dieser Stichprobe nicht außerhalb der Streuung"
    return f"{name_a} {verb} (Differenz im Mittel {fmt(mean, 2)} Prozentpunkte, 95-%-Intervall {fmt(lo, 2)} bis {fmt(hi, 2)}, {len(a)} Instanzen)"


# ------------------------------------------------------------------ Verdikte Reiter 1
def _row_head(row: dict, fam: str, beta_key: str) -> str:
    lo, hi = C.F_BETA[beta_key]
    fam_text = "ohne Mindestpräsentation (Familie A)" if fam == "A" else "mit Mindestpräsentation 1 bis 3 (Familie B)"
    return (f"{fam_text}, β {fmt(lo)} bis {fmt(hi)}, 8, 15 und 30 Artikel, Fläche 30, 50 und 70 % der möglichen Facings, "
            f"{row['regeln']['prop_std']['n']} Instanzen")


def verdict_flaeche_regeln(row: dict | None, fam: str, beta_key: str) -> tuple[str, str]:
    """E1: Verlust der Faustregeln gegen das exakte Optimum, Standard- und abgestimmte Fassung nebeneinander."""
    if row is None:
        return "info", "Für diese Kombination liegt keine gefrorene Messreihe vor; die Live-Stichprobe unten zeigt die Verluste."
    r = row["regeln"]
    text = (f"„Marge je Fläche zuerst“ verliert im Mittel {fmt(r['ratio_std']['mean'])} % des exakten Optimums (abgestimmt {fmt(r['ratio_abg']['mean'])} %), "
            f"„proportional“ {fmt(r['prop_std']['mean'])} % (abgestimmt {fmt(r['prop_abg']['mean'])} %). "
            f"Gemessen für {_row_head(row, fam, beta_key)}; Abstimmung und Bewertung auf getrennten Zufalls-Seeds.")
    return "info", text


def verdict_flaeche_rangfolge(klein: dict | None, gross: dict | None) -> tuple[str, str]:
    """E1: Wechselt die Rangfolge der Standardregeln mit der Krümmung? Familie A, kleine gegen große Krümmung."""
    if klein is None or gross is None:
        return "info", "Die Messreihen für kleine und große Krümmung fehlen."
    rk, pk = klein["regeln"]["ratio_std"]["mean"], klein["regeln"]["prop_std"]["mean"]
    rg, pg = gross["regeln"]["ratio_std"]["mean"], gross["regeln"]["prop_std"]["mean"]
    n = klein["regeln"]["ratio_std"]["n"]
    if rk > pk and rg < pg:
        kern = "Keine Standardregel ist über alle β gut: die Rangfolge kehrt sich um."
    elif rk < pk and rg > pg:
        kern = "Keine Standardregel ist über alle β gut: die Rangfolge kehrt sich um (andersherum als erwartet)."
    else:
        kern = "Die Rangfolge der beiden Standardregeln wechselt zwischen kleiner und großer Krümmung nicht."
    return "info", (f"{kern} „Marge je Fläche zuerst“ verliert bei kleiner Krümmung (β 0,1 bis 0,3) {fmt(rk)} %, bei großer (β 0,6 bis 1,0) {fmt(rg)} %; "
                    f"„proportional“ bei kleiner {fmt(pk)} %, bei großer {fmt(pg)} %. Familie A (ohne Mindestpräsentation), je {n} Instanzen, Standardeinstellungen der Regeln.")


def verdict_greedy(row: dict | None, fam: str, beta_key: str, version: str) -> tuple[str, str]:
    """E2: Wie oft ist der Marginal-Greedy exakt? Zählung, Mittel, größter Verlust."""
    if row is None:
        return "info", "Für diese Kombination liegt keine gefrorene Messreihe vor."
    key = "greedy" if version == "sprung" else "greedy_einzel"
    g = row["regeln"][key]
    name = C.F_GREEDY_LABEL[version]
    zahl = f"in {g['n_exact']} von {g['n']} Instanzen exakt"
    kind = "success" if g["n_exact"] == g["n"] else "info"
    text = (f"Marginal-Greedy {name}: {zahl}, im Mittel {fmt(g['mean'], 3)} % entfernt, größter Verlust {fmt(g['max'], 1)} %, "
            f"über 1 % in {fmt(100 * g['gt1'])} % der Instanzen. Gemessen für {_row_head(row, fam, beta_key)}.")
    if g["n_exact"] < g["n"] and fam == "B":
        text += " Mit Mindestpräsentation ist der Greedy nicht beweisbar exakt; das Handbeispiel H2 zeigt einen Fall mit 33,3 % Verlust."
    if fam == "A" and C.F_BETA[beta_key][1] > 1.0:
        text += " Bei β über 1 sind die Kurven nicht konkav; die Exaktheit des Einzelschritt-Greedy ist dann nicht mehr gesichert."
    return kind, text


def greedy_total(rows: list[dict | None]) -> tuple[int, int, int, int]:
    """Zählung über Zeilen: (exakt mit Sprüngen, exakt Einzelschritt, Instanzen je Fassung, Zeilen)."""
    rows = [r for r in rows if r]
    return (sum(r["regeln"]["greedy"]["n_exact"] for r in rows), sum(r["regeln"]["greedy_einzel"]["n_exact"] for r in rows),
            sum(r["regeln"]["greedy"]["n"] for r in rows), len(rows))


def verdict_greedy_headline(rows_a: list[dict | None], row_b: list[dict | None]) -> tuple[str, str]:
    """E2: die zwei Zählungen der Überschrift (Familie A mit β bis 1,0; Familie B)."""
    ja, ea, na, _ = greedy_total(rows_a)
    jb, eb, nb, _ = greedy_total(row_b)
    if not na or not nb:
        return "info", "Die gefrorenen Messreihen fehlen."
    ba = [r for r in row_b if r]
    mean_b = float(np.mean([r["regeln"]["greedy"]["mean"] for r in ba]))
    max_b = max(r["regeln"]["greedy"]["max"] for r in ba)
    mean_e = float(np.mean([r["regeln"]["greedy_einzel"]["mean"] for r in ba]))
    return "success", (f"Ohne Mindestpräsentation und bei konkaven Kurven (β bis 1,0) war der Marginal-Greedy in {ja} von {na} Instanzen exakt "
                       f"(Einzelschritt-Fassung: {ea} von {na}); das ist Lehrbuchstoff (konkave, separable Zielfunktion), die Demo zählt es nach. "
                       f"Mit Mindestpräsentation war er mit Sprüngen in {jb} von {nb} Instanzen exakt, im Mittel {fmt(mean_b, 3)} % entfernt, in einzelnen Instanzen bis {fmt(max_b)} %; "
                       f"die Einzelschritt-Fassung kann Artikel mit Mindestpräsentation über 1 nicht aufnehmen (im Mittel {fmt(mean_e)} % Verlust bei Mindestpräsentation 1 bis 3, {eb} von {nb} exakt). "
                       f"Je {na // 3} Instanzen und β-Bereich, Familie A bzw. B, 8/15/30 Artikel, Fläche 30/50/70 %.")


# ------------------------------------------------------------------ Verdikte Reiter 2
def verdict_kannibal(q0_cells: dict, marge_cells: dict, beta_key: str) -> tuple[str, str]:
    """E3 (Hauptaussage): Verlust der Planung, die Ausweichkäufe übersieht, über Nichtkauf-Anteil und Margenspanne.

    q0_cells: {q0: Zelle} für den β-Bereich; marge_cells: {Index: Zelle} (β 0,2 bis 0,9)."""
    if not q0_cells or not marge_cells:
        return "info", "Die gefrorenen Messreihen fehlen."
    lo, hi = C.M_BETA[beta_key]
    c3, c05, c9 = q0_cells[0.3], q0_cells[0.05], q0_cells[0.9]
    eq = marge_cells["0"]
    n = c3["sep"]["n"]
    return "info", (
        f"Bei 30 % Nichtkauf (im Gleichverteilungsplan mit reellen Facings; im ganzzahligen Ausgangsplan im Mittel nahe daran) verliert der Plan, der jeden Artikel einzeln gegen den Ausgangsplan bewertet und so Ausweichkäufe übersieht, "
        f"im Mittel {fmt(c3['sep']['mean'])} % des erreichbaren Deckungsbeitrags je Besuch "
        f"(Median {fmt(c3['sep']['median'])} %, 95-%-Quantil {fmt(c3['sep']['p95'])} %); bei 5 % Nichtkauf {fmt(c05['sep']['mean'])} %, bei 90 % {fmt(c9['sep']['mean'], 2)} %. "
        f"Bei gleichen Margen sind es {fmt(eq['sep']['mean'], 2)} %: dann geht durch Ausweichkäufe fast nichts verloren. "
        f"Gemessen im MNL mit erfundenen Parametern für 12 Artikel, Fläche 21 Facings, β {fmt(lo)} bis {fmt(hi)}, Margen 0,3 bis 1,5 (Reihe über Nichtkauf) bzw. β 0,2 bis 0,9 (Reihe über Margen), je {n} Instanzen.")


def verdict_haupt_bereich(cells: list[dict]) -> tuple[str, str]:
    """E3: Spanne der Zeilenmittel im Hauptraster (30 % Nichtkauf), und was das Raster nicht aussagt."""
    means = [c["sep"]["mean"] for c in cells]
    lo, hi = min(means), max(means)
    n = cells[0]["sep"]["n"]
    return "info", (f"Im Hauptraster (30 % Nichtkauf, 8 bis 30 Artikel, drei Flächen, drei β-Bereiche, je {n} Instanzen je Zeile) liegen die Zeilenmittel zwischen {fmt(lo)} und {fmt(hi)} %. "
                    f"Die Zeilenmittel streuen auch durch die Stichprobe (Standardfehler je Zeile {fmt(min(c['sep']['se'] for c in cells), 1)} bis {fmt(max(c['sep']['se'] for c in cells), 1)} Prozentpunkte); "
                    f"die Spanne ist daher breiter als die wahre.")


def verdict_auslisten(cells: list[dict], spitze: dict, klassisch: dict) -> tuple[str, str]:
    """E4: Wie viele Artikel listet das Optimum aus, was hat die Kundschaft davon, ist das Optimum die Spitze der Margenrangfolge?"""
    do = [c["del_opt_anteil"] for c in cells]
    ds = [c["del_sep_anteil"] for c in cells]
    bo = [c["buy_opt"] for c in cells]
    bs = [c["buy_sep"] for c in cells]
    s12, s20 = spitze["12"], spitze["20"]
    k0, k2 = klassisch["K|None"], klassisch["K|2"]
    return "info", (
        f"Das Optimum listet {fmt(100 * min(do), 0)} bis {fmt(100 * max(do), 0)} % der Artikel aus, der Plan, der Ausweichkäufe übersieht, {fmt(100 * min(ds), 0)} bis {fmt(100 * max(ds), 0)} % "
        f"(30 % Nichtkauf, 8 bis 30 Artikel, drei Flächen, drei β-Bereiche, je {cells[0]['sep']['n']} Instanzen je Zeile). "
        f"Die Kundschaft kauft im Optimum seltener (Kaufanteil {fmt(min(bo), 2)} bis {fmt(max(bo), 2)} gegen {fmt(min(bs), 2)} bis {fmt(max(bs), 2)}) und hat einen kleineren Modellnutzen (Log-Summe); "
        f"das ist ein Beispiel im Modell, kein Messbefund über Kundschaft. "
        f"Die gelistete Menge des Optimums ist in {s12['spitze']} von {s12['instanzen']} Instanzen (12 Artikel) bzw. {s20['spitze']} von {s20['instanzen']} (20 Artikel) die Spitze der Margenrangfolge (bei 30 % Nichtkauf, Fläche 1,75 je Artikel, Margen unabhängig von der Attraktivität gezogen; also in rund drei von vier Fällen, nicht in allen). "
        f"„Umsatzgeordnet“ gilt im klassischen Sortiment (Artikel ja oder nein, MNL) ohne Grenze: {k0['nicht_optimal']} von {k0['instanzen']} Gegenfällen bei 12 Artikeln; mit Obergrenze von 2 Artikeln war die beste umsatzgeordnete Menge in {k2['nicht_optimal']} von {k2['instanzen']} Instanzen nicht optimal "
        f"(Nichtkauf-Gewicht 0,3 mal Summe der Attraktivitäten, Marge und Attraktivität unabhängig gezogen; bei anderer Kopplung ändert sich die Zahl).")


def verdict_fehler(art: str, par: float, rows: dict, b15: dict) -> tuple[str, str]:
    """E5: Was kostet eine falsche Annahme? Gemessen für die gewählte Art und Größe."""
    sep = rows.get("separabel")    # bei Geschmacksgruppen nicht gebraucht (dort steht der Vergleich in b15)
    if art == "beta_shift":
        a, b = rows[f"beta_shift|{par}"], rows[f"beta_shift|{-par}"]
        text = (f"Planen mit um {fmt(par, 1)} zu großen bzw. zu kleinen β (alle β gleich verschoben, geschätzte β auf 0,01 bis 1,0 begrenzt) kostet im Mittel {fmt(a['mean'], 2)} % bzw. {fmt(b['mean'], 2)} % des wahren Optimums "
                f"(größter Fall {fmt(max(a['max'], b['max']))} %).")
    elif art == "beta_noise":
        a = rows[f"beta_noise|{par}"]
        text = f"Planen mit zufälligen Fehlern der β (Streuung {fmt(par, 2)} je Artikel) kostet im Mittel {fmt(a['mean'], 2)} % (größter Fall {fmt(a['max'])} %)."
    elif art == "v0":
        a, b = rows[f"v0|{par}"], rows[f"v0|{1 / par}"]
        text = (f"Planen mit einem um den Faktor {fmt(par, 0)} zu großen bzw. zu kleinen Nichtkauf-Gewicht kostet im Mittel {fmt(a['mean'], 2)} % bzw. {fmt(b['mean'], 2)} % "
                f"(größter Fall {fmt(max(a['max'], b['max']))} %).")
    elif art == "marge":
        a = rows[f"marge|{par}"]
        text = (f"Planen mit zum Mittel hin geglätteten Margen (Glättung {fmt(100 * par, 0)} %; 100 % heißt: alle Margen als gleich angenommen) kostet im Mittel {fmt(a['mean'], 2)} % "
                f"(größter Fall {fmt(a['max'])} %).")
    else:
        a = b15[f"{par}"]
        text = (f"Besteht die Kundschaft aus zwei Gruppen mit verschiedenem Geschmack (Streuung {fmt(par, 1)}), verliert der Plan mit einem einzelnen, an die Gesamtanteile angepassten MNL im Mittel {fmt(a['einzel_mnl']['mean'], 2)} % "
                f"(größter Fall {fmt(a['einzel_mnl']['max'])} %), der Plan, der Ausweichkäufe übersieht, {fmt(a['sep']['mean'])} % (8 Artikel, {a['sep']['n']} Instanzen).")
        return "info", text + " Die Schätzbarkeit der Parameter aus Verkaufsdaten ist nicht gemessen."
    return "info", (text + f" Zum Vergleich: der Plan, der Ausweichkäufe übersieht, verliert {fmt(sep['mean'])} %. "
                    f"Gemessen für 12 Artikel, Fläche 21 Facings, 30 % Nichtkauf, β 0,2 bis 0,9, {sep['n']} Instanzen; die Schätzbarkeit der Parameter aus Verkaufsdaten ist nicht gemessen.")


def hand_h4() -> dict:
    """Handbeispiel H4 (umsatzgeordnet), mit Brüchen gerechnet: vier Artikel; ohne Grenze und mit höchstens 2 Artikeln."""
    from fractions import Fraction as Fr
    from itertools import combinations
    rev, att, v0 = [8, 5, 4, 2], [5, 1, 4, 3], 7

    def prof(s):
        return Fr(sum(rev[j] * att[j] for j in s), v0 + sum(att[j] for j in s))

    subs = [s for k in range(1, 5) for s in combinations(range(4), k)]
    free = max(subs, key=prof)
    two = max([s for s in subs if len(s) <= 2], key=prof)
    ordered = max([(0,), (0, 1)], key=prof)
    return {"free": (free, prof(free)), "two": (two, prof(two)), "ordered_two": (ordered, prof(ordered))}
