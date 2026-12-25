# BAUSTAND sortimentswahl-demo (Stück 1 „Handel und Filiale“), Stand 2026-12-07

Lokal gebaut nach `handel-planung\AUFTRAG-BAU.md` und `PLAN-sortiment.md` (Blöcke „Nachprüfung, geht vor“ und „Entschieden“ zuerst). Sitzung `bau-sortiment`, Präfix `srt_`, Port 11251. **Nicht getan** (nicht freigegeben): Commit, Push, Repo anlegen, Deploy, Website-Änderung, Erklärseite, Docker-/Linux-Check, Browser-Lauf. Git: nur `git init -b main` (keine Commits).

## Was gebaut ist
- App `app.py` mit zwei Reitern (`st.segmented_control`): **Fläche zuteilen** (Reiter 1) und **Sortiment und Kannibalisierung** (Reiter 2, Standardreiter). Schnellstart oben in der Seitenleiste je Reiter (5 bzw. 7 Presets, aktives Preset hervorgehoben), fester Kopf, Permalink, Zufalls-Seed-Knopf, KEPT-Muster für alle Regler (Zustand überlebt den Reiterwechsel), Verdikte als reine Funktionen, Live-Stichprobe mit gepaartem 95-%-Intervall, Expander „Wie wir das erreichen“ (Faustregeln, exakt mit Dinkelbach-Pfad und Aufzählungs-Knopf, Simulation einzelner Wahlen) und „Mathematische Formulierung“.
- Rechenkerne: `srt_sep.py` (exakte DP, Faustregeln, Greedy mit und ohne Sprünge), `srt_mnl.py` (MNL, Dinkelbach plus DP, Einzelexperiment, Nachkalibrierung, Regeln), Zufall `srt_rng.py`/`srt_instance.py` (SplitMix64, `decimal`-exp und -pow).
- Vier gefrorene Tabellen `srt_tab_{flaeche,mnl,fehler,regeln}.json`; Erzeuger und Prüfung `tools/srt_make_tables.py`.
- Tests: **195, alle grün** (`pytest tests`, rund 35 s, ein Rechenkern). Davon **Orakel 15** (`test_oracle_sortimentswahl.py`), **Handbeispiele 15** (`test_handbeispiele.py`), Eigenschaften 13, Randfälle 20, Zweige 10, Verdikte 17, Zahl→Test 19, gefrorene Tabellen 10, Presets 9, Layout 36, ausgeblendete Regler 6, App-Rauchtest 6 (Vorlage unverändert plus 3 Zusatztests), Footer 2, Laufzeit-Importe 1, `modul_frisch` 16.
- `tools/srt_make_tables.py --check`: alle vier Tabellen neu gerechnet (rund 2,7 Minuten, ein Rechenkern): flaeche, mnl, fehler, regeln jeweils „gleich“ (Zahlen auf 1e-6, Zählungen exakt).
- Prüfwerkzeuge: `text_lint.py --demos ../sortimentswahl-demo --strict` 0 Treffer; `readme_links.py --offline` 0 Treffer; `readme_test_counts.py check` ok (195); `grep -rn TODO` leer.

## Kernzahlen gegen Plan (Neumessung gilt; eigener Generator, andere Zufallsströme als die Vormessung)
| Größe | Plan | gemessen (gefroren) |
|---|---|---|
| Greedy ohne Mindestpräsentation, β ≤ 1 | 2700 von 2700 | 2700 von 2700 (beide Fassungen) |
| Greedy mit Mindestpräsentation exakt | 91 bis 93 % | 2493 von 2700 (92,3 %), im Mittel 0,018 % (Plan 0,03 %), bis 2,8 % (Plan 4,6 %) |
| Einzelschritt mit Mindestpräsentation | 62 bis 65 % Verlust | 61,8 % im Mittel, 3 von 2700 exakt (leicht unter dem Planband) |
| Regeln Reiter 1 (Familie A) | 1,3 bis 14,5 % | Marge je Fläche 14,5 % (β klein) und 1,4 % (β groß); proportional 1,8 % und 10,1 % |
| Übersehen der Ausweichkäufe, Hauptraster 30 % Nichtkauf | 5,7 bis 9,6 % | Zeilenmittel 6,0 bis 9,1 % |
| bei 30 % / 5 % / 90 % / 97 % Nichtkauf (12 Artikel) | rund 8 / 20 / unter 0,1 / – | 8,2 / 20,8 / **0,11** / 0,01 % (bei 90 % knapp über dem Plan-Satz „unter 0,1 %“) |
| gleiche Margen | 0,07 % | 0,06 % |
| Nachkalibrieren | höchstens 0,8 Punkte | im Mittel je Zeile höchstens 0,51 (einzelne Instanzen bis 7,3 Punkte) |
| Kaufanteil Optimum / übersehend | 0,635–0,693 / 0,710–0,754 | 0,63–0,69 / 0,71–0,75 |
| β ± 0,1 falsch geschätzt | höchstens 0,12 % | 0,11 % und 0,13 % (größter Fall 1,7 %) |
| Spitze der Margenrangfolge | Band 60 bis 90 % | 72 von 100 (12 Artikel), 37 von 50 (20 Artikel) |
| klassisch umsatzgeordnet | 0 Gegenfälle; mit Grenze viele | 0 von 2000; mit Obergrenze 2: 1665 von 2000 |
| Handwerte H1 bis H4b | Brüche | alle als Tests, alle gleich (36/35/33, 21/14, 8/7, 5/4, 16/11, 149/119, 9/64, 21/32, 20/313, 61/17, 7/2, 45/13) |

## Entscheidungen (konservativ, ohne Rückfrage)
1. **Standardreiter ist Reiter 2** (Schwerpunkt laut Plan).
2. **Footer:** `set_demo_footer.py` greift nur für registrierte Demos; die Demo ist auf der Website noch nicht eingebunden. Es steht der Platzhalter-Footer des Gerüsts (Link auf `demos.html`); `test_footer.py` ist grün. Nach der Einbindung `set_demo_footer.py --only sortiment --apply` laufen lassen.
3. **Kein PDF-Export** (der Plan verlangt keinen).
4. **Kein `.claude/launch.json`-Eintrag** (liegt außerhalb des Demo-Ordners); Port 11251 ist unbelegt zu halten.
5. **Handbeispiel-Presets** sperren die Regler der Zufallsinstanz (mit Hinweis in der App).
6. **E5 Geschmacksgruppen** rechnet mit n = 8 (Aufzählung der Belegungen), unabhängig von der Reglerzahl; die App sagt das.
7. **„Die k besten“ in der Standardfassung (k = n) ist gleich „proportional“** (steht in der Regeltabelle der App und in der README); erst abgestimmt unterscheiden sie sich.
8. **Ausgangsplan** (`ref_plan`) gibt die Extra-Facings (S nicht Vielfaches von n) den ersten Artikeln: er hängt dann von der Nummerierung ab. Die Plan-Eigenschaft „Referenz hängt nicht von der Reihenfolge ab“ gilt nur für die Multimenge der Facings und für das exakte Optimum; so getestet. Die Zufallsinstanzen sind exakt gleich verteilt, die Bewertung also nicht verzerrt, aber ein Umnummerieren ändert den Ausgangsplan.
9. **`verdict_fehler`** griff für Geschmacksgruppen unnötig auf `rows["separabel"]` zu; geändert auf `.get` (während der Tests gefunden, kein Verhaltensunterschied in der App).

## Unsicher oder offen
- **Deploy, Repo, Linux** (Stand 2026-12-26): Das Repo liegt in `sebastianhanisch-net`, die CI (ubuntu-latest) ist mit allen 209 Tests durchgelaufen, die Live-Adresse `sebastianhanisch-sortimentswahl-demo` lädt im Browser. Die vollständige Neurechnung der Tabellen (`--check`) lief nur unter Windows.
- **Quellen** (Stand 2026-12-25): README und App nennen nur noch gelesene Arbeiten (Train Kap. 3, Berbeglia/Joret, Dadush u. a.); die übrigen Verweise des Plans sind gestrichen. Kein Literaturwert in Tests oder Verdikten. `claim_review.py` (Aussagenprüfung) und die Erklärseite stehen aus (Standardablauf WEBSITE-PLAYBOOK §2a).
- **Neue Zufallsströme:** die Vormessungszahlen des Plans sind Anker, nicht bitgleich reproduzierbar; alle Zahlen in App und README stammen aus den gefrorenen Dateien dieser Demo.
- **Sweep-Spanne im Hauptraster:** die Spanne der Zeilenmittel enthält Stichprobenrauschen (Standardfehler 0,2 bis 0,6 Punkte); die App sagt es.
- **Zweite Zähleinheit** (Anteil des liegen gebliebenen Zuwachses) nur an H3 und als Zusatzzeile der Live-Rechnung, nicht im Raster gemessen.
- **CP-SAT-Orakel** laufen nur, wo `ortools` installiert ist (`importorskip`); im Test-venv ist es installiert (9.15), `requirements-dev.txt` nennt es.
- **Der Test `test_umsatzgeordnet_mit_obergrenze_…`** koppelt sich an den Zufallsstrom `P_KLASSISCH` (prüft, dass die gefrorene Zählung mit einer eigenen Aufzählung übereinstimmt); ändert man `BASIS`, bleibt der Test gültig, solange `klassisch_rows` denselben Strom nimmt.

## Befehle zum Nachrechnen (Pfade ab `C:\Users\sebas\Claude Code Projects\sortimentswahl-demo`, Test-venv, ein Rechenkern)
```
set OMP_NUM_THREADS=1
..\_venvs\test\Scripts\python.exe -m pytest tests -q
..\_venvs\test\Scripts\python.exe tools\srt_make_tables.py --check          # alle vier Tabellen neu rechnen und vergleichen (rund 3 Minuten)
..\_venvs\test\Scripts\python.exe tools\srt_make_tables.py --only mnl       # eine Tabelle neu schreiben (flaeche | mnl | fehler | regeln)
..\_venvs\test\Scripts\python.exe ..\sebastianhanisch-website\tools\text_lint.py --demos ..\sortimentswahl-demo --strict
..\_venvs\test\Scripts\python.exe ..\sebastianhanisch-website\tools\readme_links.py --offline --demos sortimentswahl-demo
..\_venvs\test\Scripts\python.exe ..\sebastianhanisch-website\tools\readme_test_counts.py check sortimentswahl-demo
..\_venvs\runtime\Scripts\streamlit.exe run app.py --server.port 11251       # nur nach Freigabe des Auftraggebers
```

## Nach der Aussagenprüfung (Paket P1, 2026-12-07)
Unabhängige Prüfung (`handel-planung/aussagenpruefung/aussagen_P1.json`): Zahlen und Kern der Rechnung bestätigt (eigener Löser, `--check` aller vier Tabellen gleich), kein Rechenfehler. Nichts committet, nichts gepusht, keine Kachel (die Demo hat keine). Die Zeilen weiter oben (195 Tests, 35 s) sind der Stand vor dieser Runde.

**Geändert (nur Texte, Rechnung, Seeds, gefrorene Tabellen unverändert):**
- **falsch:** Regeltabelle der App (`srt_texts.RULES_TABLE`): „proportional“ ist gut bei kleinem β und scheitert bei großem β, „Marge je Fläche zuerst“ umgekehrt (vorher beide vertauscht, im Widerspruch zu Messung und Preset-Hilfe). Preset „30 Artikel“: Fläche 53 statt 52 Facings.
- **übertrieben:** „kleinstes Gegenbeispiel H2“ wird „ein kleines Gegenbeispiel (zwei Artikel)“ (es gibt schon bei S = 2 ein kleineres).
- **mit Einschränkung (übernommen):** Artikelzahl wirkt im Hauptraster schwach statt gar nicht (Zellenmittel 7,5 bis 8,5 %), Margenreihe bis 9,5 %; „Spitze der Margenrangfolge“ nur in rund drei von vier Fällen, mit Voraussetzungen; Laufzeit „unter einer Zehntelsekunde“ durch gemessene 2 bis 5 Millisekunden ersetzt (Prüfrechner, ein Kern); Einzelschritt-Greedy „kann Artikel mit Mindestpräsentation über 1 nicht aufnehmen“ (bei Mindestpräsentation 1 bis 3); „keine Standardfassung ist über alle β gut“, abgestimmt „proportional“ höchstens 4,1 %; Planung „bewertet jeden Artikel einzeln gegen den Ausgangsplan“ (Einleitung, Verdikt E3, README); Nichtkauf-Anteil q0 gilt im Gleichverteilungsplan mit reellen Facings (Regler-Hilfe, Verdikt, README); Nachkalibrieren „hilft kaum“ (Mittel über 45 Zeilen 0,05 Punkte zugunsten des Nachkalibrierten); Geschmacksgruppen: größter Fall 36,6 %, Deutung als Deutung gekennzeichnet; gleiche Margen: „fast nichts verloren“ statt „nichts zu kannibalisieren“ (Preset-Hilfe, Regler-Hilfe, Verdikt); Verdikt E5: geschätzte β auf 0,01 bis 1,0 begrenzt; Absatzbeispiel „doppelte Fläche, 41 %“ gilt für Reiter 1, im MNL wächst die Attraktivität; Zufall (SplitMix64): „sollen“ statt „haben“, Linux-Prüfung steht aus.
- **Tests:** 14 neue Tests in `tests/test_claims.py`, je einer für die korrigierte Form (Zählung aus den gefrorenen Tabellen oder eigener Kleinrechnung, nicht nur Wortlaut). Stand: **209 Tests, alle grün**, 46,5 s (ein Rechenkern, Rechner unter Last); README-Zahl mit `readme_test_counts.py check` abgeglichen (ok); `text_lint.py --strict` und `readme_links.py --offline` ohne Treffer.

**Nicht übernommen:**
- Quellenzeile der README: war zum Zeitpunkt der Aussagenprüfung ungeprüft; am 2026-12-25 auf die gelesenen Arbeiten beschränkt (siehe oben).
- Satz in `verdict_greedy` („nicht beweisbar exakt“, vom Bericht als „belegt“, sogar zu schwach, geführt): unverändert.
- Keine Laufzeit-Prüfung als Test (hardware- und lastabhängig, würde flackern).
- „Alle Abweichungen stehen in BAUSTAND.md“ (belegt): unverändert.

**Codeverdacht:** keiner (kein Rechenfehler). Zwei Text-gegen-Code-Abweichungen (Regeltabelle, Fläche 52 gegen 53) sind als Texte korrigiert; die Begrenzung der geschätzten β auf 0,01 bis 1,0 in `make_hat` ist unverändert und jetzt im Verdikt genannt.
