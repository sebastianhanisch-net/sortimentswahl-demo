"""Zweigtests: Jede Regel weicht auf mindestens einer Instanz von jeder Nachbarvariante ab (sonst wäre ein Zweig toter Code oder die Variante
nur ein Umbenennen); die erwarteten Gleichheiten sind eigene Tests."""

import itertools

import numpy as np
import pytest
from conftest import mini_mnl, mini_sep

import srt_constants as C
import srt_mnl as M
import srt_sep as S


def _plaene_flaeche(family):
    out = []
    for seed in range(40):
        inst = mini_sep(seed, n=10, family=family, tight=(0.3, 0.5, 0.7)[seed % 3], beta=((0.1, 0.3), (0.3, 0.6), (0.6, 1.0))[seed % 3])
        tb = S.tables(inst)
        plans = {"opt": S.dp_alloc(tb, inst["S"])[1], "prop": S.h_prop(inst), "prop_profit": S.h_prop(inst, "profit", 2.0), "ratio": S.h_ratio(inst),
                 "ratio_025": S.h_ratio(inst, 0.25), "greedy": S.h_marginal(inst, tb), "einzel": S.h_marginal_einzel(inst, tb)}
        out.append((inst, tb, plans))
    return out


def _weicht_ab(plaene, a, b):
    return any(not np.array_equal(p[a], p[b]) for _, _, p in plaene)


def test_flaeche_jede_regel_weicht_von_jeder_nachbarin_ab_familie_a():
    plaene = _plaene_flaeche("A")
    for a, b in itertools.combinations(("opt", "prop", "prop_profit", "ratio", "ratio_025"), 2):
        assert _weicht_ab(plaene, a, b), (a, b)


def test_flaeche_greedy_weicht_von_den_regeln_ab_aber_nicht_vom_optimum_in_familie_a():
    plaene = _plaene_flaeche("A")
    assert _weicht_ab(plaene, "greedy", "prop") and _weicht_ab(plaene, "greedy", "ratio")
    for inst, tb, p in plaene:       # Wert gleich (die Belegung darf bei Gleichstand abweichen)
        assert S.value(tb, p["greedy"]) == pytest.approx(S.value(tb, p["opt"]), rel=1e-12)
        assert S.value(tb, p["einzel"]) == pytest.approx(S.value(tb, p["opt"]), rel=1e-12)


def test_flaeche_familie_b_greedy_weicht_vom_optimum_und_einzelschritt_vom_sprung_ab():
    plaene = _plaene_flaeche("B")
    assert any(S.value(tb, p["greedy"]) < S.value(tb, p["opt"]) - 1e-9 for _, tb, p in plaene)
    assert any(S.value(tb, p["einzel"]) < S.value(tb, p["greedy"]) - 1e-9 for _, tb, p in plaene)


def test_flaeche_proportional_standard_und_abgestimmt_unterscheiden_sich():
    plaene = _plaene_flaeche("A")
    assert _weicht_ab(plaene, "prop", "prop_profit")
    assert any(not np.array_equal(S.h_ratio(i, 1.0), S.h_ratio(i, 0.25)) for i, _, _ in plaene)


def _plaene_mnl(q0=0.3, m_rng=(0.3, 1.5)):
    out = []
    for seed in range(40):
        inst = mini_mnl(seed, n=12, sfac=1.75, u=5, q0=q0, m_rng=m_rng)
        V = M.mnl_V(inst)
        ref = M.ref_plan(12, inst["S"], 5)
        plans = {"opt": M.mnl_exact(inst, V)[1], "ref": ref, "sep": M.separable_plan(inst, V, ref)[0], "rec": M.recalibrated_plan(inst, V, ref)[0],
                 **{k: v for k, v in M.rule_plans(inst, V, ref).items()}, "topk_half": M.plan_topk_prop(inst, V, ref, 0.5)}
        out.append((inst, V, plans))
    return out


def test_mnl_jede_variante_weicht_von_jeder_nachbarin_ab():
    plaene = _plaene_mnl()
    for a, b in itertools.combinations(("opt", "ref", "sep", "rec", "prop", "topk_half", "ratio"), 2):
        assert _weicht_ab(plaene, a, b), (a, b)


def test_mnl_nachkalibrieren_wiederholt_den_plan_hoechstens_zehn_runden():
    for seed in range(20):
        inst = mini_mnl(seed, n=12, sfac=1.75, u=5)
        V = M.mnl_V(inst)
        alloc, rounds = M.recalibrated_plan(inst, V, M.ref_plan(12, inst["S"], 5))
        assert 1 <= rounds <= M.MAX_ROUNDS and alloc.sum() <= inst["S"]


def test_mnl_gleiche_margen_separabel_und_optimum_meist_gleich_und_ohne_nennenswerten_verlust():
    plaene = _plaene_mnl(m_rng=(1.0, 1.0))
    gleich = sum(np.array_equal(p["sep"], p["opt"]) for _, _, p in plaene)
    assert gleich >= 10
    for inst, V, p in plaene:
        assert M.loss_pct(inst, V, p["sep"], M.profit(inst, V, p["opt"])) < 1.0


def test_mnl_kaum_substitution_separabel_gleich_dem_optimum_im_wert():
    plaene = _plaene_mnl(q0=0.97)
    for inst, V, p in plaene:
        assert M.loss_pct(inst, V, p["sep"], M.profit(inst, V, p["opt"])) < 0.5


def test_mnl_topk_mit_allen_artikeln_ist_proportional_zum_absatz():
    for seed in range(10):
        inst = mini_mnl(seed, n=12, sfac=1.75, u=5)
        V = M.mnl_V(inst)
        ref = M.ref_plan(12, inst["S"], 5)
        assert np.array_equal(M.plan_topk_prop(inst, V, ref, 1.0), M.plan_prop(inst, V, ref, "units", 1.0))


def test_einzelexperiment_haengt_vom_ausgangsplan_ab():
    """Das Einzelexperiment wird um den Ausgangsplan gemessen: ein anderer Plan drumherum gibt eine andere Tabelle und manchmal einen anderen Plan."""
    plaene = _plaene_mnl()
    anders = sum(not np.array_equal(M.separable_plan(inst, V, p["ref"])[0], M.separable_plan(inst, V, p["opt"])[0]) for inst, V, p in plaene)
    assert anders >= 5
    inst, V, p = plaene[0]
    assert not np.allclose(M.separable_tables(inst, V, p["ref"]), M.separable_tables(inst, V, p["opt"]))
