"""Orakel-Tests sortimentswahl-demo: jeder Kern wird auf einem ANDEREN Rechenweg nachgerechnet.

Orakel (alle in den Tests selbst geschrieben, nicht aus der Demo importiert):
  * Flächenzuteilung (separable DP): Vollaufzählung mit numpy (n = 5, Familie A und B) und CP-SAT (n = 30; `importorskip("ortools")`);
  * MNL-Optimum (Dinkelbach plus DP): Vollaufzählung aller Belegungen (n = 6 mit u = 3 und n = 8 mit u = 2) und CP-SAT in der Dinkelbach-Schleife
    (n = 12; die Aufzählung prüft die Wurzelsuche, CP-SAT nur die innere Aufgabe);
  * Definition des Gewinns: Simulation einzelner Wahlen gegen die Formel (Band für |z|);
  * Marginal-Greedy gegen die exakte DP (Familie A: gleich, Familie B: Zählung mit Band; Einzelschritt scheitert an H2);
  * „umsatzgeordnet“: klassisches Sortiment gegen Aufzählung aller 2^n Mengen; mit Obergrenze das feste Gegenbeispiel H4;
  * Elastizität β (1 − Kaufanteil) gegen finite Differenz (in test_handbeispiele.py).
Die Handwerte (Brüche) stehen in test_handbeispiele.py."""

import itertools
import math

import numpy as np
import pytest
from conftest import mini_mnl, mini_sep

import srt_constants as C
import srt_experiments as X
import srt_instance as I
import srt_mnl as M
import srt_rng
import srt_sep as S


# ------------------------------------------------------------------ Orakel Reiter 1
def _oracle_sep(inst):
    """Vollaufzählung: je Artikel die zulässigen Stufen (0 oder l..u), Deckungsbeitrag m a s^beta mit einfachem `**`."""
    n, cap = inst["n"], inst["S"]
    stufen = [[0] + list(range(int(inst["l"][i]), int(inst["u"][i]) + 1)) for i in range(n)]
    wert = [np.array([0.0 if s == 0 else inst["m"][i] * inst["a"][i] * s ** inst["beta"][i] for s in stufen[i]]) for i in range(n)]
    best = 0.0
    for idx in itertools.product(*[range(len(s)) for s in stufen]):
        if sum(stufen[i][k] for i, k in enumerate(idx)) <= cap:
            best = max(best, sum(float(wert[i][k]) for i, k in enumerate(idx)))
    return best


@pytest.mark.parametrize("family", ["A", "B"])
def test_separable_dp_stimmt_mit_vollaufzaehlung_ueberein(family):
    for seed in range(25):
        inst = mini_sep(seed, n=4, family=family, tight=(0.3, 0.5, 0.7)[seed % 3], beta=(0.2, 1.2))
        opt, alloc = S.dp_alloc(S.tables(inst), inst["S"])
        assert opt == pytest.approx(_oracle_sep(inst), rel=1e-12), (family, seed)
        assert alloc.sum() <= inst["S"]
        assert all(a == 0 or inst["l"][i] <= a <= inst["u"][i] for i, a in enumerate(alloc))
        assert S.value(S.tables(inst), alloc) == pytest.approx(opt, rel=1e-12)


def test_separable_dp_stimmt_mit_cpsat_ueberein():
    cp_model = pytest.importorskip("ortools.sat.python.cp_model")
    for seed in range(8):
        inst = mini_sep(seed, n=30, family="B" if seed % 2 else "A", tight=0.5, beta=(0.1, 1.0))
        n, cap = inst["n"], inst["S"]
        model = cp_model.CpModel()
        x, obj, weight = {}, [], []
        for i in range(n):
            stufen = [0] + list(range(int(inst["l"][i]), int(inst["u"][i]) + 1))
            for s in stufen:
                x[i, s] = model.NewBoolVar(f"x{i}_{s}")
                obj.append(int(round(1e6 * (0.0 if s == 0 else inst["m"][i] * inst["a"][i] * s ** inst["beta"][i]))) * x[i, s])
                weight.append(s * x[i, s])
            model.Add(sum(x[i, s] for s in stufen) == 1)
        model.Add(sum(weight) <= cap)
        model.Maximize(sum(obj))
        solver = cp_model.CpSolver()
        solver.parameters.num_workers = 1
        solver.parameters.max_time_in_seconds = 30
        assert solver.Solve(model) == cp_model.OPTIMAL
        opt, _ = S.dp_alloc(S.tables(inst), cap)
        assert opt == pytest.approx(solver.ObjectiveValue() / 1e6, abs=n * 1e-6), seed


# ------------------------------------------------------------------ Orakel Reiter 2
def _oracle_mnl(inst, u):
    """Vollaufzählung aller Belegungen mit 0..u Facings je Artikel und Summe höchstens S; V = v s^beta mit einfachem `**`."""
    n = inst["n"]
    grid = np.indices((u + 1,) * n).reshape(n, -1).T
    grid = grid[grid.sum(axis=1) <= inst["S"]]
    x = inst["v"][None, :] * np.where(grid > 0, np.maximum(grid, 1) ** inst["beta"][None, :], 0.0)
    gewinn = (x * inst["m"]).sum(axis=1) / (inst["v0"] + x.sum(axis=1))
    k = int(np.argmax(gewinn))
    return float(gewinn[k]), grid[k]


@pytest.mark.parametrize("n,u,sfac", [(6, 3, 1.5), (8, 2, 1.0), (8, 2, 1.5)])
def test_mnl_loeser_stimmt_mit_vollaufzaehlung_ueberein(n, u, sfac):
    for seed in range(20):
        inst = mini_mnl(seed, n=n, sfac=sfac, u=u, q0=(0.1, 0.3, 0.7)[seed % 3], m_rng=(0.3, 1.5) if seed % 5 else (1.0, 1.0))
        best, alloc, steps = M.mnl_exact(inst)
        soll, belegung = _oracle_mnl(inst, u)
        assert best == pytest.approx(soll, rel=1e-9, abs=1e-12), (n, u, seed)
        assert steps <= 8
        assert M.profit(inst, M.mnl_V(inst), alloc) == pytest.approx(best, rel=1e-12)       # die gefundene Belegung erreicht den Wert wirklich
        if seed % 5:   # bei gleichen Margen kann es mehrere beste Belegungen geben
            assert alloc.tolist() == belegung.tolist() or best == pytest.approx(soll, rel=1e-12)


def test_mnl_loeser_stimmt_mit_cpsat_in_der_dinkelbach_schleife_ueberein():
    cp_model = pytest.importorskip("ortools.sat.python.cp_model")
    scale = 10 ** 6

    def innere(coef, cap):
        n, u1 = coef.shape
        model = cp_model.CpModel()
        x = {(j, s): model.NewBoolVar(f"x{j}_{s}") for j in range(n) for s in range(u1)}
        for j in range(n):
            model.Add(sum(x[j, s] for s in range(u1)) == 1)
        model.Add(sum(s * x[j, s] for j in range(n) for s in range(u1)) <= cap)
        model.Maximize(sum(int(round(scale * coef[j, s])) * x[j, s] for j in range(n) for s in range(u1)))
        solver = cp_model.CpSolver()
        solver.parameters.num_workers = 1
        assert solver.Solve(model) == cp_model.OPTIMAL
        return np.array([[s for s in range(u1) if solver.Value(x[j, s])][0] for j in range(n)])

    for seed in range(6):
        inst = mini_mnl(seed, n=12, sfac=1.75, u=5, q0=0.3)
        V = inst["v"][:, None] * np.maximum(np.arange(6), 1)[None, :] ** inst["beta"][:, None]
        V[:, 0] = 0.0
        lam = 0.0
        for _ in range(30):
            alloc = innere((inst["m"][:, None] - lam) * V, inst["S"])
            x = V[np.arange(12), alloc]
            neu = float((inst["m"] * x).sum() / (inst["v0"] + x.sum()))
            if neu <= lam + 1e-9:
                break
            lam = neu
        best, _, _ = M.mnl_exact(inst)
        assert best == pytest.approx(lam, rel=1e-5), seed


def test_formel_gegen_simulation_einzelner_wahlen():
    """Definition des Gewinns: Mittel von 20 000 simulierten Besuchen gegen die Formel, |z| im Band (Anteil über 2 unter 10 %, größter unter 4)."""
    zs = []
    for seed in range(15):
        inst = mini_mnl(seed, n=8, sfac=1.5, u=4, q0=0.3)
        V = M.mnl_V(inst)
        _, opt, _ = M.mnl_exact(inst)
        for k, alloc in enumerate((opt, M.ref_plan(8, inst["S"], 4))):
            sim = X.simulate(inst, V, alloc, 20000, srt_rng.SplitMix64(1000 + 10 * seed + k))
            zs.append((sim["profit"] - M.profit(inst, V, alloc)) / sim["profit_se"])
            zk = (sim["buy"] - M.buy_share(inst, V, alloc)) / sim["buy_se"]
            assert abs(zk) < 4
    zs = np.array(zs)
    assert np.abs(zs).max() < 4
    assert (np.abs(zs) > 2).mean() < 0.10


# ------------------------------------------------------------------ Marginal-Greedy
def test_greedy_mit_spruengen_ist_in_familie_a_exakt():
    n_exact = 0
    for seed in range(100):
        inst = mini_sep(seed, n=6 + seed % 5, family="A", tight=(0.3, 0.5, 0.7)[seed % 3], beta=(0.1, 1.0))
        tb = S.tables(inst)
        opt, _ = S.dp_alloc(tb, inst["S"])
        for al in (S.h_marginal(inst, tb), S.h_marginal_einzel(inst, tb)):
            assert S.value(tb, al) == pytest.approx(opt, rel=1e-12), seed
        n_exact += 1
    assert n_exact == 100


def test_greedy_in_familie_b_zaehlung_mit_band():
    exakt = einzel = 0
    for seed in range(100):
        inst = mini_sep(seed, n=6 + seed % 5, family="B", tight=(0.3, 0.5, 0.7)[seed % 3], beta=(0.1, 1.0))
        tb = S.tables(inst)
        opt, _ = S.dp_alloc(tb, inst["S"])
        exakt += math.isclose(S.value(tb, S.h_marginal(inst, tb)), opt, rel_tol=1e-12)
        einzel += math.isclose(S.value(tb, S.h_marginal_einzel(inst, tb)), opt, rel_tol=1e-12)
    assert 80 <= exakt <= 99, exakt      # mit Sprüngen meist, aber nicht immer exakt (gefroren: rund 92 %)
    assert einzel <= 20, einzel          # Einzelschritt scheitert an der Mindestpräsentation


def test_greedy_einzelschritt_scheitert_an_h2():
    h = ev_h2()
    assert h["value"]["Marginal-Greedy, Einzelschritt"] < h["value"]["Optimum"]


def ev_h2():
    import srt_evaluation as ev
    return ev.hand_flaeche("h2")


# ------------------------------------------------------------------ „umsatzgeordnet“ im klassischen Sortiment
def _klassisch(inst_v, rev, v0, cap=None):
    """(beste Menge, beste umsatzgeordnete Menge) durch Aufzählung aller 2^n Mengen; Gewinn Summe rev*v / (v0 + Summe v)."""
    n = len(inst_v)
    best = 0.0
    for mask in range(1, 2 ** n):
        s = [j for j in range(n) if mask >> j & 1]
        if cap is not None and len(s) > cap:
            continue
        best = max(best, sum(rev[j] * inst_v[j] for j in s) / (v0 + sum(inst_v[j] for j in s)))
    order = sorted(range(n), key=lambda j: -rev[j])
    spitze = max(sum(rev[j] * inst_v[j] for j in order[:k]) / (v0 + sum(inst_v[j] for j in order[:k])) for k in range(1, (cap or n) + 1))
    return best, spitze


def test_umsatzgeordnet_ohne_grenze_ist_optimal_gegen_aufzaehlung():
    gegenfaelle = 0
    for r in range(60):
        rng = I.stream(C.BASIS, 902, r)
        v = I.lognormal(rng, 0.7, 8)
        rev = I.uniform(rng, 0.3, 1.5, 8)
        best, spitze = _klassisch(v, rev, 0.3 * float(v.sum()))
        gegenfaelle += spitze < best - 1e-12
    assert gegenfaelle == 0


def test_umsatzgeordnet_mit_obergrenze_hat_gegenfaelle_und_stimmt_mit_der_gefrorenen_zaehlung():
    gegen = 0
    for r in range(60):
        rng = I.stream(C.BASIS, C.P_KLASSISCH, 8, r)        # derselbe Strom wie die Messung (srt_experiments.klassisch_rows)
        v = I.lognormal(rng, 0.7, 8)
        rev = I.uniform(rng, 0.3, 1.5, 8)
        I.integers(rng, 1, 4, 8)
        best, spitze = _klassisch(v, rev, 0.3 * float(v.sum()), cap=2)
        gegen += spitze < best - 1e-12
    rows = X.klassisch_rows(8, 60)
    assert rows["K|2"]["nicht_optimal"] == gegen and rows["K|None"]["nicht_optimal"] == 0
    assert gegen > 0


def test_h4_ist_das_feste_gegenbeispiel_fuer_umsatzgeordnet():
    rev, att = [8, 5, 4, 2], [5, 1, 4, 3]
    best, spitze = _klassisch(att, rev, 7, cap=2)
    assert best == pytest.approx(7 / 2) and spitze == pytest.approx(45 / 13) and spitze < best
    best, spitze = _klassisch(att, rev, 7)
    assert best == pytest.approx(61 / 17) and spitze == pytest.approx(best)


# ------------------------------------------------------------------ Aufzählung in der App
def test_enum_check_der_app_gleich_in_allen_instanzen():
    res = X.enum_check(8, 5, 3)
    assert res["gleich"] == res["instanzen"] == 8 and res["groesste_abweichung"] < 1e-12
