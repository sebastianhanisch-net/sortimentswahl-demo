"""Texte der App (Einleitung, Erklärtabellen, Modell). Keine Messzahlen in den festen Texten: Zahlen stehen in den Verdikten (aus den gefrorenen
Tabellen) oder in der README mit Test."""

INTRO = """
**Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden** (eine erfundene Filiale mit einem Regalabschnitt, keine Handelsdaten, keine Aussage über reale Händler).
Die Demo fragt zweierlei: **Was verliert eine einfache Regel für die Regalfläche** (Reiter 1), und **was verliert eine Planung, die jeden Artikel einzeln gegen den Ausgangsplan bewertet
(und so die Käufe, die er anderen wegnimmt, nicht zählt), und wann nichts** (Reiter 2)? Die **Kannibalisierung** heißt hier: Ein Artikel nimmt Käufe, die sonst ein anderer Artikel im selben Regal bekäme. Im Modell mit
Mehrfachauswahl-Logit (**MNL**, Multinomial Logit) kauft die Kundschaft höchstens einen Artikel oder nichts. **Verlust** heißt immer: Prozent des exakten Optimums derselben Instanz.

Weiter unten: die **Kernfragen** mit Verdikt, der Expander **🔧 Wie wir das erreichen – vollständiger Methodenvergleich** (Faustregeln, exakte Rechnung, Simulation)
und **📐 Mathematische Formulierung** (vollständiges Modell, Symbole, was fehlt).
"""

RULES_TABLE = """
| Regel | Was sie rechnet | Wofür sie gilt | Wo sie scheitert |
|---|---|---|---|
| **Proportional** | Facings im Verhältnis des (mit Exponent θ potenzierten) Absatzes oder Gewinns bei gleich verteilter Fläche; Rundung auf ganze Facings, Summe höchstens S | gut bei kleinem β (flache Kurven: das Optimum liegt nahe an einer Verteilung nach Absatz oder Gewinn) | bei großem β: das Optimum konzentriert die Fläche auf wenige Artikel, die proportionale Verteilung gibt zu vielen Artikeln zu viel |
| **Marge je Fläche zuerst** | Rangfolge nach Marge mal Absatz je Facing bei gleich verteilter Fläche; jeder Artikel wird in der Rangfolge zuerst bis φ mal Obergrenze gefüllt, dann bis zur Obergrenze | gut bei großem β: wenige Artikel bekommen viel Fläche, wie im Optimum | bei kleinem β (Standardfüllgrad φ = 1): wenige Artikel füllen die Fläche, obwohl das zweite und dritte Facing dort kaum etwas bringt; ein kleiner Füllgrad mildert das (die abgestimmte Fassung wählt ihn bei kleinem β) |
| **Die k besten** (Reiter 2) | nur die k Artikel mit der höchsten Marge mal Absatz im Ausgangsplan bleiben, die Fläche geht proportional zum Absatz an sie | wenn viele Artikel kaum etwas beitragen | wenn k falsch gewählt ist; Standardfassung ist k = n (dann gleich „proportional“) |
| **Marginal-Greedy** (Reiter 1) | je Schritt das Facing mit dem größten Zuwachs je Facing; mit Sprüngen: auch mehrere Facings auf einmal | exakt bei konkaven, separablen Kurven ohne Mindestpräsentation (Lehrbuchstoff) | mit Mindestpräsentation (Handbeispiel H2); die Einzelschritt-Fassung kommt dort nicht über die Mindestmenge hinaus |
| **Übersieht Ausweichkäufe (separabel)** (Reiter 2) | je Artikel das Einzelexperiment (Artikel bei s Facings, alle anderen im Ausgangsplan), dann exakte Zuteilung über diese Tabellen | wenn nur der eigene Deckungsbeitrag des Artikels zählt | zählt nicht, was die anderen Artikel durch seine Facings verlieren (siehe Verdikt E3) |
| **Nachkalibriert** (Reiter 2) | dasselbe Einzelexperiment um den jeweils neuen Plan, bis sich der Plan wiederholt (höchstens 10 Runden) | prüft, ob die Wahl des Ausgangsplans das Ergebnis verfälscht | ändert die Lücke kaum: die Lücke ist eine Strukturlücke, kein Kalibrierfehler (Deutung, nicht getrennt gemessen) |

**Standard und abgestimmt:** Die Standardfassung ist die Voreinstellung der Regel; die abgestimmte Fassung wählt ihre Einstellung (Exponent, Füllgrad, k) auf einem eigenen Zufallsstrom und wird
auf einem anderen bewertet (getrennte Zufalls-Seeds). Nur beide Fassungen zusammen sind ein fairer Vergleich.
"""

EXACT_TEXT = """
**Reiter 1: Mehrfachauswahl-Rucksack.** Genau eine Facing-Zahl je Artikel, Summe höchstens S: die Dynamische Programmierung füllt Artikel für Artikel eine Tabelle über die
verbleibende Fläche und ist exakt. Derselbe Rechenkern (Mehrfachauswahl-Rucksack per DP) steckt in `servicegrad-tag-demo` (dort mit Erlang C und Schichten, nicht mit Absatzkurven); er ist hier nicht neu, neu sind Kulisse und Befund.

**Reiter 2: Dinkelbach plus Mehrfachauswahl-Rucksack.** Der Gewinn je Besuch ist ein Bruch (Zähler: Summe m·V, Nenner: v0 + Summe V). Die Wurzelsuche nach Dinkelbach ersetzt ihn durch eine Folge
von Rucksackaufgaben: Mit λ aus dem letzten Schritt wird F(λ) = max Σ (m − λ)·V − λ·v0 gelöst (innere Aufgabe: Mehrfachauswahl-Rucksack, exakt per DP), dann ist λ der Gewinn je Besuch dieser Belegung.
Sinkt der Rest F(λ) auf null, ist λ das Optimum. Das ist Lehrbuchwissen (Dinkelbach, Bruchprogramme), hier selbst umgesetzt und geprüft.
Bei kleiner ganzzahliger Fläche reicht das weit über wenige Artikel hinaus; bei einer allgemeinen Breitengrenze je Artikel wäre die Aufgabe NP-schwer (Quelle nur als Kurzfassung gelesen, Désir u. a. 2022), diese Demo bleibt weit darunter.
"""

SIM_TEXT = """
Die Formel für den erwarteten Deckungsbeitrag je Besuch ist eine Definition. Hier wird sie mit einfachen Würfen gegengeprüft: Jeder Besuch wählt einen Artikel oder nichts nach den
Wahlwahrscheinlichkeiten des Plans (Zufall aus SplitMix64). Das Mittel der Simulation muss innerhalb weniger Standardfehler um den Wert der Formel liegen.
"""

NOT_INCLUDED = """
**Bewusst nicht enthalten:** Lage im Regal und Wege durch den Laden; Preise und Aktionen; Bestand, Leerstand und Nachschub (ein leeres Regal wäre eine Zensur der Nachfrage, siehe `zensierte-nachfrage-demo`);
Ladenwahl der Kundschaft; Fixkosten je Artikel und Mindestmengen je Lieferant; Mehrfachkäufe je Besuch; Nested Logit und nichtparametrische Wahlmodelle; Schätzung der Parameter aus Verkaufsdaten
(Nichtkauf ist im Handel unsichtbar); Mindestpräsentation im Modell mit Kundenwahl; echte Daten; jede Aussage über reale Händler. Ob die Größenordnungen der Verluste in einer realen Filiale gelten, ist nicht gemessen.

**Nicht verwechseln:** β ist im MNL die Elastizität der **Attraktivität**, nicht des Absatzes; die Absatzelastizität ist β·(1 − Kaufanteil des Artikels). In Reiter 1 ist β die Elastizität des Absatzes.
In Reiter 1 bringt bei β = 0,5 die doppelte Fläche 41 % mehr Absatz (2 hoch 0,5 gleich 1,41); im MNL wächst so die Attraktivität, der Absatz des Artikels weniger.
"""

MATH_READING_AID = """
**Lesehilfe.** Gegeben: Artikel mit Absatz- bzw. Attraktivitätskurven, eine Regalfläche von S Facings, Margen. Gesucht: die Facing-Zahl je Artikel, die den Deckungsbeitrag maximiert.
Reiter 1 (ohne Kundenwahl) ist ein Rucksackproblem mit unabhängigen Artikeln; Reiter 2 (mit Kundenwahl) koppelt die Artikel über den Nenner des MNL.

| Symbol | Bedeutung |
|---|---|
| i, j | Artikel (1 bis n) |
| s_i | Zahl der Facings (Packungsfronten nebeneinander) von Artikel i, ganzzahlig |
| S | Gesamtfläche des Regalabschnitts in Facings |
| u_i, l_i | Obergrenze und Mindestpräsentation (0 Facings oder mindestens l_i; Reiter 1, Familie B) |
| a_i, β_i | Absatzfaktor und Raumelastizität des Absatzes (Reiter 1) |
| m_i | Marge je Stück in Geldeinheiten (erfunden) |
| v_j, β_j | Attraktivitätsfaktor und Elastizität der Attraktivität (Reiter 2) |
| V_j(s) | Attraktivität von Artikel j bei s Facings, V_j(0) = 0 |
| v0 | Gewicht des Nichtkaufs; q0 ist der Anteil Nichtkauf im Gleichverteilungsplan |
| p_j | Wahlwahrscheinlichkeit von Artikel j |
| Π(s) | erwarteter Deckungsbeitrag je Besuch |
| λ | Hilfsgröße der Wurzelsuche nach Dinkelbach |
"""

MATH_FLAECHE = r"""
**Reiter 1: Fläche zuteilen (ohne Kundenwahl).** Absatz von Artikel i bei s Facings: $a_i\, s^{\beta_i}$, Deckungsbeitrag $t_i(s) = m_i\, a_i\, s^{\beta_i}$ für $s \ge 1$ und $t_i(0) = 0$.

$$\max_{s}\ \sum_{i=1}^{n} t_i(s_i)$$

$$\text{unter}\quad \sum_{i=1}^{n} s_i \le S,\qquad s_i \in \{0\} \cup \{l_i, l_i+1, \dots, u_i\},\ s_i \in \mathbb{Z}.$$

Ohne Mindestpräsentation gilt $l_i = 1$. Exakt per DP: $f_i(c) = \max_{s}\, \big(f_{i-1}(c-s) + t_i(s)\big)$ mit $f_0 \equiv 0$ und Ergebnis $f_n(S)$.
Der Marginal-Greedy nimmt je Schritt den größten Zuwachs je Facing; er ist bei konkaven $t_i$ (β ≤ 1) ohne Mindestpräsentation exakt (Lehrbuchstoff) und bei Mindestpräsentation nicht (Handbeispiel H2).
"""

MATH_SORTIMENT = r"""
**Reiter 2: Sortiment und Kannibalisierung (MNL).** Attraktivität $V_j(s) = v_j\, s^{\beta_j}$ für $s \ge 1$, $V_j(0) = 0$. Die Kundschaft kommt einzeln und wählt Artikel $j$ oder nichts mit

$$p_j(s) = \frac{V_j(s_j)}{v_0 + \sum_{k=1}^{n} V_k(s_k)},\qquad p_0(s) = \frac{v_0}{v_0 + \sum_{k} V_k(s_k)}.$$

Erwarteter Deckungsbeitrag je Besuch (Nichtkauf zählt als Besuch mit null):

$$\Pi(s) = \sum_{j=1}^{n} m_j\, p_j(s) = \frac{\sum_j m_j V_j(s_j)}{v_0 + \sum_j V_j(s_j)}.$$

$$\max_{s}\ \Pi(s)\quad\text{unter}\quad \sum_{j=1}^{n} s_j \le S,\qquad s_j \in \{0, 1, \dots, u\},\ s_j \in \mathbb{Z}.$$

Das Nichtkauf-Gewicht ist über den Anteil $q_0$ gesetzt, der im Gleichverteilungsplan mit reellen Facings $S/n$ je Artikel nichts kauft:

$$v_0 = \frac{q_0}{1-q_0}\sum_{j=1}^{n} v_j \left(\frac{S}{n}\right)^{\beta_j}.$$

**Dinkelbach.** Für $\lambda \ge 0$ sei

$$F(\lambda) = \max_{s}\ \sum_{j} (m_j - \lambda)\, V_j(s_j) - \lambda\, v_0 .$$

Ist $\lambda^\ast$ der optimale Wert von $\Pi$, so gilt $F(\lambda^\ast) = 0$; ist $F(\lambda) > 0$, so liefert die maximierende Belegung ein $\Pi$ größer als $\lambda$. Die Folge $\lambda_{k+1} = \Pi(s^k)$ steigt und endet beim Optimum
(Voraussetzung: $v_0 > 0$, endlich viele zulässige Belegungen). Die innere Aufgabe ist ein Mehrfachauswahl-Rucksack, exakt per DP.

**Planung, die Ausweichkäufe übersieht (separabel).** Einzelexperiment um den Ausgangsplan $\bar s$ (Facings gleich verteilt): der Artikel $j$ bei $s$ Facings, alle anderen bei $\bar s_k$, zählt nur seinen eigenen Beitrag

$$t_j(s) = \frac{m_j\, V_j(s)}{v_0 + V_j(s) + \sum_{k \ne j} V_k(\bar s_k)} .$$

Die Planung maximiert $\sum_j t_j(s_j)$ unter derselben Flächengrenze (exakte DP) und wird unter dem wahren $\Pi$ bewertet. **Verlust** (erste Zähleinheit): $100\,(1 - \Pi(s)/\Pi^\ast)$ Prozent.
**Zweite Zähleinheit:** nicht erreichter Anteil des möglichen Zuwachses gegenüber dem Ausgangsplan, $(\Pi^\ast - \Pi(s)) / (\Pi^\ast - \Pi(\bar s))$; beide Zahlen können für dieselbe Instanz weit auseinanderliegen (Handbeispiel H3).
**Nutzen der Kundschaft** im Modell (Log-Summe): $\ln\big((v_0 + \sum_j V_j)/v_0\big)$ in Nutzeneinheiten des Modells, nur unter der Annahme, dass die Kundschaft Vielfalt allein über dieses MNL bewertet.
**Elastizität:** $\partial \ln V_j / \partial \ln s_j = \beta_j$ (Attraktivität); $\partial \ln p_j / \partial \ln s_j = \beta_j\,(1 - p_j)$ (Absatz).
"""

MATH_MISSING = """
**Was das Modell nicht enthält:** Lage im Regal, Preise, Bestand und Leerstand, Fixkosten und Lieferantenmindestmengen, Mehrfachkäufe je Besuch, Ladenwahl der Kundschaft, Schätzung der Parameter aus Verkaufsdaten.
**Was es voraussetzt:** eine Kundschaft, die einem einzigen MNL folgt (Abschnitt E5 zeigt, was bei zwei Geschmacksgruppen geschieht), unabhängig gezogene Marge und Attraktivität (anders gekoppelt ändern sich die Zahlen),
erfundene Parameter. Alle Verluste sind Messungen dieser Modellwelt.
"""
