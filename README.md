# Sortiment und Regalfläche: Was kostet es, die Ausweichkäufe zu übersehen? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-sortimentswahl-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`), Stück 1 der geplanten Seite „Handel und Filiale“. Eine erfundene Filiale, ein Regalabschnitt, Artikel mit Margen und eine feste Zahl Facings (Regalplätze nebeneinander). Zwei Reiter: **Fläche zuteilen** (ohne Kundenwahl, jeder Artikel für sich) und **Sortiment und Kannibalisierung** (mit Kundenwahl im Multinomial Logit, MNL). Verglichen werden Faustregeln, ein Marginal-Greedy, die exakte Rechnung (Dynamische Programmierung, im MNL mit Dinkelbach-Wurzelsuche) und eine Planung, die Ausweichkäufe übersieht. **Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden** (Modellannahmen, keine Handelsdaten, keine Aussage über reale Händler).

## Warum dieses Problem

Wer Regalfläche plant, rechnet oft je Artikel: Wie viel bringt ein weiteres Facing? Das stimmt, solange die Artikel unabhängig sind. Fehlt ein Artikel im Regal, kauft ein Teil der Kundschaft aber einen anderen (Ausweichkauf, Kannibalisierung) oder gar nichts. Die Kernfrage: **Wann kostet es etwas, die Ausweichkäufe zu übersehen, und wann nichts?** Und dazu im ersten Reiter: Wie viel verliert eine Faustregel gegen das exakte Optimum, und braucht man überhaupt einen Löser?

## Befunde und Korrekturen gegenüber dem Plan

Der Plan (Vormessung, Nachprüfung) wurde nicht übernommen, sondern mit eigenem Code und eigenem, plattformfestem Zufall (SplitMix64) neu gemessen. Dabei gilt die Neumessung:

- **Keine feste Prozentzahl für „Kannibalisierung übersehen“.** Der Verlust hängt vor allem am Nichtkauf-Anteil (0,01 bis 21 % in der Reihe über den Nichtkauf-Anteil) und an der Margenspanne (0,06 bis 9,5 % in der Reihe über die Margen); die Artikelzahl wirkt im Hauptraster nur schwach (Zellenmittel 7,5 % bei 8 Artikeln, 8,5 % bei 30). Die Zahl im Hauptraster (30 % Nichtkauf) nennt die App nur mit Raster, Instanzzahl und Annahmen.
- **Hauptraster:** Zeilenmittel 6,0 bis 9,1 % (Plan 5,7 bis 9,6 %); bei 90 % Nichtkauf 0,11 % (Plan „unter 0,1 %“: knapp darüber, bei 97 % unter 0,1 %); gleiche Margen 0,06 % (Plan 0,07 %).
- **Greedy mit Mindestpräsentation:** exakt in 2493 von 2700 Instanzen (92,3 %), im Mittel 0,018 % entfernt (Plan 0,03 %), größter Verlust 2,8 % (Plan 4,6 %).
- **Fehler der β-Schätzung (±0,1):** im Mittel 0,11 bzw. 0,13 % (Plan „höchstens 0,12 %“: eine Stelle knapp darüber).
- **Gelistete Menge = Spitze der Margenrangfolge:** 72 von 100 (12 Artikel) und 37 von 50 (20 Artikel), also in rund drei von vier Fällen (Stichprobenfehler 4 bis 6 Prozentpunkte), nicht in allen. Gemessen bei 30 % Nichtkauf, Fläche 1,75 je Artikel, β 0,2 bis 0,9 und unabhängig von der Attraktivität gezogenen Margen.
- Alle Abweichungen und die Befehle zum Nachrechnen stehen in `BAUSTAND.md`.

## Modell

**Reiter 1 (separabel):** Artikel *i* bringt bei *s* Facings den Deckungsbeitrag *t_i(s) = m_i · a_i · s^β_i* (Potenzform; β ist die Elastizität des Absatzes). Gesucht ist je Artikel genau eine Facing-Zahl, Summe höchstens *S*. Das ist ein Mehrfachauswahl-Rucksack. Familie A: ab 1 Facing führbar; Familie B: Mindestpräsentation 1 bis 3 Facings (oder gar nicht führen).

**Reiter 2 (MNL mit Nichtkauf):** Die Kundschaft kommt einzeln und kauft höchstens einen Artikel. Artikel *j* hat bei *s* Facings die Attraktivität *V_j(s) = v_j · s^β_j*, der Nichtkauf das Gewicht *v0*. Wahlwahrscheinlichkeit *p_j = V_j / (v0 + Σ V_k)*; Zielgröße ist der erwartete Deckungsbeitrag je Besuch *Σ m_j V_j / (v0 + Σ V_j)* (Nichtkauf zählt als Besuch mit null). *v0* ist über den Nichtkauf-Anteil *q0* im Gleichverteilungsplan gesetzt (Regler). **β ist hier die Elastizität der Attraktivität, nicht des Absatzes; die Absatzelastizität ist β·(1 − Kaufanteil des Artikels).** Obergrenze 5 Facings je Artikel.

**Verlust** heißt überall: Prozent des exakten Optimums derselben Instanz. Eine zweite Zähleinheit (Anteil des möglichen Zuwachses gegenüber dem Ausgangsplan, der liegen bleibt) liefert für dieselbe Instanz eine andere Zahl; beide stehen im Handbeispiel H3 (14,1 gegen 65,6 %). Das vollständige Modell mit Symboltabelle steht im 📐-Expander der App.

## Methodik

- **Exakt, Reiter 1:** Dynamische Programmierung über (Artikel, Rest-Facings).
- **Exakt, Reiter 2:** Dinkelbach-Wurzelsuche über *F(λ) = max Σ (m_j − λ) V_j − λ v0*; die innere Aufgabe ist wieder ein Mehrfachauswahl-Rucksack, exakt per DP. Das Verfahren ist Lehrbuchstoff und hier selbst umgesetzt; für kleine ganzzahlige Flächen (bis 30 Artikel live) ist es schnell (bei 30 Artikeln gemessen 2 bis 5 Millisekunden je exakter Rechnung auf dem Prüfrechner mit einem Kern; auf Streamlit Cloud nicht gemessen).
- **Faustregeln:** „proportional“ (zum Absatz bzw. Gewinn), „Marge je Fläche zuerst“, „die k besten“ (nur Reiter 2; die Standardfassung mit k = n ist gleich „proportional“), jeweils in Standardfassung und **abgestimmt** (Abstimmung auf einem eigenen Zufallsstrom, Bewertung auf einem anderen).
- **Marginal-Greedy** (Reiter 1) in zwei Fassungen: mit Sprüngen (mehrere Facings auf einmal) und Einzelschritt.
- **Planung, die Ausweichkäufe übersieht** (Reiter 2): Jeder Artikel wird einzeln „im Einzelexperiment“ gegen den Ausgangsplan bewertet (was er selbst verkauft, ohne die Käufe zu zählen, die er anderen wegnimmt), danach exakte DP über diese Tabellen. Dazu **nachkalibriert** (dasselbe um den jeweils neuen Plan, höchstens 10 Runden).
- **Falsche Annahmen** (Abschnitt E5): Planen mit falsch geschätztem β, falschem Nichtkauf-Gewicht, geglätteten Margen oder (n = 8, Aufzählung) mit einem einzelnen MNL für eine Kundschaft aus zwei Geschmacksgruppen; bewertet unter der wahren Welt.
- **Simulation einzelner Wahlen** als Gegenprobe der Formel; **Vollaufzählung** auf kleinen Instanzen (Knopf in der App).
- **Zufall:** SplitMix64 mit `decimal`-gerechnetem exp und pow, damit gefrorene Dateien auf jeder Plattform dieselben Zahlen ergeben sollen (neu gerechnet nur unter Windows; die Prüfung auf Linux steht aus, siehe `BAUSTAND.md`).

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen sind **Modellannahmen einer erfundenen Filiale**; sie sind in `srt_tab_*.json` gefroren (neu gerechnet mit `tools/srt_make_tables.py --check`). Die Spalte „Test“ nennt den Test in `tests/`, der die Zahl prüft.

| Frage | Befund | Test |
|---|---|---|
| Braucht der Greedy einen Löser? (Reiter 1, **negativer Befund**) | Ohne Mindestpräsentation und für β bis 1,0 war der Marginal-Greedy in 2700 von 2700 Instanzen exakt (Einzelschritt-Fassung ebenso); Lehrbuchstoff für konkave, separable Zielfunktionen, die Demo zählt es nach | `test_claims.py::test_zahl_2700_von_2700_greedy_ohne_mindestpraesentation`, Orakel `test_greedy_mit_spruengen_ist_in_familie_a_exakt` |
| Und mit Mindestpräsentation? | Mit Sprüngen exakt in 2493 von 2700, im Mittel 0,018 % entfernt, bis 2,8 %; die Einzelschritt-Fassung kann Artikel mit Mindestpräsentation über 1 nicht aufnehmen (3 von 2700 exakt, im Mittel rund 62 % Verlust bei Mindestpräsentation 1 bis 3); ein kleines Gegenbeispiel (zwei Artikel) H2: 14 gegen 21, Verlust 33,3 % | `test_zahl_2493_von_2700_…`, `test_zahl_greedy_mit_mindestpraesentation_mittel_und_maximum`, `test_h2_mindestpraesentation_bricht_den_greedy`, `test_zahl_einzelschritt_kann_artikel_mit_mindestpraesentation_ueber_1_nie_aufnehmen`, `test_zahl_h2_ist_ein_kleines_gegenbeispiel_aber_nicht_das_kleinste` |
| Welche Faustregel ist gut? | Keine Standardfassung ist über alle β gut: „Marge je Fläche zuerst“ verliert bei β 0,1 bis 0,3 im Mittel 14,5 %, bei β 0,6 bis 1,0 1,4 %; „proportional“ 1,8 bzw. 10,1 % (Familie A, je 900 Instanzen, Standardeinstellungen der Regeln); abgestimmt je β-Bereich verliert „proportional“ höchstens 4,1 % | `test_band_rangfolge_der_standardregeln_kehrt_sich_um`, `test_zahl_abgestimmt_je_beta_bereich_verliert_proportional_hoechstens_4_1_prozent` |
| Was kostet das Übersehen der Ausweichkäufe? | Die Planung, die jeden Artikel einzeln gegen den Ausgangsplan bewertet, verliert bei 30 % Nichtkauf (im Gleichverteilungsplan mit reellen Facings) im Mittel 8,2 % (±0,4) des erreichbaren Deckungsbeitrags je Besuch (12 Artikel, Fläche 21, β 0,2 bis 0,9, 200 Instanzen); bei 5 % Nichtkauf 20,8 %, bei 90 % 0,11 %, bei 97 % unter 0,1 %; bei gleichen Margen 0,06 % | `test_band_q0_reihe_…`, `test_band_gleiche_margen_…`, `test_zahl_gleiche_margen_verlust_ist_klein_aber_nicht_null`, `test_zahl_artikelzahl_wirkt_im_hauptraster_nur_schwach_zellenmittel_7_5_bis_8_5`, `test_zahl_margenspanne_reihe_von_0_06_bis_9_5_prozent`, `test_kaum_substitution_separabler_plan_verliert_fast_nichts` |
| Im Raster aus Artikelzahl, Fläche und β? | Zeilenmittel 6,0 bis 9,1 % (30 % Nichtkauf, 8 bis 30 Artikel, je 100 Instanzen je Zeile); die Spanne ist durch die Stichprobe (Standardfehler 0,2 bis 0,6 Punkte) etwas breiter als die wahre | `test_band_hauptraster_zeilenmittel_…` |
| Hilft Nachkalibrieren? (**negativer Befund**) | Kaum: der Unterschied zum einmal kalibrierten Plan beträgt im Mittel je Zeile höchstens 0,51 Prozentpunkte zugunsten des nachkalibrierten Plans (Mittel über alle 45 Zeilen 0,05 Punkte; einzelne Instanzen weichen bis 7,3 Punkte ab); die Deutung (Strukturlücke: die Tabelle zählt nicht, was die anderen Artikel verlieren) ist eine Deutung, nicht gemessen | `test_zahl_nachkalibrieren_hilft_nicht_…`, `test_zahl_nachkalibrieren_hilft_kaum_…` |
| Wen listet das Optimum aus? | 34 bis 64 % der Artikel (der übersehende Plan 2 bis 49 %); die Kundschaft kauft im Optimum seltener (Kaufanteil 0,63 bis 0,69 gegen 0,71 bis 0,75, Log-Summe kleiner); im Handbeispiel H3 wird der Verkaufsschlager mit der kleinsten Marge ausgelistet; das ist ein Beispiel im Modell, kein Messbefund über Kundschaft | `test_band_optimum_listet_mehr_aus_…`, `test_h3_*` |
| Ist „umsatzgeordnet“ optimal? | Im klassischen Sortiment (Artikel ja oder nein, MNL, ohne Grenze): 0 von 2000 Gegenfällen (12 Artikel); mit Obergrenze von 2 Artikeln war die beste umsatzgeordnete Menge in 1665 von 2000 nicht optimal (Annahme: Marge und Attraktivität unabhängig gezogen); im Facing-Modell ist die gelistete Menge in 72 von 100 (12 Artikel) bzw. 37 von 50 (20 Artikel) genau die Spitze der Margenrangfolge | `test_zahl_klassisch_ohne_grenze_…`, `test_band_gelistete_menge_…`, `test_zahl_gelistete_menge_ist_nur_in_rund_drei_von_vier_faellen_die_spitze`, Orakel `test_umsatzgeordnet_*`, `test_h4_*` |
| Wie falsch darf die Annahme sein? | β um ±0,1 daneben kostet 0,11 bzw. 0,13 % (größter Fall 1,7 %); empfindlich sind Nichtkauf-Gewicht (Faktor 8 zu groß: 5,2 %, Faktor 1/8: 13,7 %) und Margen (vollständig geglättet: 14,8 %); die Schätzbarkeit der Parameter aus Verkaufsdaten ist **nicht** gemessen | `test_band_beta_schaetzfehler_…`, `test_band_nichtkauf_und_margen_…` |
| Gegenfall Geschmacksunterschiede? | Zwei Kundengruppen (n = 8, je 100 Instanzen und Fläche): ein einzelnes, an die Gesamtanteile angepasstes MNL verliert im Mittel 0,05 % (Streuung 0,5) bis 3,4 % (Streuung 2,0), in einzelnen Instanzen bis 36,6 %; dass das das Wahlmodell trifft und nicht die Aussage über die Kannibalisierung, ist eine Deutung, nicht gemessen | `test_zahl_zwei_geschmacksgruppen_…`, `test_zahl_geschmacksgruppen_mittel_und_groesster_fall` |
| Stimmt die Formel für den Gewinn? | Simulation einzelner Wahlen (20 000 Besuche je Plan) gegen die Formel: größtes \|z\| unter 4, Anteil \|z\| über 2 unter 10 % | Orakel `test_formel_gegen_simulation_einzelner_wahlen` |

**Handbeispiele (von Hand nachrechenbar, mit Brüchen als Tests):** H1 36/35/33 (Greedy exakt, Regeln 2,8 und 8,3 % Verlust); H2 21 gegen 14; H3 8/7, 5/4, 16/11, vorhergesagt 149/119, Verlust 9/64 = 14,1 %, 21/32 = 65,6 % des möglichen Zuwachses bleiben liegen, 17 zulässige Belegungen, Dinkelbach-Schritte 5/4 dann 16/11; H3b 20/313 ohne Verlust; H4 61/17, 7/2, 45/13; H4b Absatzelastizität β(1 − Kaufanteil) gegen finite Differenz (`tests/test_handbeispiele.py`).

## Ehrliche Grenzen

- **Alles erfunden:** Die Parameter (Margen, Attraktivitäten, β-Bereiche, Nichtkauf-Anteil, Obergrenze 5 Facings) sind Modellannahmen, gezogen aus festen Verteilungen. Ob die Größenordnungen der Verluste in einer realen Filiale gelten, ist nicht gemessen. Die Raumelastizität β ist **kein** Marktwert.
- **Annahmen des Hauptbefunds:** Nichtkauf-Gewicht *v0* über *q0* im Gleichverteilungsplan mit reellen Facings *S/n* gesetzt (im ganzzahligen Ausgangsplan liegt der Nichtkauf-Anteil im Mittel nahe daran, in Einzelinstanzen etwas daneben), Marge und Anziehung unabhängig gezogen; bei anderer Kopplung ändern sich die Zahlen, auch die Zählung „umsatzgeordnet“.
- **MNL ist starr:** Das Modell kennt keine Geschmacksunterschiede der Kundschaft (nur im Gegenfall n = 8 untersucht) und hat die bekannte Eigenschaft gleichmäßiger Substitution.
- **Die Spanne der Zeilenmittel im Hauptraster streut auch durch die Stichprobe** (Standardfehler 0,2 bis 0,6 Punkte).
- **Die „k besten“ in der Standardfassung (k = n) sind dasselbe wie „proportional“;** erst abgestimmt unterscheiden sie sich.
- **Quellen nur auf Abstract-Stand.** Keine Quelle ist im Original gelesen: Eisend 2014 (Mittel 0,17 über 1268 Schätzungen, Streuung nicht lesbar; nur als Größenordnung im Erklärtext, nicht als Begründung eines Presets), Drèze/Hoch/Purk 1994 (Hinweis, kein Befund der Demo), Hübner/Kuhn 2012 (Lücke: Regalflächenmodelle lassen Substitution aus, Sortimentsmodelle die Fläche), Corstjens/Doyle 1981 und Bultez/Naert 1988 (Herkunft der Potenzform; keine Zahl), van Ryzin/Mahajan 1999, Talluri/van Ryzin 2004 und Berbeglia/Joret (unter MNL ohne Zusatzbedingung sind umsatzgeordnete Mengen optimal; mit Obergrenze nicht notwendig), Désir/Goyal/Zhang 2022 (allgemeine Gewichtsgrenze macht die Sortimentsaufgabe NP-schwer; die Demo bleibt mit kleiner ganzzahliger Fläche weit darunter). Die Dinkelbach-Wurzelsuche und der Mehrfachauswahl-Rucksack sind Lehrbuchverfahren (aus dem Gedächtnis umgesetzt, gegen Aufzählung und CP-SAT geprüft). Kein Literaturwert wird als Test oder Beleg verwendet.
- **Urheberschaft:** Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden; die Prüfung ist automatisiert (Tests, Orakel) mit Stichproben.

## Tests

209 Tests (rund 45 Sekunden, ein Rechenkern; gemessen 46,5 Sekunden), darunter:

- **Orakel** (`tests/test_oracle_sortimentswahl.py`, 15 Tests, jeweils ein anderer Rechenweg): separable DP gegen Vollaufzählung (n = 4, Familie A und B) und gegen CP-SAT (n = 30; `importorskip`); MNL-Löser gegen Vollaufzählung aller Belegungen (n = 6 und n = 8) und gegen CP-SAT in der Dinkelbach-Schleife (n = 12; die Aufzählung prüft die Wurzelsuche, CP-SAT nur die innere Aufgabe); Formel gegen Simulation einzelner Wahlen; Greedy gegen DP; „umsatzgeordnet“ gegen die Aufzählung aller 2^n Mengen.
- **Handbeispiele** (`tests/test_handbeispiele.py`, 15 Tests): H1 bis H4b mit Brüchen und Aufzählung.
- **Eigenschaften** (`test_properties.py`): Skalierung der Margen, Skaleninvarianz von V und v0, Monotonie in Fläche und Artikelzahl, Umnummerieren, q0 → 1 und gleiche Margen als Gegenfälle, Zufalls-Seed-Determinismus, plattformfester Zufall.
- **Randfälle** (`test_edge_cases.py`): n = 1 und 2, S = 0, S < n, Fläche über der Obergrenze, u = 1, Mindestpräsentation über S, β = 1, Gleichstände, Nichtkauf-Gewicht nahe null, ungültiger Permalink.
- **Zweige** (`test_branches.py`): jede Regel weicht von jeder Nachbarvariante ab; die erwarteten Gleichheiten sind eigene Tests.
- **Verdikte** (`test_verdicts.py`) an von Hand gesetzten Zeilen; **Zahl → Test** (`test_claims.py`); **gefrorene Tabellen** (`test_frozen.py`, einzelne Zellen neu gerechnet; die vollständige Neurechnung ist `tools/srt_make_tables.py --check`).
- **Oberfläche:** Presets (`test_presets.py`), Layout je Reiter (`test_layout.py`), ausgeblendete Regler (`test_hidden_widget_state.py`), AppTest-Rauchtest (`test_app.py`), Footer, Laufzeit-Importe, `modul_frisch`.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Kopf, Schnellstart, zwei Reiter, Methodenvergleich, Mathematik |
| `modul_frisch.py` | lädt nach einem Update geänderte Hilfsmodule neu (Streamlit Cloud) |
| `srt_constants.py` | Regler-Grenzen, Raster der Messungen, Farben, Presets, Handbeispiele |
| `srt_rng.py`, `srt_instance.py` | SplitMix64, plattformfestes exp und pow, Instanzgeneratoren |
| `srt_sep.py` | Reiter 1: Absatzkurven, exakte DP, Faustregeln, Marginal-Greedy |
| `srt_mnl.py` | Reiter 2: MNL, Dinkelbach plus DP, Einzelexperiment, Nachkalibrierung, Regeln |
| `srt_experiments.py` | Messreihen (Raster, Abstimmung, Fehler, Geschmacksgruppen, Simulation) |
| `srt_frozen.py`, `srt_tab_*.json`, `tools/srt_make_tables.py` | gefrorene Messtabellen, Erzeuger und Prüfung (`--check`) |
| `srt_evaluation.py` | Einstellungen, Live-Rechnungen, reine Verdikt-Funktionen |
| `srt_presets.py` | Permalink, Presets je Reiter, Zufalls-Seed-Knopf, Regler mit gemerktem Zustand |
| `srt_texts.py`, `srt_view_flaeche.py`, `srt_view_sortiment.py`, `srt_visualization.py`, `srt_layout.py` | Texte, Ansichten je Reiter, Plotly-Abbildungen, fester Kopf |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit; plus pytest und OR-Tools (nur Orakel) |
| `tests/` | siehe Abschnitt „Tests“ |
| `BAUSTAND.md` | Stand des Baus, Abweichungen vom Plan, Befehle zum Nachrechnen |

## Bewusst nicht umgesetzt

Lage im Regal und Wege durch den Laden; Preise und Aktionen; Bestand, Leerstand und Nachschub (ein leeres Regal wäre eine Zensur der Nachfrage); Ladenwahl der Kundschaft; Fixkosten je Artikel und Mindestmengen je Lieferant; Mehrfachkäufe je Besuch; Nested Logit und nichtparametrische Wahlmodelle; Schätzung der Parameter aus Verkaufsdaten (Nichtkauf ist im Handel unsichtbar); Mindestpräsentation im Modell mit Kundenwahl; echte Daten. Kein MIP-Löser in der App (CP-SAT nur als Orakel in den Tests).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, pandas und NumPy.

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [Handel und Filiale](https://sebastianhanisch.net/handel-filiale-optimierung.html).
