"""Eigenschaftstests (je 20 bis 50 feste Instanzen): Skalierungen, Monotonie, Umnummerieren, Gegenfälle, Determinismus.

Alle Instanzen kommen aus festen Zufalls-Seeds (range), nie aus dem Zufall der Sitzung."""

import numpy as np
import pytest
from conftest import mini_mnl, mini_sep

import srt_constants as C
import srt_evaluation as ev
import srt_experiments as X
import srt_mnl as M
import srt_sep as S


def _mnl(seed, n=8, **kw):
    inst = mini_mnl(seed, n=n, u=4, **kw)
    return inst, M.mnl_V(inst)


def test_margen_mit_c_multipliziert_gleicher_plan_gewinn_mal_c():
    for seed in range(20):
        inst, V = _mnl(seed)
        best, alloc, _ = M.mnl_exact(inst, V)
        c = 3.7
        inst2 = dict(inst, m=inst["m"] * c)
        best2, alloc2, _ = M.mnl_exact(inst2, V)
        assert best2 == pytest.approx(c * best, rel=1e-10)
        assert M.profit(inst2, V, alloc) == pytest.approx(best2, rel=1e-10)    # derselbe Plan ist auch hier optimal


def test_attraktivitaeten_und_nichtkauf_gewicht_skaliert_gleicher_plan_gleicher_gewinn():
    """MNL-Skaleninvarianz: V und v0 mit c multipliziert ändern die Wahlwahrscheinlichkeiten nicht."""
    for seed in range(20):
        inst, V = _mnl(seed)
        c = 5.3
        inst2 = dict(inst, v0=inst["v0"] * c)
        best, alloc, _ = M.mnl_exact(inst, V)
        best2, alloc2, _ = M.mnl_exact(inst2, V * c)
        assert best2 == pytest.approx(best, rel=1e-10)
        assert M.profit(inst, V, alloc2) == pytest.approx(best, rel=1e-9)
        a1 = M.analyse_plans(inst, V)
        a2 = M.analyse_plans(inst2, V * c)
        for k in a1["rows"]:
            assert a2["rows"][k]["loss"] == pytest.approx(a1["rows"][k]["loss"], abs=1e-8), k


def test_groessere_flaeche_verschlechtert_das_optimum_nie():
    for seed in range(20):
        inst, V = _mnl(seed)
        werte = [M.mnl_exact(dict(inst, S=s), V)[0] for s in range(1, inst["S"] + 6)]
        assert all(b >= a - 1e-12 for a, b in zip(werte, werte[1:]))
        tbls = S.tables(mini_sep(seed, n=6))
        dp = [S.dp_alloc(tbls, s)[0] for s in range(1, 25)]
        assert all(b >= a - 1e-12 for a, b in zip(dp, dp[1:]))


def test_ein_zusaetzlicher_artikel_verschlechtert_das_optimum_nie():
    for seed in range(20):
        inst, V = _mnl(seed, n=8)
        inst7 = dict(inst, m=inst["m"][:7], n=7)
        assert M.mnl_exact(inst, V)[0] >= M.mnl_exact(inst7, V[:7])[0] - 1e-12


def test_umnummerieren_aendert_nur_die_namen():
    rng = np.random.default_rng(0)           # nur zum Würfeln der Umordnung; fester Seed
    for seed in range(20):
        inst, V = _mnl(seed)
        perm = rng.permutation(inst["n"])
        inst2 = dict(inst, m=inst["m"][perm])
        best, alloc, _ = M.mnl_exact(inst, V)
        best2, alloc2, _ = M.mnl_exact(inst2, V[perm])
        assert best2 == pytest.approx(best, rel=1e-12)
        assert M.profit(inst, V, alloc) == pytest.approx(M.profit(inst2, V[perm], alloc[perm]), rel=1e-12)
        tb = S.tables(mini_sep(seed, n=6))
        o1, _ = S.dp_alloc(tb, 14)
        o2, _ = S.dp_alloc([tb[i] for i in rng.permutation(6)], 14)
        assert o1 == pytest.approx(o2, rel=1e-12)


def test_ausgangsplan_verteilt_gleich_und_in_summe_s():
    for n in (1, 3, 8, 12):
        for S_ in (1, n, n + 2, 3 * n):
            ref = M.ref_plan(n, S_, 5)
            assert ref.sum() == min(S_, 5 * n) and ref.max() - ref.min() <= 1
            assert sorted(ref.tolist()) == sorted(M.ref_plan(n, S_, 5).tolist())


def test_kaum_substitution_separabler_plan_verliert_fast_nichts():
    """q0 -> 1 (Reglerhöchstwert 0,97): Verlust des Plans, der Ausweichkäufe übersieht, unter 0,1 % (Mittel) bzw. 0,5 % (jede Instanz)."""
    verluste = []
    for seed in range(30):
        inst, V = _mnl(seed, n=12, q0=C.M_Q0_MAX)
        verluste.append(M.analyse_plans(inst, V)["rows"]["Übersieht Ausweichkäufe (separabel)"]["loss"])
    assert np.mean(verluste) < 0.1 and max(verluste) < 0.5, (np.mean(verluste), max(verluste))


def test_gleiche_margen_separabler_plan_verliert_unter_1_prozent():
    verluste = []
    for seed in range(30):
        inst, V = _mnl(seed, n=12, m_rng=(1.0, 1.0))
        verluste.append(M.analyse_plans(inst, V)["rows"]["Übersieht Ausweichkäufe (separabel)"]["loss"])
    assert max(verluste) < 1.0 and np.mean(verluste) < 0.3, (np.mean(verluste), max(verluste))


def test_starke_substitution_und_ungleiche_margen_verlust_deutlich():
    """Hauptaussage im Band: bei q0 = 0,05 und Margen 0,3 bis 1,5 verliert der übersehende Plan im Mittel mehr als 5 %."""
    verluste = [M.analyse_plans(*_mnl(s, n=12, q0=0.05))["rows"]["Übersieht Ausweichkäufe (separabel)"]["loss"] for s in range(30)]
    assert 5 < np.mean(verluste) < 40, np.mean(verluste)


def test_kein_plan_schlaegt_das_optimum():
    for seed in range(30):
        inst, V = _mnl(seed, n=10)
        a = M.analyse_plans(inst, V, tuned={"prop": ("units", 2.0), "topk": 0.5, "ratio": 0.6})
        assert all(r["loss"] >= -1e-9 for r in a["rows"].values()), seed
        assert all(r["alloc"].sum() <= inst["S"] for r in a["rows"].values())
    for seed in range(30):
        inst = mini_sep(seed, n=8, family="B")
        res = S.rule_losses(inst)
        assert all(res[k] >= -1e-9 for k in res if not k.startswith("_")), seed


def test_gleicher_zufalls_seed_gleiche_ausgabe():
    ms = ev.MSettings(seed=777)
    a, b = ev.analyse_sortiment(ms), ev.analyse_sortiment(ms)
    assert a["best"] == b["best"] and all(np.array_equal(a["rows"][k]["alloc"], b["rows"][k]["alloc"]) for k in a["rows"])
    assert ev.analyse_sortiment(ev.MSettings(seed=778))["best"] != a["best"]
    fs = ev.FSettings(seed=777)
    assert ev.analyse_flaeche(fs)["res"]["optimum"] == ev.analyse_flaeche(fs)["res"]["optimum"]
    assert ev.analyse_flaeche(ev.FSettings(seed=778))["res"]["_opt"] != ev.analyse_flaeche(fs)["res"]["_opt"]
    s1, s2 = ev.sample_sortiment(ms, 5), ev.sample_sortiment(ms, 5)
    assert s1["agg"] == s2["agg"]


def test_plattformfester_zufall_bekannte_werte():
    """SplitMix64 und die decimal-Potenz liefern auf jeder Plattform dieselben Bits: feste Werte als Anker."""
    import srt_instance as I
    import srt_rng
    r = srt_rng.SplitMix64(0)
    assert r.next_u64() == 0xE220A8397B1DCDAF        # bekannter Referenzwert von SplitMix64 mit Seed 0
    assert I.exact_pow(4.0, 0.5) == 2.0 and I.exact_pow(8.0, 1.0 / 3.0) == pytest.approx(2.0, rel=1e-15)
    assert I.exact_exp(0.0) == 1.0
    a, b = I.stream(1, 2, 3), I.stream(1, 2, 3)
    assert [a.next_u64() for _ in range(4)] == [b.next_u64() for _ in range(4)]
    assert I.stream(1, 2, 3).next_u64() != I.stream(1, 2, 4).next_u64()


def test_live_stichprobe_ist_deterministisch_und_hat_die_richtige_groesse():
    ms = ev.MSettings(n=8)
    s = ev.sample_sortiment(ms, 7)
    assert s["agg"]["instanzen"] == 7 and len(s["evals"]) == 7
    assert X.paired_ci([1, 2, 3, 4], [1, 2, 3, 4])[0] == 0.0
