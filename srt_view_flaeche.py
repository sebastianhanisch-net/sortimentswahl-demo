"""Reiter 1: Fläche zuteilen (ohne Kundenwahl). Experimente E1 (welche Faustregel wann) und E2 (braucht man einen Löser)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

import srt_constants as C
import srt_evaluation as E
import srt_frozen as F
import srt_visualization as V
from srt_evaluation import FSettings
from srt_frozen import fmt

PCT = st.column_config.NumberColumn(format="%.1f %%")
PCT2 = st.column_config.NumberColumn(format="%.2f %%")


@st.cache_data(show_spinner=False)
def _analysis(fs: FSettings):
    return E.analyse_flaeche(fs)


@st.cache_data(show_spinner=False)
def _sample(fs: FSettings):
    return E.sample_flaeche(fs)


@st.cache_data(show_spinner=False)
def _hand(which: str):
    return E.hand_flaeche(which)


def _alloc_text(names, alloc) -> str:
    return ", ".join(f"{n} {int(a)}" for n, a in zip(names, alloc))


def render_hand(which: str, key: str):
    """Ein Handbeispiel: Tabelle der Deckungsbeiträge, Pläne und Verluste (von Hand nachrechenbar)."""
    h = _hand(which)
    names = h["names"]
    width = max(len(t) for t in h["tables"].values())
    rows = []
    for n in names:
        t = h["tables"][n]
        rows.append({"Artikel": n, **{f"{s} Facings": ("nicht führbar" if (s < len(t) and t[s] is None and s > 0) else (t[s] if s < len(t) else "")) for s in range(width)}})
    st.markdown(f"**Deckungsbeitrag je Facing-Zahl** (Fläche S = {h['S']} Facings):")
    st.dataframe(pd.DataFrame(rows).astype(str), hide_index=True, width="stretch", key=f"hand_tab_{key}")
    plan_rows = [{"Plan": k, "Facings": _alloc_text(names, h["alloc"][k]), "Deckungsbeitrag": h["value"][k], "Verlust": h["loss"][k]} for k in h["alloc"]]
    st.dataframe(pd.DataFrame(plan_rows), hide_index=True, width="stretch", key=f"hand_plan_{key}",
                 column_config={"Deckungsbeitrag": st.column_config.NumberColumn(format="%.0f"), "Verlust": PCT})
    g = h["loss"]["Marginal-Greedy mit Sprüngen"]
    if g > 1e-9:
        st.warning(f"Der Marginal-Greedy mit Sprüngen verliert hier {fmt(g)} % des Optimums ({fmt(h['value']['Marginal-Greedy mit Sprüngen'], 0)} gegen {fmt(h['opt'], 0)}).")
    else:
        st.success(f"Der Marginal-Greedy nimmt die fünf größten Zuwächse und trifft das Optimum ({fmt(h['opt'], 0)}); die Faustregeln verlieren "
                   f"{fmt(h['loss']['proportional zum Gewinn bei einem Facing'])} % (proportional) bzw. {fmt(h['loss']['Marge je Fläche zuerst'])} % (Marge je Fläche zuerst).")


def render_result(fs: FSettings):
    st.markdown("## 🎯 Ergebnis")
    if fs.quelle != "zufall":
        st.caption(f"Handbeispiel statt Zufallsinstanz: die Regler Artikelzahl, Krümmung, Mindestpräsentation und Fläche gelten hier nicht (Zahlen von Hand nachrechenbar).")
        render_hand(fs.quelle, "main")
        return
    a = _analysis(fs)
    inst, res = a["inst"], a["res"]
    labels = [f"A{i + 1}" for i in range(inst["n"])]
    rules = ("prop_std", "prop_abg", "ratio_std", "ratio_abg", "greedy", "greedy_einzel")
    best_rule = min((r for r in rules if r.startswith(("prop", "ratio"))), key=lambda r: res[r])
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Fläche", f"{inst['S']} Facings", delta=f"{inst['n']} Artikel", delta_color="off")
    m2.metric("Optimum (Deckungsbeitrag)", fmt(res["_opt"], 1), delta="exakt per DP", delta_color="off")
    m3.metric("Beste einfache Regel", f"{fmt(res[best_rule], 1)} % Verlust", delta=E.FLAECHE_RULE_LABEL[best_rule], delta_color="off")
    gk = "greedy" if fs.greedy == "sprung" else "greedy_einzel"
    m4.metric(f"Marginal-Greedy ({C.F_GREEDY_LABEL[fs.greedy]})", f"{fmt(res[gk], 1)} % Verlust", delta=f"{fmt(res['_opt'] - res['_opt'] * (1 - res[gk] / 100), 1)} Deckungsbeitrag weniger", delta_color="inverse")
    rows = [{"Plan": E.FLAECHE_RULE_LABEL[k], "Verlust": res[k]} for k in ("optimum", *rules)]
    plans = res["_plans"]
    chart = {"Optimum": plans["optimum"], "Proportional (abgestimmt)": plans["prop_abg"], "Marge je Fläche (abgestimmt)": plans["ratio_abg"],
             f"Marginal-Greedy ({C.F_GREEDY_LABEL[fs.greedy]})": plans[gk]}
    colors = {"Optimum": C.COLOR_OPT, "Proportional (abgestimmt)": C.COLOR_RULE, "Marge je Fläche (abgestimmt)": C.COLOR_SEP, f"Marginal-Greedy ({C.F_GREEDY_LABEL[fs.greedy]})": C.COLOR_ALT}
    st.plotly_chart(V.fig_facings(labels, chart, colors, title="Facings je Artikel (eine Zufallsinstanz)"), width="stretch", key="f_main_chart")
    st.caption("Verlust = Prozent des exakten Optimums derselben Instanz, in Deckungsbeitrag. Abgestimmte Fassungen: Einstellung aus der gefrorenen Tabelle (Abstimmung auf eigenem Zufallsstrom).")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", column_config={"Verlust": PCT}, key="f_main_table")


def render_e1(fs: FSettings):
    st.markdown("## ❓ E1: Welche Faustregel wann?")
    st.caption("Fragen: Wie viel verliert die Regel gegen das Optimum? Und ändert sich die Rangfolge der Regeln mit der Krümmung β der Absatzkurve?")
    rows_a = {k: F.flaeche_row("A", k) for k in ("klein", "mittel", "gross")}
    if all(rows_a.values()):
        st.plotly_chart(V.fig_rules_by_beta(rows_a), width="stretch", key="f_e1_chart")
    kind, text = E.verdict_flaeche_rangfolge(rows_a["klein"], rows_a["gross"])
    getattr(st, kind)(text)
    row = F.flaeche_row(fs.family, fs.beta)
    kind, text = E.verdict_flaeche_regeln(row, fs.family, fs.beta)
    st.markdown(f"**Gewählte Einstellung:** {C.F_BETA_LABEL[fs.beta]}, {'mit' if fs.mindest else 'ohne'} Mindestpräsentation.")
    getattr(st, kind)(text)
    if row:
        names = {"prop_std": "Proportional (Standard)", "prop_abg": "Proportional (abgestimmt)", "ratio_std": "Marge je Fläche (Standard)", "ratio_abg": "Marge je Fläche (abgestimmt)"}
        table = [{"Regel": names[k], "Mittel": row["regeln"][k]["mean"], "Median": row["regeln"][k]["median"], "95-%-Quantil": row["regeln"][k]["p95"], "größter": row["regeln"][k]["max"]} for k in names]
        st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch", key="f_e1_table",
                     column_config={c: PCT for c in ("Mittel", "Median", "95-%-Quantil", "größter")})
        ab = row["abstimmung"]
        st.caption(f"Abgestimmte Einstellung (Abstimmung auf eigenem Zufallsstrom, {C.F_REPS_ABSTIMMUNG} Instanzen je Zelle): proportional mit "
                   f"{'Gewinn' if ab['prop'][0] == 'profit' else 'Absatz'} hoch {fmt(ab['prop'][1], 2)}, Marge je Fläche mit Füllgrad {fmt(ab['ratio'], 2)}. "
                   f"Alle Verluste sind Mittel über die gefrorene Reihe, Modellannahmen einer erfundenen Filiale.")
    live_sample_flaeche(fs)


def live_sample_flaeche(fs: FSettings):
    st.markdown("**Live-Stichprobe** (30 neue Instanzen mit den Einstellungen der Seitenleiste)")
    if fs.quelle != "zufall":
        st.caption("Beim Handbeispiel nicht verfügbar.")
        return
    if st.button("Stichprobe von 30 Instanzen rechnen", key="f_sample_btn"):
        st.session_state["f_sample_for"] = fs
    if st.session_state.get("f_sample_for") == fs:
        with st.spinner("Rechne 30 Instanzen ..."):
            smp = _sample(fs)
        table = [{"Regel": E.FLAECHE_RULE_LABEL[k], "Mittel": sum(v) / len(v), "größter": max(v)} for k, v in smp.items()]
        st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch", key="f_sample_table", column_config={"Mittel": PCT2, "größter": PCT})
        exact = sum(1 for x in smp["greedy"] if abs(x) < 1e-9)
        st.info(E.compare_sentence("„Marge je Fläche“ (Standard)", smp["ratio_std"], "„proportional“ (Standard)", smp["prop_std"])
                + f". Marginal-Greedy mit Sprüngen: in {exact} von {len(smp['greedy'])} Instanzen exakt.")


def render_e2(fs: FSettings):
    st.markdown("## ❓ E2: Braucht man dafür einen Löser?")
    st.caption("Negativer Befund zuerst: Für die separable Flächenzuteilung reicht ein Greedy, solange keine Mindestpräsentation gilt.")
    rows_a = [F.flaeche_row("A", k) for k in ("klein", "mittel", "gross")]
    rows_b = [F.flaeche_row("B", k) for k in ("klein", "mittel", "gross")]
    kind, text = E.verdict_greedy_headline(rows_a, rows_b)
    getattr(st, kind)(text)
    row = F.flaeche_row(fs.family, fs.beta)
    kind, text = E.verdict_greedy(row, fs.family, fs.beta, fs.greedy)
    st.markdown(f"**Gewählte Einstellung:** {C.F_BETA_LABEL[fs.beta]}, {'mit' if fs.mindest else 'ohne'} Mindestpräsentation, Greedy {C.F_GREEDY_LABEL[fs.greedy]}.")
    getattr(st, kind)(text)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Handbeispiel H1: Greedy exakt** (drei Artikel, fünf Facings, fallende Zuwächse)")
        render_hand("h1", "h1")
    with c2:
        st.markdown("**Handbeispiel H2: Mindestpräsentation bricht den Greedy** (Artikel A erst ab 3 Facings führbar)")
        render_hand("h2", "h2")


def render(fs: FSettings):
    st.markdown("# 🧮 Reiter 1: Fläche zuteilen")
    st.markdown("Ohne Kundenwahl: Jeder Artikel hat eine eigene Absatzkurve (Absatz = a mal Facings hoch β). Gesucht ist die Facing-Zahl je Artikel, die den Deckungsbeitrag maximiert. "
                "Die Kopplung durch Ausweichkäufe kommt in Reiter 2.")
    render_result(fs)
    render_e1(fs)
    render_e2(fs)
