"""Sortiment und Regalfläche unter Kundenwahl (Reiter 2): Multinomiales Logit (MNL) mit Nichtkauf, exaktes Optimum, Einzelexperiment.

Modell: Die Kundschaft kommt einzeln und kauft höchstens einen Artikel. Artikel j hat bei s Facings die Attraktivität V_j(s) (V_j(0) = 0),
der Nichtkauf das Gewicht v0. Wahlwahrscheinlichkeit p_j = V_j / (v0 + Summe_k V_k). Zielgröße: erwarteter Deckungsbeitrag je Besuch
Summe_j m_j V_j / (v0 + Summe_j V_j) (Nichtkauf zählt als Besuch mit null).

Exaktes Optimum: Dinkelbach-Wurzelsuche über F(lam) = max_s Summe_j (m_j - lam) V_j(s_j) - lam v0; die innere Aufgabe ist ein
Mehrfachauswahl-Rucksack (genau eine Facing-Zahl je Artikel, Summe höchstens S), exakt per DP. Lehrbuchverfahren, hier selbst umgesetzt."""

from __future__ import annotations

import math

import numpy as np

from srt_instance import power_table
from srt_sep import NEG, repair

MAX_ROUNDS = 10   # Nachkalibrieren: höchstens so viele Runden


def mnl_V(inst: dict) -> np.ndarray:
    """Attraktivität je Facing-Zahl 0..u: V[j, s] = v_j * s^beta_j."""
    V = inst["v"][:, None] * power_table(inst["beta"], inst["u"])
    V[:, 0] = 0.0
    return V


def _x(V, alloc):
    return V[np.arange(V.shape[0]), alloc]


def profit(inst: dict, V, alloc) -> float:
    """Erwarteter Deckungsbeitrag je Besuch."""
    x = _x(V, alloc)
    return float((inst["m"] * x).sum() / (inst["v0"] + x.sum()))


def shares(inst: dict, V, alloc) -> np.ndarray:
    x = _x(V, alloc)
    return x / (inst["v0"] + x.sum())


def buy_share(inst: dict, V, alloc) -> float:
    """Kaufanteil: Wahrscheinlichkeit, dass die Kundschaft überhaupt etwas kauft."""
    return float(shares(inst, V, alloc).sum())


def log_sum(inst: dict, V, alloc) -> float:
    """Nutzen der Kundschaft im Modell (Log-Summe, in Nutzeneinheiten des Modells): ln((v0 + Summe V) / v0)."""
    return float(math.log((inst["v0"] + _x(V, alloc).sum()) / inst["v0"]))


def ref_plan(n: int, S: int, u: int) -> np.ndarray:
    """Ausgangsplan: Facings so gleich wie möglich verteilt, Summe S (soweit die Obergrenze u es zulässt)."""
    base = S // n
    r = S - base * n
    return np.minimum(np.array([base + (1 if j < r else 0) for j in range(n)], int), u)


def mckp(coef: np.ndarray, S: int):
    """Maximiere Summe_j coef[j, s_j] mit Summe s_j höchstens S (coef[j, 0] = 0). Exakte DP; Rückgabe (Wert, Belegung)."""
    n, u1 = coef.shape
    best = np.zeros(S + 1)
    choices = np.zeros((n, S + 1), int)
    for j in range(n):
        new = np.full(S + 1, NEG)
        ch = np.zeros(S + 1, int)
        for s in range(min(u1, S + 1)):
            cand = np.full(S + 1, NEG)
            cand[s:] = best[: S + 1 - s] + coef[j, s]
            better = cand > new
            new[better] = cand[better]
            ch[better] = s
        best = new
        choices[j] = ch
    alloc = np.zeros(n, int)
    c = S
    for j in range(n - 1, -1, -1):
        alloc[j] = choices[j, c]
        c -= alloc[j]
    return float(best[S]), alloc


def mnl_exact(inst: dict, V=None, allowed=None, forced=None):
    """Exaktes MNL-Optimum (Dinkelbach plus Mehrfachauswahl-Rucksack). Rückgabe (Gewinn je Besuch, Belegung, Zahl der Schritte).

    allowed: Maske je Artikel (False = nicht führbar); forced: Maske (True = mindestens 1 Facing)."""
    if V is None:
        V = mnl_V(inst)
    n, S = V.shape[0], inst["S"]
    m, v0 = inst["m"], inst["v0"]
    Vm = V.copy()
    if allowed is not None:
        Vm[~np.asarray(allowed, bool), 1:] = 0.0
    if forced is not None:
        forced = np.asarray(forced, bool)
        if forced.sum() > S:
            raise ValueError("mehr Pflichtartikel als Facings")
    lam, best_alloc = 0.0, np.zeros(n, int)
    for it in range(1, 200):
        coef = (m[:, None] - lam) * Vm
        if forced is not None:
            coef[forced, 0] = NEG
        val, alloc = mckp(coef, S)
        if val - lam * v0 <= 1e-13 * (1.0 + abs(lam)):
            return lam, best_alloc, it
        x = _x(Vm, alloc)
        lam_new = float((m * x).sum() / (v0 + x.sum()))
        if lam_new <= lam + 1e-15:
            return lam, best_alloc, it
        lam, best_alloc = lam_new, alloc
    raise RuntimeError("Dinkelbach ohne Abbruch")


def separable_tables(inst: dict, V, ref) -> np.ndarray:
    """Einzelexperiment: Deckungsbeitrag, den Artikel i bei s Facings SELBST erzielt, wenn alle anderen im Plan `ref` stehen.
    (Die Käufe, die er den anderen Artikeln wegnimmt, zählt diese Tabelle nicht.)"""
    x = _x(V, ref)
    den = inst["v0"] + (x.sum() - x)[:, None] + V
    tb = inst["m"][:, None] * V / den
    tb[:, 0] = 0.0
    return tb


def separable_plan(inst: dict, V, ref):
    """Plan der Planung, die Ausweichkäufe übersieht: exakte DP über die Tabellen des Einzelexperiments. Rückgabe (Belegung, Tabelle, Eigenprognose)."""
    tb = separable_tables(inst, V, ref)
    pred, alloc = mckp(tb, inst["S"])
    return alloc, tb, pred


def recalibrated_plan(inst: dict, V, ref):
    """Nachkalibriert: dasselbe um den jeweils neuen Plan, bis der Plan sich wiederholt (höchstens MAX_ROUNDS Runden). Rückgabe (Belegung, Runden)."""
    cur = ref
    for rounds in range(1, MAX_ROUNDS + 1):
        alloc, _, _ = separable_plan(inst, V, cur)
        if np.array_equal(alloc, cur):
            return alloc, rounds
        cur = alloc
    return cur, MAX_ROUNDS


# ------------------------------------------------------------------ Faustregeln im MNL
def _simple_inst(inst: dict, V) -> dict:
    n = V.shape[0]
    return {"n": n, "S": inst["S"], "l": np.ones(n, int), "u": np.full(n, V.shape[1] - 1)}


def plan_prop(inst: dict, V, ref, weight: str, theta: float) -> np.ndarray:
    """Proportional zum Absatz (Kaufanteil) bzw. Gewinn im Ausgangsplan, Gewicht potenziert mit theta."""
    d = shares(inst, V, ref)
    w = (d if weight == "units" else d * inst["m"]) ** theta
    s = _simple_inst(inst, V)
    return repair(s["n"], s["S"], s["l"], s["u"], inst["S"] * w / w.sum())


def plan_topk_prop(inst: dict, V, ref, kappa: float) -> np.ndarray:
    """Nur die k besten nach Marge * Absatz (k = kappa * n), Fläche proportional zum Absatz."""
    n = V.shape[0]
    d = shares(inst, V, ref)
    k = max(1, int(round(kappa * n)))
    order = np.argsort(-(inst["m"] * d), kind="stable")[:k]
    w = np.zeros(n)
    w[order] = d[order]
    s = _simple_inst(inst, V)
    return repair(s["n"], s["S"], s["l"], s["u"], inst["S"] * w / w.sum())


def plan_ratio(inst: dict, V, ref, phi: float) -> np.ndarray:
    """Marge je Fläche zuerst: nach Marge * Absatz ordnen, jeden Artikel erst bis phi * Obergrenze füllen, dann bis zur Obergrenze."""
    n, S, u = V.shape[0], inst["S"], V.shape[1] - 1
    d = shares(inst, V, ref)
    order = np.argsort(-(inst["m"] * d), kind="stable")
    cap = max(1, int(round(phi * u)))
    al = np.zeros(n, int)
    free = S
    for c in (cap, u):
        for i in order:
            take = min(max(c - al[i], 0), free)
            al[i] += take
            free -= take
    return al


MNL_PROP_OPTIONS = tuple((w, th) for w, th in [("units", 1.0), ("units", 0.5), ("units", 2.0), ("units", 3.0), ("profit", 1.0), ("profit", 2.0), ("profit", 3.0)])
MNL_TOPK_OPTIONS = (0.25, 0.4, 0.5, 0.6, 0.75, 1.0)
MNL_RATIO_OPTIONS = (0.4, 0.6, 0.8, 1.0)
MNL_STANDARD = {"prop": ("units", 1.0), "topk": 1.0, "ratio": 1.0}


def rule_plans(inst: dict, V, ref, options=None) -> dict:
    """Pläne aller einfachen Regeln mit den Einstellungen `options` (Standard: MNL_STANDARD): Schlüssel prop, topk, ratio."""
    o = options or MNL_STANDARD
    return {
        "prop": plan_prop(inst, V, ref, *o["prop"]),
        "topk": plan_topk_prop(inst, V, ref, o["topk"]),
        "ratio": plan_ratio(inst, V, ref, o["ratio"]),
    }


def loss_pct(inst: dict, V, alloc, best: float) -> float:
    """Verlust in Prozent des exakten Optimums derselben Instanz (Nichtkauf zählt als Besuch mit null)."""
    return 100.0 * (1.0 - profit(inst, V, alloc) / best)


def analyse_plans(inst: dict, V, tuned: dict | None = None) -> dict:
    """Alle Pläne einer Instanz mit Verlusten, Kaufanteil, Log-Summe; `tuned` = abgestimmte Einstellungen der Faustregeln (optional)."""
    n, S, u = V.shape[0], inst["S"], V.shape[1] - 1
    best, opt, steps = mnl_exact(inst, V)
    ref = ref_plan(n, S, u)
    sep, tb, pred = separable_plan(inst, V, ref)
    rec, rounds = recalibrated_plan(inst, V, ref)
    plans = {"Optimum": opt, "Ausgangsplan": ref, "Übersieht Ausweichkäufe (separabel)": sep, "Nachkalibriert": rec}
    for name, al in rule_plans(inst, V, ref).items():
        plans[f"{name}|std"] = al
    if tuned:
        for name, al in rule_plans(inst, V, ref, tuned).items():
            plans[f"{name}|abg"] = al
    rows = {}
    for name, al in plans.items():
        rows[name] = {
            "alloc": al,
            "profit": profit(inst, V, al),
            "loss": loss_pct(inst, V, al, best),
            "delisted": int((al == 0).sum()),
            "buy": buy_share(inst, V, al),
            "logsum": log_sum(inst, V, al),
        }
    return {"best": best, "steps": steps, "rows": rows, "pred_sep": pred, "rounds": rounds, "ref": ref}


def dinkelbach_path(inst: dict, V) -> list[tuple[float, float]]:
    """Die Schritte der Wurzelsuche: Paare (lam_k, Rest F(lam_k) - lam_k v0); der letzte Rest ist (numerisch) null."""
    n, S = V.shape[0], inst["S"]
    m, v0 = inst["m"], inst["v0"]
    lam = 0.0
    path = []
    for _ in range(200):
        coef = (m[:, None] - lam) * V
        val, alloc = mckp(coef, S)
        rest = val - lam * v0
        path.append((lam, rest))
        if rest <= 1e-13 * (1.0 + abs(lam)):
            return path
        x = _x(V, alloc)
        lam_new = float((m * x).sum() / (v0 + x.sum()))
        if lam_new <= lam + 1e-15:
            return path
        lam = lam_new
    return path
