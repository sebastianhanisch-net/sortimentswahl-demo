"""Sortiment und Regalfläche: Was kostet es, die Ausweichkäufe zu übersehen? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Zwei Reiter: Fläche zuteilen (ohne Kundenwahl, separable Absatzkurven) und Sortiment und Kannibalisierung (mit Kundenwahl, Multinomial Logit).
Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden. Aufbau nach DEMO-PLAYBOOK §2.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import srt_constants as C
import srt_evaluation as E
import srt_experiments as X
import srt_presets as P
import srt_texts as T
import srt_view_flaeche as VF
import srt_view_sortiment as VS
from srt_frozen import fmt
from srt_layout import dunkles_design, kopf_css
from srt_rng import SplitMix64

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Sortiment und Regalfläche – Sebastian Hanisch", layout="wide")

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in srt_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Sortiment und Regalfläche: Was kostet es, die Ausweichkäufe zu übersehen?")
st.markdown(T.INTRO)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/regal-und-ausweichkauf-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Im Regal ist der Platz knapp. Fehlt ein Artikel, gehen manche Kundinnen ohne ihn, andere nehmen stattdessen einen anderen. Diesen **Ausweichkauf** übersieht eine Planung, die jeden Artikel für sich betrachtet: Sie zählt, was er selbst verkauft, aber nicht, was er den anderen wegnimmt. Die Demo vergleicht diese Planung und einfache Faustregeln mit der besten Lösung im Modell. Sie zeigt, wann das Übersehen Geld kostet und wann fast nichts. Die Filiale, die Artikel und alle Zahlen sind erfunden; über einen echten Laden sagt sie nichts aus.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/regal-und-ausweichkauf-erklaert.html)
        """
    )
# erklaerseite:einfach:end

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

P.load_permalink_settings()
P.init_session_state_defaults()

tab = st.segmented_control("Reiter", list(C.TABS), key="tab_select", selection_mode="single", width="stretch")
if tab not in C.TABS:    # Abwahl des gewählten Knopfes: beim bisherigen Reiter bleiben
    tab = st.session_state.get("_last_tab", C.DEFAULT_TAB)
st.session_state["_last_tab"] = tab

with st.sidebar:
    P.sidebar_presets(tab)
    st.header("⚙️ Einstellungen")
    if tab == C.TAB_FLAECHE:
        st.markdown("**Instanz**")
        quelle = P.kept_selectbox("Instanz", "f_quelle", format_func=C.F_QUELLE_LABEL.get, help="Zufallsinstanz oder eines der beiden Handbeispiele (von Hand nachrechenbar).")
        zufall = quelle == "zufall"
        mindest = P.kept_toggle("Mindestpräsentation (1 bis 3 Facings)", "f_min", disabled=not zufall,
                                help="Mit: jeder geführte Artikel braucht mindestens 1 bis 3 Facings (Familie B). Ohne: ab 1 Facing führbar (Familie A).")
        beta = P.kept_select_slider("Krümmung β der Absatzkurve", "f_beta", format_func=C.F_BETA_LABEL.get, disabled=not zufall,
                                    help="Absatz = a mal Facings hoch β. Kleines β: ein zusätzliches Facing bringt wenig. β über 1: nicht konkav (Gegenfall).")
        n = P.kept_slider("Artikel n", "f_n", disabled=not zufall, help="Zahl der Artikel im Regalabschnitt.")
        tight = P.kept_select_slider("Fläche (Anteil der möglichen Facings)", "f_tight", format_func=lambda x: f"{round(100 * x)} %", disabled=not zufall,
                                     help="Fläche S als Anteil der Summe aller Obergrenzen (4 bis 8 Facings je Artikel).")
        st.markdown("**Verfahren**")
        greedy = P.kept_select_slider("Marginal-Greedy (Abschnitt E2)", "f_greedy", format_func=C.F_GREEDY_LABEL.get,
                                      help="Mit Sprüngen: auch mehrere Facings auf einmal; Einzelschritt: nur ein Facing mehr je Schritt.")
        seed = P.kept_seed_input("Zufalls-Seed der Instanz", "f_seed", disabled=not zufall)
        st.button("🎲 Neue Instanz generieren", width="stretch", on_click=P.randomize_seed, args=("f_seed",), disabled=not zufall, key="rand_f")
        fs = E.FSettings(quelle, beta, bool(mindest), int(n), float(tight), greedy, int(seed))
    else:
        st.markdown("**Instanz**")
        quelle = P.kept_selectbox("Instanz", "m_quelle", format_func=C.M_QUELLE_LABEL.get, help="Zufallsinstanz oder das Handbeispiel H3 (von Hand nachrechenbar).")
        zufall = quelle == "zufall"
        n = P.kept_slider("Artikel n", "m_n", disabled=not zufall, help="Zahl der Artikel im Regalabschnitt (bis 30; das exakte Optimum kommt live).")
        flaeche = P.kept_select_slider("Fläche (Facings je Artikel)", "m_flaeche", format_func=lambda x: fmt(x, 2), disabled=not zufall,
                                       help="Fläche S = Facings je Artikel mal Artikelzahl (gerundet). Höchstens 5 Facings je Artikel.")
        beta = P.kept_select_slider("Krümmung β der Attraktivität", "m_beta", format_func=C.M_BETA_LABEL.get, disabled=not zufall,
                                    help="Attraktivität = v mal Facings hoch β. Im MNL ist β die Elastizität der Attraktivität, nicht des Absatzes.")
        q0 = P.kept_slider("Nichtkauf im Ausgangsplan q0", "m_q0", step=0.01, disabled=not zufall,
                           help="Anteil der Kundschaft, der im Gleichverteilungsplan mit reellen Facings S/n nichts kauft (im ganzzahligen Ausgangsplan im Mittel nahe daran). Klein: starke Substitution (Ausweichkäufe), groß: schwache.")
        marge = P.kept_select_slider("Spanne der Margen je Stück", "m_marge", format_func=lambda i: C.M_MARGE_LABEL[i], disabled=not zufall,
                                     help="Margen gleichverteilt in dieser Spanne. „alle gleich“ ist ein Gegenfall: dann geht durch Ausweichkäufe fast nichts verloren.")
        st.markdown("**Falsche Annahme (Abschnitt E5)**")
        art = P.kept_selectbox("Art des Fehlers", "m_fehler_art", format_func=C.FEHLER_LABEL.get, help="Womit die Planung falsch liegt; bewertet wird unter der wahren Welt.")
        stufe = P.kept_slider("Größe des Fehlers (Stufe)", "m_fehler_stufe", help="Stufe 1 bis 3; die zugehörige Größe steht darunter.")
        wert = C.FEHLER_STUFEN[art][int(stufe) - 1]
        st.caption(f"Stufe {int(stufe)}: {C.FEHLER_STUFE_NAME[art]} {fmt(wert, 3 if wert < 0.1 else 2)}")
        seed = P.kept_seed_input("Zufalls-Seed der Instanz", "m_seed", disabled=not zufall)
        st.button("🎲 Neue Instanz generieren", width="stretch", on_click=P.randomize_seed, args=("m_seed",), disabled=not zufall, key="rand_m")
        ms = E.MSettings(quelle, int(n), float(flaeche), beta, round(float(q0), 2), int(marge), art, int(stufe), int(seed))

P.sync_query_params(tab)

# --- Reiter -------------------------------------------------------------------------------------------------------------------------------
if tab == C.TAB_FLAECHE:
    VF.render(fs)
else:
    VS.render(ms)

st.markdown("---")

# --- Methodenvergleich ---------------------------------------------------------------------------------------------------------------------
with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_rules, tab_exact, tab_sim = st.tabs(["Faustregeln", "🧮 Exakt (Dynamische Programmierung)", "Simulation"])
    with tab_rules:
        st.markdown(T.RULES_TABLE)
    with tab_exact:
        st.markdown(T.EXACT_TEXT)
        if tab == C.TAB_SORTIMENT:
            a = VS._analysis(ms)
            path = a["path"]
            st.markdown("**Die Wurzelsuche auf der gerechneten Instanz:**")
            st.table([{"Schritt": k, "λ (Gewinn je Besuch der Belegung)": fmt(lam, 4), "Rest F(λ) − λ·v0": f"{rest:.3g}".replace(".", ",")} for k, (lam, rest) in enumerate(path)])
            st.caption(f"{len(path)} Schritte; der letzte Rest ist (numerisch) null, λ ist das Optimum. Geprüft wird das in den Tests gegen Vollaufzählung und CP-SAT (Orakel-Tests).")
        if st.button("Gegenprobe rechnen: Vollaufzählung auf 20 kleinen Instanzen (6 Artikel)", key="enum_btn"):
            with st.spinner("Zähle alle Belegungen auf ..."):
                res = X.enum_check(20, 6, 3)
            abw = f"{res['groesste_abweichung']:.1e}".replace(".", ",")
            st.success(f"Dinkelbach plus DP stimmt in {res['gleich']} von {res['instanzen']} Instanzen mit der Vollaufzählung überein "
                       f"(gleiche Belegung in {res['gleiche_belegung']}; größte Abweichung des Gewinns {abw}; {res['artikel']} Artikel, höchstens 3 Facings je Artikel).")
    with tab_sim:
        st.markdown(T.SIM_TEXT)
        if tab == C.TAB_SORTIMENT:
            a = VS._analysis(ms)
            visits = st.select_slider("Besuche je Plan", [5000, 20000, 50000], value=20000, key="sim_visits", format_func=lambda x: f"{x:,}".replace(",", "."))
            if st.button("Simulieren (Optimum und Plan, der Ausweichkäufe übersieht)", key="sim_btn"):
                with st.spinner("Simuliere Besuche ..."):
                    rows = []
                    for k in ("Optimum", "Übersieht Ausweichkäufe (separabel)"):
                        al = a["rows"][k]["alloc"]
                        sim = X.simulate(a["inst"], a["V"], al, int(visits), SplitMix64(C.BASIS + len(k)))
                        z = (sim["profit"] - a["rows"][k]["profit"]) / sim["profit_se"] if sim["profit_se"] > 0 else 0.0
                        rows.append({"Plan": k, "Formel": a["rows"][k]["profit"], "Simulation": sim["profit"], "Standardfehler": sim["profit_se"], "z": z})
                st.dataframe(rows, hide_index=True, width="stretch")
        else:
            st.caption("Die Simulation steht im Reiter „Sortiment und Kannibalisierung“ zur Verfügung (sie braucht eine Instanz mit Kundenwahl).")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/regal-und-ausweichkauf-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Artikel mit Margen $m_j$ und Attraktivitäten $V_j(s)$, ein Nichtkauf-Gewicht $v_0$ und $S$ Facings. Gesucht ist die Zahl der Facings $s_j$ je Artikel, die den erwarteten Deckungsbeitrag je Besuch $\Pi(s)$ maximiert.

| Symbol | Bedeutung |
|---|---|
| $j$ | Artikel |
| $s_j$ | Facings (Regalplätze nebeneinander) von Artikel $j$; $0$ heißt ausgelistet |
| $S$, $u$ | Facings insgesamt und höchstens je Artikel |
| $V_j(s)$ | Attraktivität von Artikel $j$ bei $s$ Facings |
| $v_0$ | Gewicht des Nichtkaufs |
| $p_j$ | Wahrscheinlichkeit, dass ein Besuch Artikel $j$ kauft |
| $m_j$ | Marge je Stück |
| $\Pi(s)$ | erwarteter Deckungsbeitrag je Besuch |
| $\lambda$ | Hilfsgröße der Wurzelsuche nach Dinkelbach |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/regal-und-ausweichkauf-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(T.MATH_READING_AID)
    st.markdown(T.MATH_FLAECHE)
    st.markdown(T.MATH_SORTIMENT)
    st.markdown(T.MATH_MISSING)
    st.markdown(T.NOT_INCLUDED)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [Handel und Filiale](https://sebastianhanisch.net/handel-filiale-optimierung.html)."
)
