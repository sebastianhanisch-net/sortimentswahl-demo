"""Reiter 2: Sortiment und Kannibalisierung (MNL). Experimente E3 (Kannibalisierung ignorieren), E4 (Auslisten, Kundschaft), E5 (falsche Annahmen)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

import srt_constants as C
import srt_evaluation as E
import srt_frozen as F
import srt_mnl as M
import srt_visualization as V
from srt_evaluation import MSettings
from srt_frozen import fmt

PCT = st.column_config.NumberColumn(format="%.1f %%")
PCT2 = st.column_config.NumberColumn(format="%.2f %%")
PLAN_COLORS = {"Optimum": C.COLOR_OPT, "Ausgangsplan": C.COLOR_REF, "Übersieht Ausweichkäufe (separabel)": C.COLOR_SEP}


@st.cache_data(show_spinner=False)
def _analysis(ms: MSettings):
    return E.analyse_sortiment(ms)


@st.cache_data(show_spinner=False)
def _sample(ms: MSettings):
    return E.sample_sortiment(ms)


@st.cache_data(show_spinner=False)
def _error_example(ms: MSettings):
    return E.live_error_example(ms)


def _names(ms: MSettings, inst: dict) -> list[str]:
    return list(C.H3_NAMES) if ms.quelle == "h3" else [f"A{i + 1}" for i in range(inst["n"])]


def _labels(names, inst) -> list[str]:
    return [f"{nm} (m {fmt(float(m), 1)})" for nm, m in zip(names, inst["m"])]


def render_result(ms: MSettings, a: dict):
    st.markdown("## 🎯 Ergebnis")
    if ms.quelle == "h3":
        st.caption("Handbeispiel H3 statt Zufallsinstanz: die Regler Artikelzahl, Fläche, β, Nichtkauf-Anteil und Margenspanne gelten hier nicht (Zahlen von Hand nachrechenbar).")
    inst, V_ = a["inst"], a["V"]
    rows = a["rows"]
    opt, sep, ref = rows["Optimum"], rows["Übersieht Ausweichkäufe (separabel)"], rows["Ausgangsplan"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Optimum je Besuch", fmt(opt["profit"], 3), delta=f"{inst['S']} Facings, {inst['n']} Artikel", delta_color="off")
    m2.metric("Verlust, wenn Ausweichkäufe übersehen werden", f"{fmt(sep['loss'])} %", delta=f"{fmt(sep['profit'] - opt['profit'], 3)} je Besuch", delta_color="inverse")
    m3.metric("Ausgelistet (Optimum / übersehen)", f"{opt['delisted']} / {sep['delisted']}", delta=f"von {inst['n']} Artikeln", delta_color="off")
    m4.metric("Kaufanteil (Optimum / übersehen)", f"{fmt(100 * opt['buy'])} / {fmt(100 * sep['buy'])} %", delta="Kundschaft kauft im Optimum seltener" if opt["buy"] < sep["buy"] else "kein Rückgang im Optimum", delta_color="off")
    names = _names(ms, inst)
    order = np.argsort(-inst["m"], kind="stable")
    labels = _labels(names, inst)
    plans = {k: np.asarray(rows[k]["alloc"])[order] for k in PLAN_COLORS}
    st.plotly_chart(V.fig_facings([labels[i] for i in order], plans, PLAN_COLORS, delisted_in="Optimum", title="Facings je Artikel, nach Marge geordnet (links die höchste Marge)"),
                    width="stretch", key="m_main_chart")
    table = []
    for k, r in rows.items():
        label = k.replace("|std", " (Standard)").replace("prop (Standard)", "Proportional (Standard)").replace("topk (Standard)", "Die k besten (Standard, k = n)").replace("ratio (Standard)", "Marge je Fläche (Standard)")
        table.append({"Plan": label, "Deckungsbeitrag je Besuch": r["profit"], "Verlust": r["loss"], "ausgelistet": r["delisted"], "Kaufanteil": 100 * r["buy"], "Log-Summe": r["logsum"]})
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch", key="m_main_table",
                 column_config={"Deckungsbeitrag je Besuch": st.column_config.NumberColumn(format="%.3f"), "Verlust": PCT, "Kaufanteil": PCT,
                                "Log-Summe": st.column_config.NumberColumn(format="%.2f")})
    possible = opt["profit"] - ref["profit"]
    c1, c2 = st.columns(2)
    with c1:
        st.caption(f"**Erste Zähleinheit (Verlust):** {fmt(sep['loss'])} % des Optimums derselben Instanz. Nichtkauf zählt als Besuch mit null; die Log-Summe ist ein Nutzenmaß des Modells (Nutzeneinheiten), kein Geldbetrag.")
    with c2:
        if possible > 1e-12:
            missed = 100.0 * (opt["profit"] - sep["profit"]) / possible
            st.caption(f"**Zweite Zähleinheit:** vom möglichen Zuwachs gegenüber dem Ausgangsplan bleiben {fmt(missed)} % liegen. Dieselbe Instanz, eine andere Zahl; "
                       f"beide Definitionen stehen im Handbeispiel H3 (14,1 gegen 65,6 %).")
        else:
            st.caption("Zweite Zähleinheit: Der Ausgangsplan ist hier schon optimal; es gibt keinen Zuwachs, dessen Anteil man angeben könnte.")
    st.caption(f"Die Planung, die Ausweichkäufe übersieht, sagt {fmt(a['pred_sep'], 3)} je Besuch voraus; der wahre Wert ihres Plans ist {fmt(sep['profit'], 3)} "
               f"(Eigenprognose {fmt(100 * (a['pred_sep'] / sep['profit'] - 1))} % über dem wahren Wert). Das exakte Optimum brauchte {a['steps']} Dinkelbach-Schritte.")


def render_e3(ms: MSettings, a: dict):
    st.markdown("## ❓ E3: Kannibalisierung ignorieren: Was kostet es, wann nichts?")
    st.caption("Fragen: Wie viel verliert die Regel gegen das Optimum? Wie falsch darf die Annahme sein? Hauptaussage mit Gegenfällen: kaum Substitution und gleiche Margen.")
    rows = a["rows"]
    items = [("Übersieht Ausweichkäufe (separabel)", rows["Übersieht Ausweichkäufe (separabel)"]["loss"], C.COLOR_SEP),
             ("Nachkalibriert", rows["Nachkalibriert"]["loss"], "#e48a96"),
             ("Proportional (Standard)", rows["prop|std"]["loss"], C.COLOR_RULE),
             ("Marge je Fläche (Standard)", rows["ratio|std"]["loss"], "#7aa6d6"),
             ("Ausgangsplan (gleich verteilt)", rows["Ausgangsplan"]["loss"], C.COLOR_REF)]
    st.plotly_chart(V.fig_loss_bars(items, title="Verlust je Plan auf der gerechneten Instanz (eine Instanz, keine Stichprobe)"), width="stretch", key="m_e3_bars")
    q0_cells = {q: F.q0_cell(ms.beta, q) for q in C.M_Q0_GRID}
    marge_cells = {str(i): F.marge_cell(i) for i in range(len(C.M_MARGE))}
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(V.fig_series([100 * q for q in C.M_Q0_GRID], [q0_cells[q]["sep"]["mean"] for q in C.M_Q0_GRID], "Nichtkauf im Ausgangsplan in %",
                                     100 * ms.q0, "Verlust über dem Nichtkauf-Anteil (12 Artikel, Fläche 21)"), width="stretch", key="m_e3_q0")
    with col2:
        st.plotly_chart(V.fig_series(list(range(len(C.M_MARGE))), [marge_cells[str(i)]["sep"]["mean"] for i in range(len(C.M_MARGE))], "Spanne der Margen je Stück",
                                     float(ms.marge), "Verlust über der Margenspanne (30 % Nichtkauf)", xticks=list(range(len(C.M_MARGE))), ticktext=list(C.M_MARGE_LABEL)),
                        width="stretch", key="m_e3_marge")
    kind, text = E.verdict_kannibal(q0_cells, marge_cells, ms.beta)
    getattr(st, kind)(text)
    cells = list(F.load("mnl")["haupt"].values())
    kind, text = E.verdict_haupt_bereich(cells)
    getattr(st, kind)(text)
    nk = [F.haupt_cell(n, b, s) for n in C.M_GRID_N for b in C.M_BETA for s in C.M_GRID_SFAC]
    max_diff = max(abs(c["rec_minus_sep"]) for c in nk)
    mean_diff = float(np.mean([c["rec_minus_sep"] for c in nk]))
    st.caption(f"**Nachkalibrieren hilft kaum:** Der Unterschied zwischen nachkalibriertem und einmal kalibriertem Plan beträgt im Mittel je Zeile höchstens {fmt(max_diff, 2)} Prozentpunkte "
               f"(Mittel über alle Zeilen {fmt(abs(mean_diff), 2)} Punkte {'weniger' if mean_diff < 0 else 'mehr'} Verlust des nachkalibrierten Plans; Hauptraster, je {nk[0]['sep']['n']} Instanzen je Zeile). Die Deutung (Strukturlücke: die Tabelle zählt nicht, was die anderen Artikel verlieren) ist nicht getrennt gemessen.")
    with st.expander("Wie schneiden abgestimmte Faustregeln ab? (gefroren, 12 Artikel, 30 % Nichtkauf)"):
        sfac = min(C.M_GRID_SFAC, key=lambda s: abs(s - ms.flaeche))
        cell = F.regeln_cell(ms.beta, sfac)
        if cell:
            b = cell["bewertung"]
            ab = cell["abstimmung"]
            tbl = [{"Regel": "Proportional", "Standard": b["prop_std"]["mean"], "abgestimmt": b["prop_abg"]["mean"]},
                   {"Regel": "Die k besten (Standard: k = n)", "Standard": b["topk_std"]["mean"], "abgestimmt": b["topk_abg"]["mean"]},
                   {"Regel": "Marge je Fläche zuerst", "Standard": b["ratio_std"]["mean"], "abgestimmt": b["ratio_abg"]["mean"]},
                   {"Regel": "Übersieht Ausweichkäufe (separabel)", "Standard": b["sep"]["mean"], "abgestimmt": float("nan")}]
            st.dataframe(pd.DataFrame(tbl), hide_index=True, width="stretch", key="m_e3_regeln", column_config={"Standard": PCT, "abgestimmt": PCT})
            st.caption(f"Mittel über {b['sep']['n']} Instanzen, {C.M_BETA_LABEL[ms.beta]}, Fläche {F.fmt(12 * sfac, 0)} Facings ({fmt(sfac, 2)} je Artikel); Abstimmung auf {C.M_RULE_REPS_TUNE} Instanzen mit anderem Zufallsstrom. "
                       f"Gewählt: proportional mit {'Gewinn' if ab['prop'][0] == 'profit' else 'Absatz'} hoch {fmt(ab['prop'][1], 1)}, k = {fmt(ab['topk'] * 12, 0)} von 12, Füllgrad {fmt(ab['ratio'], 1)}. "
                       f"Nur für 12 Artikel und 30 % Nichtkauf gemessen; für andere Einstellungen gilt die Tabelle nicht.")
    live_sample(ms)


def live_sample(ms: MSettings):
    st.markdown("**Live-Stichprobe** (30 neue Instanzen mit den Einstellungen der Seitenleiste)")
    if ms.quelle != "zufall":
        st.caption("Beim Handbeispiel nicht verfügbar.")
        return
    if st.button("Stichprobe von 30 Instanzen rechnen", key="m_sample_btn"):
        st.session_state["m_sample_for"] = ms
    if st.session_state.get("m_sample_for") == ms:
        with st.spinner("Rechne 30 Instanzen ..."):
            smp = _sample(ms)
        ev = smp["evals"]
        table = [{"Plan": lab, "Mittel": smp["agg"][k]["mean"], "Median": smp["agg"][k]["median"], "größter": smp["agg"][k]["max"]}
                 for k, lab in (("sep", "Übersieht Ausweichkäufe (separabel)"), ("rec", "Nachkalibriert"), ("prop", "Proportional (Standard)"), ("ratio", "Marge je Fläche (Standard)"))]
        st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch", key="m_sample_table", column_config={"Mittel": PCT2, "Median": PCT2, "größter": PCT})
        st.info(E.compare_sentence("Der Plan, der Ausweichkäufe übersieht,", [e["sep"] for e in ev], "„Marge je Fläche“ (Standard)", [e["ratio"] for e in ev]) + ".")


def render_e4(ms: MSettings, a: dict):
    st.markdown("## ❓ E4: Wen listet man aus, und was hat die Kundschaft davon?")
    st.caption("Fragen: Wen listet das Optimum aus? Kauft die Kundschaft im Optimum mehr oder weniger? Ist „umsatzgeordnet“ (nach Marge) hier optimal?")
    inst = a["inst"]
    names = _names(ms, inst)
    rows = a["rows"]
    opt, sep = rows["Optimum"], rows["Übersieht Ausweichkäufe (separabel)"]
    c1, c2 = st.columns(2)
    with c1:
        out = [f"{nm} (m {fmt(float(m), 1)})" for nm, m, al in zip(names, inst["m"], opt["alloc"]) if int(al) == 0]
        st.markdown("**Ausgelistet im Optimum:** " + (", ".join(out) if out else "kein Artikel"))
        st.metric("Log-Summe (Nutzen der Kundschaft im Modell)", fmt(opt["logsum"], 2), delta=f"{fmt(opt['logsum'] - sep['logsum'], 2)} gegen den Plan, der Ausweichkäufe übersieht", delta_color="off")
    with c2:
        out = [f"{nm} (m {fmt(float(m), 1)})" for nm, m, al in zip(names, inst["m"], sep["alloc"]) if int(al) == 0]
        st.markdown("**Ausgelistet im Plan, der Ausweichkäufe übersieht:** " + (", ".join(out) if out else "kein Artikel"))
        st.metric("Kaufanteil im Optimum gegen übersehender Plan", f"{fmt(100 * opt['buy'])} % gegen {fmt(100 * sep['buy'])} %", delta="Nichtkauf zählt als Besuch mit null", delta_color="off")
    top = int(np.argmax([v[1] for v in C.H3_V]))
    if ms.quelle == "h3" and int(opt["alloc"][top]) == 0 and float(inst["m"][top]) == float(np.min(inst["m"])):
        others = " und ".join(nm for i, nm in enumerate(names) if i != top)
        st.info(f"Im Handbeispiel wird {names[top]} ausgelistet, der meistgekaufte Artikel (Attraktivität {C.H3_V[top][1]} bei einem Facing), der die kleinste Marge hat. "
                f"Im Ausgangsplan zieht er Käufe von {others} ab, die mehr einbringen; ohne ihn kaufen mehr Menschen dort.")
    cells = list(F.load("mnl")["haupt"].values())
    mn = F.load("mnl")
    kind, text = E.verdict_auslisten(cells, mn["spitze"], mn["klassisch"])
    getattr(st, kind)(text)
    kl = mn["klassisch"]
    tbl = [{"Grenze": lab, "nicht optimal": f"{kl[k]['nicht_optimal']} von {kl[k]['instanzen']}", "Verlust im Mittel": kl[k]["mittel"], "größter Verlust": kl[k]["max"]}
           for lab, k in (("keine Grenze", "K|None"), ("höchstens 6 Artikel", "K|6"), ("höchstens 4 Artikel", "K|4"), ("höchstens 3 Artikel", "K|3"), ("höchstens 2 Artikel", "K|2"),
                          ("Breitengrenze 40 % der Gesamtbreite", "W|0.4"), ("Breitengrenze 25 % der Gesamtbreite", "W|0.25"))]
    st.markdown("**Klassisches Sortiment** (Artikel ja oder nein, 12 Artikel, Vollaufzählung aller 4096 Mengen): beste umsatzgeordnete Menge gegen das Optimum")
    st.dataframe(pd.DataFrame(tbl), hide_index=True, width="stretch", key="m_e4_klassisch", column_config={"Verlust im Mittel": PCT2, "größter Verlust": PCT})
    h4 = E.hand_h4()
    st.caption(f"**Handbeispiel H4 (von Hand nachrechenbar):** Erlöse 8, 5, 4, 2; Attraktivitäten 5, 1, 4, 3; Nichtkauf-Gewicht 7. Ohne Grenze ist die Menge {{1, 2, 3}} optimal ({h4['free'][1]} = {fmt(float(h4['free'][1]), 2)}), "
               f"eine Spitze der Erlösrangfolge. Mit höchstens 2 Artikeln ist {{1, 3}} optimal ({h4['two'][1]} = {fmt(float(h4['two'][1]), 2)}), die beste umsatzgeordnete Menge {{1, 2}} gibt nur {h4['ordered_two'][1]} = {fmt(float(h4['ordered_two'][1]), 2)}. "
               f"Bekannte Ergebnisse (zitiert nach Berbeglia und Joret, arXiv 1606.01371): Ohne Zusatzbedingung sind umsatzgeordnete Mengen im MNL optimal (Talluri und van Ryzin); mit Obergrenze der Artikelzahl nicht immer (Rusmevichientong u. a.).")


def render_e5(ms: MSettings):
    st.markdown("## ❓ E5: Wie falsch darf die Annahme sein?")
    st.caption("Ehrlichkeitsregler: Geplant wird mit falschen Annahmen, bewertet unter der wahren Welt. Wählen Sie Art und Größe des Fehlers in der Seitenleiste.")
    par = E.error_param(ms)
    fehler = F.load("fehler")
    kind, text = E.verdict_fehler(ms.fehler_art, par, fehler["b14"], fehler["b15"])
    getattr(st, kind)(text)
    b14, b15 = fehler["b14"], fehler["b15"]
    items = [("Zum Vergleich: übersieht Ausweichkäufe", b14["separabel"]["mean"], b14["separabel"]["max"])]
    if ms.fehler_art == "beta_shift":
        items += [(f"β um {'+' if d > 0 else '−'}{fmt(abs(d), 1)} verschoben", b14[f"beta_shift|{d}"]["mean"], b14[f"beta_shift|{d}"]["max"]) for d in C.FEHLER_BETA_SHIFTS]
    elif ms.fehler_art == "beta_noise":
        items += [(f"β mit Zufallsfehler {fmt(s, 2)}", b14[f"beta_noise|{s}"]["mean"], b14[f"beta_noise|{s}"]["max"]) for s in C.FEHLER_BETA_NOISE]
    elif ms.fehler_art == "v0":
        items += [(f"Nichtkauf-Gewicht mal {fmt(f, 3 if f < 1 else 0)}", b14[f"v0|{f}"]["mean"], b14[f"v0|{f}"]["max"]) for f in C.FEHLER_V0_FAKTOREN]
    elif ms.fehler_art == "marge":
        items += [(f"Margen zu {fmt(100 * lam, 0)} % geglättet", b14[f"marge|{lam}"]["mean"], b14[f"marge|{lam}"]["max"]) for lam in C.FEHLER_MARGE_LAMBDAS]
    else:
        items = [("Zum Vergleich: übersieht Ausweichkäufe (h = 1,0)", b15["1.0"]["sep"]["mean"], b15["1.0"]["sep"]["max"])]
        items += [(f"Einzel-MNL, Geschmacksstreuung {fmt(float(h), 1)}", b15[h]["einzel_mnl"]["mean"], b15[h]["einzel_mnl"]["max"]) for h in b15]
    st.plotly_chart(V.fig_errors(items, "Verlust bei falscher Annahme (gefroren; Raute = größter Fall)"), width="stretch", key="m_e5_chart")
    ex = _error_example(ms)
    suffix = (f" (Beispiel mit {ex['n']} Artikeln, Fläche {ex['S']}; Aufzählung aller Belegungen nur bis 8 Artikel)" if ms.fehler_art == "geschmack" else
              f" (Instanz der Seitenleiste: {ex['n']} Artikel, Fläche {ex['S']})")
    if ms.quelle == "h3" and ms.fehler_art != "geschmack":
        st.caption("Beim Handbeispiel H3 wird kein Fehlerbeispiel gerechnet.")
    else:
        st.info(f"**Beispiel live:** Mit dieser falschen Annahme verliert der Plan {fmt(ex['loss'], 2)} % des wahren Optimums; der Plan, der Ausweichkäufe übersieht, {fmt(ex['sep'], 2)} %" + suffix + ". Eine Instanz, keine Stichprobe.")


def render(ms: MSettings):
    st.markdown("# 🛒 Reiter 2: Sortiment und Kannibalisierung")
    st.markdown("Mit Kundenwahl: Die Kundschaft kauft höchstens einen Artikel oder nichts (MNL). Ein zusätzliches Facing nimmt den anderen Artikeln Käufe weg. "
                "Gesucht ist die Facing-Zahl je Artikel, die den erwarteten Deckungsbeitrag je Besuch maximiert; Artikel mit null Facings sind ausgelistet.")
    a = _analysis(ms)
    render_result(ms, a)
    render_e3(ms, a)
    render_e4(ms, a)
    render_e5(ms)
