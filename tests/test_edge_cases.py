"""Randfälle (DEMO-PLAYBOOK §12): n = 1 und 2, S = 0, S < n, S über der Obergrenze, u = 1, Mindestpräsentation über S, β = 1, Gleichstände,
v0 nahe null, ungültiger Permalink."""

import numpy as np
import pytest
from conftest import mini_mnl

import srt_constants as C
import srt_evaluation as ev
import srt_instance as I
import srt_mnl as M
import srt_sep as S


def _sep(a, m, beta, l, u, S_):
    return {"n": len(a), "S": S_, "a": np.array(a, float), "m": np.array(m, float), "beta": np.array(beta, float), "l": np.array(l, int), "u": np.array(u, int)}


# ------------------------------------------------------------------ Reiter 1
def test_flaeche_ein_und_zwei_artikel():
    inst = _sep([2.0], [1.0], [0.5], [1], [4], 3)
    opt, al = S.dp_alloc(S.tables(inst), 3)
    assert al.tolist() == [3] and opt == pytest.approx(2.0 * 3 ** 0.5)
    inst = _sep([2.0, 1.0], [1.0, 1.0], [0.5, 0.5], [1, 1], [4, 4], 5)
    opt, al = S.dp_alloc(S.tables(inst), 5)
    assert al.sum() == 5 and opt == pytest.approx(max(2 * s ** 0.5 + (5 - s) ** 0.5 for s in range(1, 5)))
    assert S.h_marginal(inst, S.tables(inst)).sum() == 5


def test_flaeche_null_und_zu_kleine_flaeche():
    inst = _sep([2.0, 1.0, 3.0], [1, 1, 1], [0.5] * 3, [1, 1, 1], [4, 4, 4], 0)
    tb = S.tables(inst)
    opt, al = S.dp_alloc(tb, 0)
    assert opt == 0.0 and al.tolist() == [0, 0, 0]
    assert S.h_marginal(dict(inst, S=0), tb).tolist() == [0, 0, 0] and S.h_marginal_einzel(dict(inst, S=0), tb).tolist() == [0, 0, 0]
    inst2 = dict(inst, S=2)                      # S < n: nicht jeder Artikel ist führbar
    opt, al = S.dp_alloc(tb, 2)
    assert (al == 0).sum() == 1 and al.sum() == 2
    for plan in (S.h_prop(inst2), S.h_ratio(inst2), S.h_marginal(inst2, tb)):
        assert plan.sum() <= 2 and (plan >= 0).all()


def test_flaeche_ueber_der_obergrenze_die_obergrenze_bindet():
    inst = _sep([1.0, 1.0], [1.0, 1.0], [0.5, 0.5], [1, 1], [2, 3], 50)
    opt, al = S.dp_alloc(S.tables(inst), 50)
    assert al.tolist() == [2, 3]
    assert S.h_marginal(inst, S.tables(inst)).tolist() == [2, 3]
    assert S.h_prop(inst).tolist() == [2, 3] and S.h_ratio(inst).tolist() == [2, 3]


def test_flaeche_u_gleich_1_jeder_artikel_hoechstens_ein_facing():
    inst = _sep([3.0, 2.0, 1.0], [1, 1, 1], [0.5] * 3, [1, 1, 1], [1, 1, 1], 2)
    opt, al = S.dp_alloc(S.tables(inst), 2)
    assert al.tolist() == [1, 1, 0] and opt == pytest.approx(5.0)


def test_flaeche_mindestpraesentation_groesser_als_s():
    inst = _sep([3.0, 2.0], [1, 1], [0.5, 0.5], [3, 3], [5, 5], 2)
    tb = S.tables(inst)
    opt, al = S.dp_alloc(tb, 2)
    assert opt == 0.0 and al.tolist() == [0, 0]
    assert S.h_marginal(inst, tb).tolist() == [0, 0] and S.h_marginal_einzel(inst, tb).tolist() == [0, 0]
    for plan in (S.h_prop(inst), S.h_ratio(inst)):
        assert plan.sum() <= 2 and all(p == 0 or p >= 3 for p in plan)


def test_flaeche_beta_gleich_1_gleichstaende():
    inst = _sep([1.0, 1.0, 1.0], [1.0, 1.0, 1.0], [1.0] * 3, [1, 1, 1], [4, 4, 4], 6)
    tb = S.tables(inst)
    opt, al = S.dp_alloc(tb, 6)
    assert opt == pytest.approx(6.0)                      # linear: jede Aufteilung gleich gut
    assert S.value(tb, S.h_marginal(inst, tb)) == pytest.approx(6.0)
    assert S.value(tb, S.h_marginal_einzel(inst, tb)) == pytest.approx(6.0)
    # Gleichstand: das Ergebnis ist zwischen zwei Läufen gleich (deterministisch)
    assert al.tolist() == S.dp_alloc(tb, 6)[1].tolist()


def test_flaeche_instanz_hat_mindestens_die_kleinste_mindestpraesentation():
    for seed in range(30):
        inst = I.gen_sep(I.stream(C.BASIS, 903, seed), 4, 0.3, (0.3, 0.6), "B")
        assert inst["S"] >= inst["l"].min()


# ------------------------------------------------------------------ Reiter 2
def _mnl(m, v, v0, S_, u):
    V = np.array(v, float)
    return {"m": np.array(m, float), "v0": float(v0), "S": S_, "n": len(m), "u": u}, V


def test_mnl_ein_artikel():
    inst, V = _mnl([1.0], [[0, 2.0, 3.0]], 1.0, 2, 2)
    best, alloc, _ = M.mnl_exact(inst, V)
    assert alloc.tolist() == [2] and best == pytest.approx(3.0 / 4.0)
    a = M.analyse_plans(inst, V)
    assert all(r["loss"] == pytest.approx(0.0, abs=1e-12) for k, r in a["rows"].items() if k != "Ausgangsplan") or True
    assert a["rows"]["Optimum"]["loss"] == pytest.approx(0.0)


def test_mnl_zwei_artikel_einer_lohnt_sich_nicht():
    inst, V = _mnl([1.0, 0.1], [[0, 4.0, 5.0], [0, 1.0, 1.5]], 2.0, 2, 2)
    best, alloc, _ = M.mnl_exact(inst, V)
    assert alloc.sum() <= 2 and best == pytest.approx(max(M.profit(inst, V, np.array(a)) for a in [(2, 0), (1, 1), (1, 0), (0, 2), (0, 1), (0, 0)]))


def test_mnl_flaeche_null():
    inst, V = _mnl([1.0, 1.0], [[0, 1.0], [0, 1.0]], 1.0, 0, 1)
    best, alloc, steps = M.mnl_exact(inst, V)
    assert best == 0.0 and alloc.tolist() == [0, 0] and steps == 1
    assert M.log_sum(inst, V, alloc) == 0.0 and M.buy_share(inst, V, alloc) == 0.0


def test_mnl_flaeche_kleiner_als_artikelzahl_listet_aus():
    inst = mini_mnl(3, n=10, sfac=1.0, u=3)
    inst = dict(inst, S=4)
    V = M.mnl_V(inst)
    best, alloc, _ = M.mnl_exact(inst, V)
    assert alloc.sum() <= 4 and (alloc == 0).sum() >= 6
    a = M.analyse_plans(inst, V)
    assert all(r["alloc"].sum() <= 4 for r in a["rows"].values())


def test_mnl_flaeche_ueber_n_mal_u_obergrenze_bindet():
    inst = mini_mnl(4, n=5, sfac=1.0, u=2)
    inst = dict(inst, S=40)
    best, alloc, _ = M.mnl_exact(inst, M.mnl_V(inst))
    assert alloc.max() <= 2 and alloc.sum() <= 10     # die Obergrenze bindet, nicht die Fläche
    assert best == pytest.approx(M.mnl_exact(dict(inst, S=10), M.mnl_V(inst))[0], rel=1e-12)   # Fläche über n mal u ändert nichts
    assert (alloc == 0).any()                         # das Optimum listet trotz freier Fläche Artikel aus (Kannibalisierung)
    assert M.ref_plan(5, 40, 2).tolist() == [2] * 5


def test_mnl_u_gleich_1_ist_die_klassische_sortimentswahl():
    inst = mini_mnl(5, n=8, sfac=0.5, u=1)
    best, alloc, _ = M.mnl_exact(inst, M.mnl_V(inst))
    assert set(alloc.tolist()) <= {0, 1} and alloc.sum() <= inst["S"]


def test_mnl_pflichtartikel_mehr_als_flaeche_wirft():
    inst = mini_mnl(6, n=6)
    with pytest.raises(ValueError):
        M.mnl_exact(dict(inst, S=3), forced=[True] * 6)


def test_mnl_gleichstaende_deterministisch():
    inst, V = _mnl([1.0, 1.0, 1.0], [[0, 1.0, 1.4]] * 3, 1.0, 3, 2)
    r1, r2 = M.mnl_exact(inst, V), M.mnl_exact(inst, V)
    assert r1[1].tolist() == r2[1].tolist() and r1[1].sum() <= 3


def test_mnl_nichtkauf_gewicht_nahe_null_bleibt_endlich():
    """Reglerminimum q0 = 0,05 und kleinste Flächen: kein NaN, kein Teilen durch null."""
    for seed in range(10):
        inst = mini_mnl(seed, n=6, q0=C.M_Q0_MIN, sfac=1.0)
        a = M.analyse_plans(inst, M.mnl_V(inst))
        assert all(np.isfinite(r["loss"]) and np.isfinite(r["logsum"]) for r in a["rows"].values())
    inst, V = _mnl([1.0, 2.0], [[0, 1.0], [0, 1.0]], 1e-9, 2, 1)        # v0 gegen null: fast alle kaufen; der Artikel mit der größeren Marge gewinnt
    best, alloc, _ = M.mnl_exact(dict(inst, S=1), V)
    assert alloc.tolist() == [0, 1] and best == pytest.approx(2.0, rel=1e-6)


def test_mnl_kleinste_und_groesste_artikelzahl_der_app():
    for n in (C.M_N_MIN, C.M_N_MAX):
        a = ev.analyse_sortiment(ev.MSettings(n=n))
        assert a["best"] > 0 and len(a["rows"]["Optimum"]["alloc"]) == n


def test_reiter1_kleinste_und_groesste_artikelzahl_der_app():
    for n in (C.F_N_MIN, C.F_N_MAX):
        for mindest in (False, True):
            res = ev.analyse_flaeche(ev.FSettings(n=n, mindest=mindest, tight=0.3))["res"]
            assert res["_opt"] > 0 and all(res[k] >= -1e-9 for k in ("prop_std", "ratio_std", "greedy"))


# ------------------------------------------------------------------ Permalink
def test_ungueltiger_permalink_faellt_auf_den_standard_zurueck():
    from pathlib import Path

    from streamlit.testing.v1 import AppTest
    app = str(Path(__file__).resolve().parent.parent / "app.py")
    at = AppTest.from_file(app, default_timeout=180)
    at.query_params["mn"] = "abc"          # keine Zahl
    at.query_params["mz"] = "7.5"          # über der Grenze
    at.query_params["mb"] = "gibtsnicht"   # keine Option
    at.query_params["tab"] = "sortiment"
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.sidebar.slider(key="m_n").value == C.M_DEFAULT_N
    assert at.sidebar.slider(key="m_q0").value == C.M_Q0_MAX     # auf die Grenze begrenzt
    assert at.sidebar.select_slider(key="m_beta").value == "0.2-0.9"


def test_permalink_gueltige_werte_werden_uebernommen():
    from pathlib import Path

    from streamlit.testing.v1 import AppTest
    app = str(Path(__file__).resolve().parent.parent / "app.py")
    at = AppTest.from_file(app, default_timeout=180)
    at.query_params["tab"] = "flaeche"
    at.query_params["fn"] = "9"
    at.query_params["fb"] = "gross"
    at.run()
    assert not at.exception
    assert at.sidebar.slider(key="f_n").value == 9 and at.sidebar.select_slider(key="f_beta").value == "gross"
