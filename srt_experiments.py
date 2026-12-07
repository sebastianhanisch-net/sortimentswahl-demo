"""Messreihen der Demo: Instanzen je Zelle eines Rasters erzeugen, alle Regeln und das exakte Optimum rechnen, Kennzahlen bilden.

Dieselben Funktionen rechnen die gefrorenen Tabellen (tools/srt_make_tables.py) und die Live-Stichproben der App. Alle Parameter sind
Modellannahmen (erfundene Filiale). Verlust heißt überall: Prozent des exakten Optimums derselben Instanz, in erwartetem Deckungsbeitrag je
Besuch bzw. in Deckungsbeitrag (Nichtkauf zählt als Besuch mit null)."""

from __future__ import annotations

import bisect
import itertools
import math
from functools import lru_cache

import numpy as np

import srt_constants as C
import srt_instance as I
import srt_mnl as M
import srt_sep as S

# ------------------------------------------------------------------ Statistik
GAP_TOL = 1e-9   # Verlust unter dieser Schwelle (Prozent) gilt als „exakt“


def stats(x) -> dict:
    x = np.asarray(x, float)
    n = len(x)
    return {
        "n": int(n),
        "mean": float(x.mean()),
        "se": float(x.std(ddof=1) / math.sqrt(n)) if n > 1 else 0.0,
        "median": float(np.median(x)),
        "p95": float(np.quantile(x, 0.95)),
        "max": float(x.max()),
        "gt1": float((x > 1.0).mean()),
        "exact": float((np.abs(x) < GAP_TOL).mean()),
        "n_exact": int((np.abs(x) < GAP_TOL).sum()),
    }


def paired_ci(a, b) -> tuple[float, float, float]:
    """Mittel der Differenz a - b mit 95-%-Intervall (Normalnäherung, gepaart je Instanz)."""
    d = np.asarray(a, float) - np.asarray(b, float)
    mean = float(d.mean())
    se = float(d.std(ddof=1) / math.sqrt(len(d))) if len(d) > 1 else 0.0
    return mean, mean - 1.96 * se, mean + 1.96 * se


def _round(obj, digits=6):
    """Rundet alle Zahlen eines verschachtelten Objekts (für JSON)."""
    if isinstance(obj, dict):
        return {k: _round(v, digits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_round(v, digits) for v in obj]
    if isinstance(obj, (float, np.floating)):
        return round(float(obj), digits)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    return obj


def beta_code(beta_rng) -> int:
    return int(round(beta_rng[0] * 10)) * 100 + int(round(beta_rng[1] * 10))


def flaeche_S(n: int, sfac: float) -> int:
    """Fläche in Facings: Facings je Artikel mal Artikelzahl, kaufmännisch gerundet (deterministisch)."""
    return max(1, int(math.floor(sfac * n + 0.5)))


# ------------------------------------------------------------------ Reiter 1: Fläche zuteilen
def sep_instance(purpose: int, family: str, beta_rng, n: int, tight: float, rep: int) -> dict:
    rng = I.stream(C.BASIS, purpose, 0 if family == "A" else 1, beta_code(beta_rng), n, int(round(tight * 10)), rep)
    return I.gen_sep(rng, n, tight, beta_rng, family)


def live_sep_instance(family: str, beta_rng, n: int, tight: float, seed: int) -> dict:
    rng = I.stream(C.BASIS, C.P_LIVE_INSTANZ, 1, seed, 0 if family == "A" else 1, beta_code(beta_rng), n, int(round(tight * 10)))
    return I.gen_sep(rng, n, tight, beta_rng, family)


def tune_sep(family: str, beta_rng, reps: int = C.F_REPS_ABSTIMMUNG) -> dict:
    """Abstimmung der Faustregeln auf eigenem Zufallsstrom (nicht der der Bewertung): beste Einstellung nach mittlerem Verlust."""
    prop = {o: [] for o in S.PROP_OPTIONS}
    ratio = {o: [] for o in S.RATIO_OPTIONS}
    for n in C.F_GRID_N:
        for t in C.F_TIGHT:
            for r in range(reps):
                inst = sep_instance(C.P_FLAECHE_ABSTIMMUNG, family, beta_rng, n, t, r)
                tb = S.tables(inst)
                opt, _ = S.dp_alloc(tb, inst["S"])
                for o in S.PROP_OPTIONS:
                    prop[o].append(100.0 * (1.0 - S.value(tb, S.h_prop(inst, *o)) / opt))
                for o in S.RATIO_OPTIONS:
                    ratio[o].append(100.0 * (1.0 - S.value(tb, S.h_ratio(inst, o)) / opt))
    bp = min(S.PROP_OPTIONS, key=lambda o: float(np.mean(prop[o])))
    br = min(S.RATIO_OPTIONS, key=lambda o: float(np.mean(ratio[o])))
    return {"prop": [bp[0], bp[1]], "ratio": br}


def flaeche_row(family: str, beta_key: str, reps: int = C.F_REPS) -> dict:
    """Eine Zeile der gefrorenen Tabelle von Reiter 1: Familie, β-Bereich; 3 Artikelzahlen mal 3 Flächenanteile mal `reps` Instanzen."""
    beta_rng = C.F_BETA[beta_key]
    tuned = tune_sep(family, beta_rng)
    prop_opt = (tuned["prop"][0], tuned["prop"][1])
    names = ("prop_std", "prop_abg", "ratio_std", "ratio_abg", "greedy", "greedy_einzel")
    loss = {k: [] for k in names}
    cells = {}
    for n in C.F_GRID_N:
        for t in C.F_TIGHT:
            cell = {k: [] for k in names}
            for r in range(reps):
                inst = sep_instance(C.P_FLAECHE_BEWERTUNG, family, beta_rng, n, t, r)
                res = S.rule_losses(inst, prop_opt, tuned["ratio"])
                for k in names:
                    loss[k].append(res[k])
                    cell[k].append(res[k])
            cells[f"{n}|{t}"] = {k: float(np.mean(v)) for k, v in cell.items()}
    return {
        "familie": family, "beta": list(beta_rng), "abstimmung": tuned,
        "regeln": {k: stats(v) for k, v in loss.items()}, "zellen": cells,
    }


# ------------------------------------------------------------------ Reiter 2: MNL
def mnl_instance(purpose: int, n: int, S_fac: float, beta_rng, q0: float, marge, *cell, rep: int) -> dict:
    rng = I.stream(C.BASIS, purpose, n, int(round(S_fac * 100)), beta_code(beta_rng), int(round(q0 * 100)),
                   int(round(marge[0] * 10)), int(round(marge[1] * 10)), *cell, rep)
    return I.gen_mnl(rng, n, flaeche_S(n, S_fac), beta_rng, q0, u=C.M_U, m_rng=marge)


def live_mnl_instance(n: int, S_fac: float, beta_rng, q0: float, marge, seed: int) -> dict:
    rng = I.stream(C.BASIS, C.P_LIVE_INSTANZ, 2, seed, n, int(round(S_fac * 100)), beta_code(beta_rng), int(round(q0 * 100)),
                   int(round(marge[0] * 10)), int(round(marge[1] * 10)))
    return I.gen_mnl(rng, n, flaeche_S(n, S_fac), beta_rng, q0, u=C.M_U, m_rng=marge)


def eval_mnl(inst: dict) -> dict:
    """Kennzahlen einer MNL-Instanz: Verluste der Pläne (Prozent des Optimums), Auslistung, Kaufanteil, Log-Summe, Eigenprognose."""
    V = M.mnl_V(inst)
    a = M.analyse_plans(inst, V)
    rows = a["rows"]
    sep = rows["Übersieht Ausweichkäufe (separabel)"]
    opt = rows["Optimum"]
    return {
        "sep": sep["loss"], "rec": rows["Nachkalibriert"]["loss"],
        "prop": rows["prop|std"]["loss"], "topk": rows["topk|std"]["loss"], "ratio": rows["ratio|std"]["loss"],
        "ref": rows["Ausgangsplan"]["loss"],
        "del_opt": opt["delisted"], "del_sep": sep["delisted"], "n": V.shape[0],
        "buy_opt": opt["buy"], "buy_sep": sep["buy"], "ls_opt": opt["logsum"], "ls_sep": sep["logsum"],
        "over_pred": 100.0 * (a["pred_sep"] / sep["profit"] - 1.0), "steps": a["steps"], "rounds": a["rounds"],
    }


def aggregate_mnl(evals: list[dict]) -> dict:
    """Aus den Kennzahlen vieler Instanzen: Statistik der Verluste, Mittel der übrigen Größen."""
    n = evals[0]["n"]
    out = {"instanzen": len(evals)}
    for k in ("sep", "rec", "prop", "topk", "ratio", "ref"):
        out[k] = stats([e[k] for e in evals])
    out["del_opt"] = float(np.mean([e["del_opt"] for e in evals]))
    out["del_sep"] = float(np.mean([e["del_sep"] for e in evals]))
    out["del_opt_anteil"] = out["del_opt"] / n
    out["del_sep_anteil"] = out["del_sep"] / n
    for k in ("buy_opt", "buy_sep", "ls_opt", "ls_sep", "over_pred", "steps", "rounds"):
        out[k] = float(np.mean([e[k] for e in evals]))
    out["rec_minus_sep"] = float(np.mean([e["rec"] - e["sep"] for e in evals]))
    out["rec_minus_sep_max"] = float(np.max([abs(e["rec"] - e["sep"]) for e in evals]))
    return out


def mnl_cell(purpose: int, n: int, S_fac: float, beta_rng, q0: float, marge, reps: int, *cell) -> dict:
    evals = [eval_mnl(mnl_instance(purpose, n, S_fac, beta_rng, q0, marge, *cell, rep=r)) for r in range(reps)]
    return aggregate_mnl(evals)


# ------------------------------------------------------------------ abgestimmte Regeln im MNL
def tune_mnl_rules(n: int, S_fac: float, beta_rng, q0: float, marge=(0.3, 1.5)) -> dict:
    """Abstimmung (60 Instanzen, eigener Zufallsstrom) und Bewertung (200 Instanzen, anderer Zufallsstrom) der Faustregeln im MNL."""
    opts = {"prop": M.MNL_PROP_OPTIONS, "topk": M.MNL_TOPK_OPTIONS, "ratio": M.MNL_RATIO_OPTIONS}
    tune = {fam: {o: [] for o in os_} for fam, os_ in opts.items()}
    for r in range(C.M_RULE_REPS_TUNE):
        inst = mnl_instance(C.P_REGELN_ABSTIMMUNG, n, S_fac, beta_rng, q0, marge, rep=r)
        V = M.mnl_V(inst)
        best, _, _ = M.mnl_exact(inst, V)
        ref = M.ref_plan(n, inst["S"], C.M_U)
        for o in opts["prop"]:
            tune["prop"][o].append(M.loss_pct(inst, V, M.plan_prop(inst, V, ref, *o), best))
        for o in opts["topk"]:
            tune["topk"][o].append(M.loss_pct(inst, V, M.plan_topk_prop(inst, V, ref, o), best))
        for o in opts["ratio"]:
            tune["ratio"][o].append(M.loss_pct(inst, V, M.plan_ratio(inst, V, ref, o), best))
    chosen = {fam: min(os_, key=lambda o: float(np.mean(tune[fam][o]))) for fam, os_ in opts.items()}
    chosen_json = {"prop": [chosen["prop"][0], chosen["prop"][1]], "topk": chosen["topk"], "ratio": chosen["ratio"]}
    ev = {k: [] for k in ("prop_std", "prop_abg", "topk_std", "topk_abg", "ratio_std", "ratio_abg", "sep")}
    for r in range(C.M_RULE_REPS_EVAL):
        inst = mnl_instance(C.P_REGELN_BEWERTUNG, n, S_fac, beta_rng, q0, marge, rep=r)
        V = M.mnl_V(inst)
        best, _, _ = M.mnl_exact(inst, V)
        ref = M.ref_plan(n, inst["S"], C.M_U)
        std = M.rule_plans(inst, V, ref)
        abg = M.rule_plans(inst, V, ref, chosen)
        for fam in ("prop", "topk", "ratio"):
            ev[f"{fam}_std"].append(M.loss_pct(inst, V, std[fam], best))
            ev[f"{fam}_abg"].append(M.loss_pct(inst, V, abg[fam], best))
        sep, _, _ = M.separable_plan(inst, V, ref)
        ev["sep"].append(M.loss_pct(inst, V, sep, best))
    return {"abstimmung": chosen_json, "bewertung": {k: stats(v) for k, v in ev.items()}}


# ------------------------------------------------------------------ Spitze der Margenrangfolge, klassisches Sortiment
def spitze_row(n: int, reps: int, S_fac: float = 1.75, beta_rng=(0.2, 0.9), q0: float = 0.3) -> dict:
    """Facing-Modell: Ist die gelistete Menge des exakten Optimums die Spitze der Margenrangfolge? Wie viel verliert „beste Spitze plus exakte Facings“?"""
    is_prefix, nlist = 0, []
    gap_m, gap_mv = [], []
    for r in range(reps):
        inst = mnl_instance(C.P_SPITZE, n, S_fac, beta_rng, q0, (0.3, 1.5), rep=r)
        V = M.mnl_V(inst)
        best, al, _ = M.mnl_exact(inst, V)
        listed = set(np.flatnonzero(al > 0).tolist())
        order_m = list(np.argsort(-inst["m"], kind="stable"))
        is_prefix += int(set(order_m[: len(listed)]) == listed)
        nlist.append(len(listed))
        d = M.shares(inst, V, M.ref_plan(n, inst["S"], C.M_U))
        order_mv = list(np.argsort(-(inst["m"] * d), kind="stable"))
        for order, gaps in ((order_m, gap_m), (order_mv, gap_mv)):
            bk = 0.0
            for kk in range(1, min(n, inst["S"]) + 1):
                mask = np.zeros(n, bool)
                mask[order[:kk]] = True
                _, a2, _ = M.mnl_exact(inst, V, allowed=mask, forced=mask)
                bk = max(bk, M.profit(inst, V, a2))
            gaps.append(100.0 * (1.0 - bk / best))
    return {
        "n": n, "instanzen": reps, "spitze": is_prefix, "gelistet_mittel": float(np.mean(nlist)),
        "marge": stats(gap_m), "marge_absatz": stats(gap_mv),
    }


def _subsets(n: int) -> np.ndarray:
    return ((np.arange(2 ** n)[:, None] >> np.arange(n)[None, :]) & 1).astype(bool)


def klassisch_rows(n: int = C.M_KLASSISCH_N, reps: int = C.M_KLASSISCH_REPS) -> dict:
    """Klassisches Sortiment (Artikel ja oder nein, Gewinn Summe r_j v_j / (v0 + Summe v_j)): Wie oft ist die beste umsatzgeordnete Menge nicht
    optimal? Vollaufzählung aller 2^n Mengen; ohne Grenze, mit Obergrenze K für die Artikelzahl, mit Breitengrenze."""
    Mx = _subsets(n)
    card = Mx.sum(axis=1)
    weights = (1 << np.arange(n))
    res = {("K", k): [0, []] for k in (None, 2, 3, 4, 6)}
    res.update({("W", w): [0, []] for w in (0.25, 0.4)})
    for r in range(reps):
        rng = I.stream(C.BASIS, C.P_KLASSISCH, n, r)
        v = I.lognormal(rng, 0.7, n)
        rev = I.uniform(rng, 0.3, 1.5, n)
        w = I.integers(rng, 1, 4, n)
        v0 = 0.3 * float(v.sum())
        prof = (Mx @ (rev * v)) / (v0 + Mx @ v)
        order = np.argsort(-rev, kind="stable")
        idx_pref = []
        for k in range(1, n + 1):
            mk = np.zeros(n, bool)
            mk[order[:k]] = True
            idx_pref.append(int((mk * weights).sum()))
        prof_pref = prof[idx_pref]
        best = float(prof.max())
        res[("K", None)][0] += int(prof_pref.max() < best - 1e-12)
        res[("K", None)][1].append(100.0 * (1.0 - float(prof_pref.max()) / best))
        for K in (2, 3, 4, 6):
            best_k = float(prof[card <= K].max())
            pk = float(max(prof_pref[k - 1] for k in range(1, K + 1)))
            res[("K", K)][0] += int(pk < best_k - 1e-12)
            res[("K", K)][1].append(100.0 * (1.0 - pk / best_k))
        wid = Mx @ w
        for W in (0.25, 0.4):
            cap = int(round(W * int(w.sum())))
            best_w = float(prof[wid <= cap].max())
            cand = [float(prof_pref[k - 1]) for k in range(1, n + 1) if wid[idx_pref[k - 1]] <= cap]
            pk = max(cand) if cand else 0.0
            res[("W", W)][0] += int(pk < best_w - 1e-12)
            res[("W", W)][1].append(100.0 * (1.0 - pk / best_w))
    out = {}
    for (kind, par), (nf, gaps) in res.items():
        out[f"{kind}|{par}"] = {"nicht_optimal": nf, "instanzen": reps, "mittel": float(np.mean(gaps)), "max": float(np.max(gaps))}
    return out


# ------------------------------------------------------------------ E5: falsche Annahmen
def make_hat(inst: dict, art: str, param: float, rng) -> dict:
    """Instanz mit falschen Planungsannahmen („Schätzung“) zu einer wahren Instanz."""
    hat = dict(inst)
    n = inst["n"]
    if art == "beta_shift":
        hat["beta"] = np.clip(inst["beta"] + param, 0.01, 1.0)
    elif art == "beta_noise":
        hat["beta"] = np.clip(inst["beta"] + np.array([param * rng.normal() for _ in range(n)]), 0.01, 1.0)
    elif art == "v0":
        hat["v0"] = inst["v0"] * param
    elif art == "v_noise":
        hat["v"] = inst["v"] * I.lognormal(rng, param, n)
    elif art == "marge":
        mean = float(inst["m"].mean())
        hat["m"] = mean + (1.0 - param) * (inst["m"] - mean)
    else:
        raise ValueError(art)
    return hat


def loss_with_error(inst: dict, art: str, param: float, rng) -> float:
    """Planen mit falschen Annahmen (exaktes Optimum der falschen Welt), bewerten unter der wahren Welt: Verlust in Prozent des wahren Optimums."""
    V = M.mnl_V(inst)
    best, _, _ = M.mnl_exact(inst, V)
    hat = make_hat(inst, art, param, rng)
    _, al, _ = M.mnl_exact(hat, M.mnl_V(hat))
    return M.loss_pct(inst, V, al, best)


def fehler_instance(r: int) -> dict:
    rng = I.stream(C.BASIS, C.P_FEHLER, r)
    return I.gen_mnl(rng, C.FEHLER_N, C.FEHLER_S, C.FEHLER_BETA, C.FEHLER_Q0, u=C.M_U)


def fehler_rows(reps: int = C.FEHLER_REPS) -> dict:
    """B14: Planen mit falsch geschätzten Parametern, 200 Instanzen (12 Artikel, Fläche 21, 30 % Nichtkauf, β 0,2 bis 0,9)."""
    variants = []
    variants += [("beta_shift", d) for d in C.FEHLER_BETA_SHIFTS]
    variants += [("beta_noise", s) for s in C.FEHLER_BETA_NOISE]
    variants += [("v0", f) for f in C.FEHLER_V0_FAKTOREN]
    variants += [("v_noise", s) for s in C.FEHLER_V_NOISE]
    variants += [("marge", lam) for lam in C.FEHLER_MARGE_LAMBDAS]
    losses = {v: [] for v in variants}
    sep_loss = []
    for r in range(reps):
        inst = fehler_instance(r)
        V = M.mnl_V(inst)
        best, _, _ = M.mnl_exact(inst, V)
        sep, _, _ = M.separable_plan(inst, V, M.ref_plan(inst["n"], inst["S"], C.M_U))
        sep_loss.append(M.loss_pct(inst, V, sep, best))
        for v in variants:
            hat_rng = I.stream(C.BASIS, C.P_FEHLER_HAT, r, int(round(abs(v[1]) * 1000)), 1 if v[1] < 0 else 0, variants.index(v))
            losses[v].append(loss_with_error(inst, v[0], v[1], hat_rng))
    out = {f"{art}|{par}": stats(vals) for (art, par), vals in losses.items()}
    out["separabel"] = stats(sep_loss)
    return out


@lru_cache(maxsize=1)
def _grid8() -> np.ndarray:
    u = C.M_U
    return np.indices((u + 1,) * C.GEMISCHT_N, dtype=np.int8).reshape(C.GEMISCHT_N, -1).T


def mixed_world(inst: dict, h: float, rng) -> list[np.ndarray]:
    """Zwei Kundengruppen (je halber Anteil): V_j^(g) = V_j * exp(h * z_jg), z standardnormal. h = 0 ist ein einziges MNL."""
    n = inst["n"]
    Vbase = M.mnl_V(inst)
    zg = [[rng.normal() for _ in range(n)] for _ in range(2)]
    out = []
    for g in range(2):
        Vg = Vbase * np.array([I.exact_exp(h * z) for z in zg[g]])[:, None]
        Vg[:, 0] = 0.0
        out.append(Vg)
    return out


def mixed_profit(inst: dict, Vg, alloc) -> float:
    tot = 0.0
    for V in Vg:
        x = V[np.arange(inst["n"]), alloc]
        tot += float((inst["m"] * x).sum() / (inst["v0"] + x.sum())) / len(Vg)
    return tot


def mixed_optimum(inst: dict, Vg):
    """Wahres Optimum der gemischten Kundschaft durch Vollaufzählung aller Belegungen (n = 8, höchstens 5 Facings je Artikel)."""
    grid = _grid8()
    grid = grid[grid.sum(axis=1) <= inst["S"]].astype(np.intp)
    tot = np.zeros(len(grid))
    for V in Vg:
        num = np.zeros(len(grid))
        den = np.full(len(grid), inst["v0"])
        for j in range(inst["n"]):
            vj = V[j][grid[:, j]]
            num += inst["m"][j] * vj
            den += vj
        tot += num / den / len(Vg)
    k = int(np.argmax(tot))
    return float(tot[k]), grid[k]


def mixed_losses(inst: dict, Vg) -> dict:
    """Verlust des Plans mit einem einzigen, an die Gesamtanteile im Ausgangsplan angepassten MNL und des separablen Plans (wahre Welt: gemischtes MNL)."""
    n, u = inst["n"], C.M_U
    best, al_true = mixed_optimum(inst, Vg)
    ref = M.ref_plan(n, inst["S"], u)
    sh = np.zeros(n)
    for V in Vg:
        x = V[np.arange(n), ref]
        sh += x / (inst["v0"] + x.sum()) / 2
    xfit = sh / (1.0 - sh.sum()) * inst["v0"]
    fit = dict(inst)
    fit["v"] = xfit / np.maximum(ref, 1) ** inst["beta"]
    _, al_fit, _ = M.mnl_exact(fit, M.mnl_V(fit))
    tb = np.zeros((n, u + 1))
    for i in range(n):
        for s in range(1, u + 1):
            al = ref.copy()
            al[i] = s
            t = 0.0
            for V in Vg:
                x = V[np.arange(n), al]
                t += inst["m"][i] * x[i] / (inst["v0"] + x.sum()) / 2
            tb[i, s] = t
    _, al_sep = M.mckp(tb, inst["S"])
    return {
        "einzel_mnl": 100.0 * (1.0 - mixed_profit(inst, Vg, al_fit) / best),
        "sep": 100.0 * (1.0 - mixed_profit(inst, Vg, al_sep) / best),
        "del_true": int((al_true == 0).sum()), "del_fit": int((al_fit == 0).sum()),
    }


def gemischt_rows(reps: int = C.GEMISCHT_REPS) -> dict:
    """B15: gemischtes MNL (zwei Gruppen) als wahre Welt, n = 8, Fläche 10 und 14, je `reps` Instanzen."""
    out = {}
    for h in C.GEMISCHT_H:
        a, b, dt, df = [], [], [], []
        for S_ in C.GEMISCHT_S:
            for r in range(reps):
                rng = I.stream(C.BASIS, C.P_GEMISCHT, int(round(h * 10)), S_, r)
                inst = I.gen_mnl(rng, C.GEMISCHT_N, S_, C.FEHLER_BETA, C.FEHLER_Q0, u=C.M_U)
                Vg = mixed_world(inst, h, rng)
                res = mixed_losses(inst, Vg)
                a.append(res["einzel_mnl"]); b.append(res["sep"]); dt.append(res["del_true"]); df.append(res["del_fit"])
        out[f"{h}"] = {"einzel_mnl": stats(a), "sep": stats(b), "del_true": float(np.mean(dt)), "del_fit": float(np.mean(df))}
    return out


# ------------------------------------------------------------------ Simulation einzelner Wahlen (Gegenprobe der Formel)
def simulate(inst: dict, V, alloc, visits: int, rng) -> dict:
    """Simuliert `visits` einzelne Besuche: Wahl nach den MNL-Wahrscheinlichkeiten (Nichtkauf mit Gewicht v0). Rückgabe Mittel mit Standardfehler."""
    x = V[np.arange(V.shape[0]), alloc]
    w = np.concatenate([[inst["v0"]], x])
    cum = list(itertools.accumulate(w.tolist()))
    total = cum[-1]
    m = np.concatenate([[0.0], inst["m"]])
    s1 = s2 = 0.0
    buys = 0
    for _ in range(visits):
        j = bisect.bisect_right(cum, rng.random() * total)
        j = min(j, len(m) - 1)
        g = float(m[j])
        s1 += g
        s2 += g * g
        buys += j > 0
    mean = s1 / visits
    var = max(s2 / visits - mean * mean, 0.0)
    return {"profit": mean, "profit_se": math.sqrt(var / visits), "buy": buys / visits,
            "buy_se": math.sqrt(max(buys / visits * (1 - buys / visits), 0.0) / visits)}


# ------------------------------------------------------------------ Gegenprobe des exakten Lösers durch Vollaufzählung (Knopf in der App)
def enum_check(count: int = 20, n: int = 6, u: int = 3) -> dict:
    """Exaktes Optimum (Dinkelbach plus DP) gegen Vollaufzählung aller Belegungen auf `count` kleinen Zufallsinstanzen (n Artikel, höchstens u Facings je Artikel)."""
    grid = np.indices((u + 1,) * n).reshape(n, -1).T
    csum = grid.sum(axis=1)
    worst, same_alloc, equal = 0.0, 0, 0
    for r in range(count):
        rng = I.stream(C.BASIS, C.P_ENUM, n, r)
        inst = I.gen_mnl(rng, n, flaeche_S(n, 1.5), (0.2, 0.9), 0.3, u=u)
        V = M.mnl_V(inst)
        best, alloc, _ = M.mnl_exact(inst, V)
        g = grid[csum <= inst["S"]]
        xs = np.stack([V[j][g[:, j]] for j in range(n)], axis=1)
        prof = (xs * inst["m"]).sum(axis=1) / (inst["v0"] + xs.sum(axis=1))
        k = int(np.argmax(prof))
        diff = abs(float(prof[k]) - best)
        worst = max(worst, diff)
        equal += diff < 1e-12
        same_alloc += bool(np.array_equal(g[k], alloc))
    return {"instanzen": count, "gleich": int(equal), "gleiche_belegung": int(same_alloc), "groesste_abweichung": worst, "artikel": n}
