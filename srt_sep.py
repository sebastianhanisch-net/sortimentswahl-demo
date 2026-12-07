"""Regalfläche ohne Kundenwahl (Reiter 1, „separabel“): Absatzkurven, exakte Zuteilung, Marginal-Greedy, Faustregeln.

Modell: Artikel i bringt bei s Facings den Deckungsbeitrag t_i(s) = m_i * a_i * s^beta_i (Potenzform der Raumelastizität). Gesucht ist die
Facing-Zahl je Artikel (genau eine Stufe je Artikel, Summe höchstens S), die die Summe der t_i(s_i) maximiert: ein Mehrfachauswahl-Rucksack,
den die Dynamische Programmierung exakt löst. Familie B hat eine Mindestpräsentation l_i (0 Facings oder mindestens l_i).

Alles ist Modellannahme (erfundene Filiale). Die Routinen für die Faustregeln stammen aus der Vormessung (neu geschrieben, nicht importiert)."""

from __future__ import annotations

import itertools

import numpy as np

from srt_instance import power_table

NEG = -1e18


def tables(inst: dict) -> list[np.ndarray]:
    """Deckungsbeitrag je Facing-Zahl 0..u_i; nicht führbare Stufen (unter der Mindestpräsentation) stehen auf NEG."""
    P = power_table(inst["beta"], int(inst["u"].max()))
    out = []
    for i in range(inst["n"]):
        t = inst["m"][i] * inst["a"][i] * P[i, : inst["u"][i] + 1]
        t[0] = 0.0
        t[1 : inst["l"][i]] = NEG
        out.append(t)
    return out


def dp_alloc(tbls, S: int):
    """Exakt: Mehrfachauswahl-Rucksack (genau eine Facing-Zahl je Artikel), Summe höchstens S. Rückgabe (Wert, Belegung)."""
    n = len(tbls)
    best = np.zeros(S + 1)
    choices = []
    for tbl in tbls:
        new = np.full(S + 1, NEG)
        ch = np.zeros(S + 1, int)
        for s, val in enumerate(tbl):
            if val <= NEG / 2 or s > S:
                continue
            cand = np.full(S + 1, NEG)
            cand[s:] = best[: S + 1 - s] + val
            better = cand > new
            new[better] = cand[better]
            ch[better] = s
        best = new
        choices.append(ch)
    alloc = np.zeros(n, int)
    c = S
    for i in range(n - 1, -1, -1):
        alloc[i] = choices[i][c]
        c -= alloc[i]
    return float(best[S]), alloc


def brute(tbls, S: int):
    """Vollaufzählung (zweiter, unabhängiger Weg; nur für wenige Artikel)."""
    best, arg = -1.0, None
    for combo in itertools.product(*[range(len(t)) for t in tbls]):
        if sum(combo) > S:
            continue
        v, ok = 0.0, True
        for t, s in zip(tbls, combo):
            if t[s] <= NEG / 2:
                ok = False
                break
            v += t[s]
        if ok and v > best:
            best, arg = v, combo
    return best, arg


def value(tbls, alloc) -> float:
    v = 0.0
    for t, s in zip(tbls, alloc):
        if t[s] <= NEG / 2:
            return NEG
        v += float(t[s])
    return v


def repair(n: int, S: int, l, u, target) -> np.ndarray:
    """Rundet Zielwerte (reelle Facings) auf eine zulässige ganzzahlige Belegung: Summe höchstens S, Mindestpräsentation, Obergrenze;
    übrige Facings gehen an die Artikel mit dem größten Abstand zum Ziel."""
    s = np.clip(np.round(target).astype(int), 0, u)
    for i in range(n):
        if 0 < s[i] < l[i]:
            s[i] = l[i] if target[i] >= 0.5 * l[i] else 0
    s = np.where((s == 0) & (target >= l), l, s)
    while s.sum() > S:
        cand = [i for i in range(n) if s[i] > l[i]]
        if cand:
            i = max(cand, key=lambda k: s[k] - target[k])
            s[i] -= 1
        else:
            act = [i for i in range(n) if s[i] > 0]
            i = min(act, key=lambda k: target[k])
            s[i] = 0
    while True:
        free = S - s.sum()
        cand = [i for i in range(n) if 0 < s[i] < u[i]]
        if free >= 1 and cand:
            i = max(cand, key=lambda k: target[k] - s[k])
            s[i] += 1
        else:
            break
    return s


# ------------------------------------------------------------------ Faustregeln
PROP_OPTIONS = tuple((w, th) for w in ("units", "profit") for th in (0.25, 0.5, 1.0, 2.0))
RATIO_OPTIONS = (0.25, 0.5, 0.75, 1.0)
PROP_STANDARD = ("units", 1.0)
RATIO_STANDARD = 1.0


def h_prop(inst: dict, weight: str = "units", theta: float = 1.0) -> np.ndarray:
    """Proportional: Facings im Verhältnis des (potenzierten) Absatzes bzw. Gewinns bei gleich verteilter Fläche."""
    n, S = inst["n"], inst["S"]
    sref = max(S / n, 1.0)
    d = np.array([inst["a"][i] * (sref ** inst["beta"][i]) for i in range(n)])
    w = (d if weight == "units" else d * inst["m"]) ** theta
    return repair(n, S, inst["l"], inst["u"], S * w / w.sum())


def h_ratio(inst: dict, frac: float = 1.0) -> np.ndarray:
    """Marge je Fläche zuerst: Rangfolge nach Marge * Absatz je Facing (bei gleich verteilter Fläche); erster Durchgang bis frac * Obergrenze,
    zweiter bis zur Obergrenze."""
    n, S, l, u = inst["n"], inst["S"], inst["l"], inst["u"]
    sref = max(S / n, 1.0)
    score = np.array([inst["m"][i] * inst["a"][i] * (sref ** inst["beta"][i]) / sref for i in range(n)])
    order = np.argsort(-score, kind="stable")
    s = np.zeros(n, int)
    free = S
    caps = np.maximum(l, np.round(frac * u).astype(int))
    for cap in (caps, u):
        for i in order:
            want = max(cap[i], s[i]) if s[i] > 0 else cap[i]
            take = want - s[i]
            if s[i] == 0 and free < l[i]:
                continue
            take = min(take, free)
            if s[i] == 0 and take < l[i]:
                continue
            s[i] += take
            free -= take
    return s


def h_marginal(inst: dict, tbls) -> np.ndarray:
    """Marginal-Greedy mit Sprüngen: je Schritt der größte Zuwachs je zusätzlichem Facing, auch über mehrere Stufen auf einmal."""
    n, S, u = inst["n"], inst["S"], inst["u"]
    s = np.zeros(n, int)
    free = S
    while free > 0:
        bi, bg, bs = -1, 0.0, 0
        for i in range(n):
            for step in range(1, u[i] - s[i] + 1):
                if step > free:
                    break
                ns = s[i] + step
                if tbls[i][ns] <= NEG / 2:
                    continue
                g = (tbls[i][ns] - tbls[i][s[i]]) / step
                if g > bg + 1e-15:
                    bi, bg, bs = i, g, step
        if bi < 0:
            break
        s[bi] += bs
        free -= bs
    return s


def h_marginal_einzel(inst: dict, tbls) -> np.ndarray:
    """Marginal-Greedy nur mit Einzelschritten (ein Facing mehr): die Fassung, die ohne Mindestpräsentation bei konkaven Kurven exakt ist."""
    n, S, u = inst["n"], inst["S"], inst["u"]
    s = np.zeros(n, int)
    for _ in range(S):
        bi, bg = -1, 0.0
        for i in range(n):
            if s[i] < u[i] and tbls[i][s[i] + 1] > NEG / 2:
                g = tbls[i][s[i] + 1] - tbls[i][s[i]]
                if g > bg + 1e-15:
                    bi, bg = i, g
        if bi < 0:
            break
        s[bi] += 1
    return s


def rule_losses(inst: dict, prop_opt=PROP_STANDARD, ratio_opt: float = RATIO_STANDARD, extra_props=(), extra_ratios=()) -> dict:
    """Verlust in Prozent des exakten Optimums derselben Instanz, je Regel."""
    tbls = tables(inst)
    opt, alloc_opt = dp_alloc(tbls, inst["S"])
    plans = {
        "optimum": alloc_opt,
        "prop_std": h_prop(inst, *PROP_STANDARD),
        "prop_abg": h_prop(inst, *prop_opt),
        "ratio_std": h_ratio(inst, RATIO_STANDARD),
        "ratio_abg": h_ratio(inst, ratio_opt),
        "greedy": h_marginal(inst, tbls),
        "greedy_einzel": h_marginal_einzel(inst, tbls),
    }
    out = {"_opt": opt, "_plans": plans}
    for k, al in plans.items():
        out[k] = 100.0 * (1.0 - value(tbls, al) / opt) if opt > 0 else 0.0
    return out
