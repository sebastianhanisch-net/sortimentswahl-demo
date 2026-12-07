"""Konstanten: Regler-Grenzen, Raster der gefrorenen Messungen, Farben, Presets. Alle Zahlen sind Modellannahmen (erfundene Filiale)."""

# --- Reiter -------------------------------------------------------------------------------------------------------------------------------
TAB_FLAECHE = "Fläche zuteilen"
TAB_SORTIMENT = "Sortiment und Kannibalisierung"
TABS = (TAB_FLAECHE, TAB_SORTIMENT)
DEFAULT_TAB = TAB_SORTIMENT  # Schwerpunkt der Demo ist Reiter 2 (Plan: bauen mit Schwerpunkt Sortiment und Kannibalisierung)

# --- Zufall -------------------------------------------------------------------------------------------------------------------------------
SEED_MAX, DEFAULT_SEED = 999999, 35
BASIS = 2026120701   # erste Zahl jedes Zufallsstroms (stream(BASIS, Zweck, ...)): ändert man sie, ändern sich alle gefrorenen Tabellen
# Zweck je Strom (getrennte Zufalls-Seeds für Instanzen, Abstimmung und Bewertung, DEMO-PLAYBOOK §4)
P_FLAECHE_BEWERTUNG, P_FLAECHE_ABSTIMMUNG = 21, 22
P_MNL_HAUPT, P_MNL_Q0, P_MNL_MARGE = 31, 32, 33
P_REGELN_ABSTIMMUNG, P_REGELN_BEWERTUNG = 34, 35
P_SPITZE, P_KLASSISCH, P_FEHLER, P_FEHLER_HAT, P_GEMISCHT = 36, 37, 38, 39, 40
P_LIVE_INSTANZ, P_LIVE_STICHPROBE = 51, 52
P_SIMULATION, P_ENUM = 61, 62

# --- Reiter 1: Fläche zuteilen (separabel) --------------------------------------------------------------------------------------------------
F_BETA = {"klein": (0.1, 0.3), "mittel": (0.3, 0.6), "gross": (0.6, 1.0), "ueber1": (1.0, 1.5)}
F_BETA_LABEL = {
    "klein": "β 0,1 bis 0,3 (kleine Krümmung)",
    "mittel": "β 0,3 bis 0,6 (mittlere Krümmung)",
    "gross": "β 0,6 bis 1,0 (große Krümmung)",
    "ueber1": "β 1,0 bis 1,5 (Gegenfall: nicht konkav)",
}
F_QUELLE_LABEL = {"zufall": "Zufallsinstanz", "h1": "Handbeispiel H1 (Greedy exakt)", "h2": "Handbeispiel H2 (Mindestpräsentation)"}
F_TIGHT = (0.3, 0.5, 0.7)          # Fläche als Anteil der Summe aller Obergrenzen
F_GREEDY_LABEL = {"sprung": "mit Sprüngen", "einzel": "Einzelschritt (ein Facing mehr)"}
F_N_MIN, F_N_MAX, F_DEFAULT_N = 4, 30, 15
F_GRID_N = (8, 15, 30)             # Raster der gefrorenen Tabelle (Reiter 1)
F_REPS = 100                       # Instanzen je Zelle des Rasters (3 Artikelzahlen mal 3 Flächenanteile mal 100 = 900 je Zeile)
F_REPS_ABSTIMMUNG = 40             # Instanzen je Zelle für die Abstimmung (getrennter Zufallsstrom)
F_ROWS = (("A", "klein"), ("A", "mittel"), ("A", "gross"), ("A", "ueber1"), ("B", "klein"), ("B", "mittel"), ("B", "gross"))
F_LIVE_SAMPLE = 30                 # Live-Stichprobe

# --- Reiter 2: Sortiment und Kannibalisierung (MNL) ---------------------------------------------------------------------------------------
M_BETA = {"0.2-0.5": (0.2, 0.5), "0.5-0.9": (0.5, 0.9), "0.2-0.9": (0.2, 0.9)}
M_BETA_LABEL = {"0.2-0.5": "β 0,2 bis 0,5", "0.5-0.9": "β 0,5 bis 0,9", "0.2-0.9": "β 0,2 bis 0,9"}
M_MARGE = ((1.0, 1.0), (0.9, 1.1), (0.7, 1.3), (0.5, 1.5), (0.3, 1.5), (0.1, 1.9))
M_MARGE_LABEL = ("alle gleich (1,0)", "0,9 bis 1,1", "0,7 bis 1,3", "0,5 bis 1,5", "0,3 bis 1,5", "0,1 bis 1,9")
M_FLAECHE = (1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0)   # Facings je Artikel (S = Rundung von Faktor mal n)
M_QUELLE_LABEL = {"zufall": "Zufallsinstanz", "h3": "Handbeispiel H3 (Brot, Müsli, Aufstrich)"}
M_N_MIN, M_N_MAX, M_DEFAULT_N = 4, 30, 12
M_U = 5                             # Obergrenze Facings je Artikel (fest)
M_Q0_MIN, M_Q0_MAX, M_DEFAULT_Q0 = 0.05, 0.97, 0.30
M_GRID_N = (8, 12, 15, 20, 30)
M_GRID_SFAC = (1.25, 1.75, 2.5)
M_REPS = 100                        # Instanzen je Zelle des Hauptrasters
M_Q0_GRID = (0.05, 0.1, 0.3, 0.5, 0.7, 0.9, 0.97)
M_SERIES_N, M_SERIES_SFAC, M_SERIES_REPS = 12, 1.75, 200   # Reihen über q0 und Margenspanne: 12 Artikel, Fläche 21
M_RULE_REPS_TUNE, M_RULE_REPS_EVAL = 60, 200
M_SPITZE = ((12, 100), (20, 50))    # (Artikelzahl, Instanzen) für „gelistete Menge = Spitze der Margenrangfolge“
M_KLASSISCH_N, M_KLASSISCH_REPS = 12, 2000
M_LIVE_SAMPLE = 30

# --- E5: falsche Annahmen -------------------------------------------------------------------------------------------------------------------
FEHLER_ARTEN = ("beta_shift", "beta_noise", "v0", "marge", "geschmack")
FEHLER_LABEL = {
    "beta_shift": "alle β um einen festen Betrag falsch geschätzt",
    "beta_noise": "jedes β mit Zufallsfehler geschätzt",
    "v0": "Nichtkauf-Gewicht falsch geschätzt",
    "marge": "Margen zum Mittel hin geglättet (gleich angenommen)",
    "geschmack": "Kundschaft mit zwei Geschmacksgruppen (falsches Wahlmodell)",
}
FEHLER_STUFEN = {
    "beta_shift": (0.1, 0.2, 0.3),
    "beta_noise": (0.05, 0.1, 0.2),
    "v0": (2.0, 4.0, 8.0),
    "marge": (0.5, 0.75, 1.0),
    "geschmack": (1.0, 1.5, 2.0),
}
FEHLER_STUFE_NAME = {
    "beta_shift": "Betrag",
    "beta_noise": "Streuung",
    "v0": "Faktor",
    "marge": "Glättung zum Mittel",
    "geschmack": "Geschmacksstreuung h",
}
FEHLER_N, FEHLER_S, FEHLER_Q0, FEHLER_BETA, FEHLER_REPS = 12, 21, 0.3, (0.2, 0.9), 200
FEHLER_V0_FAKTOREN = (0.125, 0.25, 0.5, 2.0, 4.0, 8.0)
FEHLER_BETA_SHIFTS = (-0.3, -0.2, -0.1, 0.1, 0.2, 0.3)
FEHLER_BETA_NOISE = (0.05, 0.1, 0.2)
FEHLER_MARGE_LAMBDAS = (0.5, 0.75, 1.0)
FEHLER_V_NOISE = (0.1, 0.3, 0.5)
GEMISCHT_N, GEMISCHT_S, GEMISCHT_REPS = 8, (10, 14), 100
GEMISCHT_H = (0.0, 0.5, 1.0, 1.5, 2.0)

# --- Darstellung --------------------------------------------------------------------------------------------------------------------------
COLOR_OPT = "#2F6B65"
COLOR_SEP = "#d1495b"
COLOR_REF = "#9aa0a6"
COLOR_RULE = "#4c78a8"
COLOR_ALT = "#edae49"
COLOR_LINE = "#4c78a8"
SIM_VISITS, SIM_PLANS = 200000, 3   # Simulation einzelner Wahlen (Gegenprobe der Formel)

# --- Presets (je Reiter), Schlüssel = Namen der Regler -----------------------------------------------------------------------------------
DEFAULTS_FLAECHE = {"f_quelle": "zufall", "f_beta": "mittel", "f_min": False, "f_n": F_DEFAULT_N, "f_tight": 0.5, "f_greedy": "sprung", "f_seed": DEFAULT_SEED}
DEFAULTS_SORTIMENT = {
    "m_quelle": "zufall", "m_n": M_DEFAULT_N, "m_flaeche": 1.75, "m_beta": "0.2-0.9", "m_q0": M_DEFAULT_Q0, "m_marge": 4,
    "m_fehler_art": "beta_shift", "m_fehler_stufe": 1, "m_seed": DEFAULT_SEED,
}

PRESETS = {
    TAB_FLAECHE: {
        "Mittlere Krümmung (Voreinstellung)": {},
        "Kleine Krümmung (β 0,1 bis 0,3)": {"f_beta": "klein"},
        "Große Krümmung (β 0,6 bis 1,0)": {"f_beta": "gross"},
        "Mit Mindestpräsentation": {"f_min": True},
        "Handbeispiel H2": {"f_quelle": "h2"},
    },
    TAB_SORTIMENT: {
        "Standard (12 Artikel, 30 % Nichtkauf)": {},
        "Handbeispiel Brot, Müsli, Aufstrich (H3)": {"m_quelle": "h3"},
        "Starke Substitution (5 % Nichtkauf)": {"m_q0": 0.05},
        "Kaum Substitution (90 % Nichtkauf, Gegenfall)": {"m_q0": 0.9},
        "Gleiche Margen (Gegenfall)": {"m_marge": 0},
        "Falsches Wahlmodell (Geschmacksstreuung 1,5)": {"m_fehler_art": "geschmack", "m_fehler_stufe": 2},
        "30 Artikel": {"m_n": 30},
    },
}
PRESET_HELP = {
    "Mittlere Krümmung (Voreinstellung)": "15 Artikel, Absatzkurven mit β zwischen 0,3 und 0,6, keine Mindestpräsentation, Fläche 50 % der möglichen Facings.",
    "Kleine Krümmung (β 0,1 bis 0,3)": "Fast flache Absatzkurven: ein zusätzliches Facing bringt wenig. Hier verliert die Regel „Marge je Fläche zuerst“ am meisten.",
    "Große Krümmung (β 0,6 bis 1,0)": "Fast lineare Absatzkurven: jedes Facing bringt fast gleich viel. Hier verliert die Regel „proportional“ am meisten.",
    "Mit Mindestpräsentation": "Jeder geführte Artikel braucht 1 bis 3 Facings mindestens. Der Marginal-Greedy ist dann nicht mehr immer exakt.",
    "Handbeispiel H2": "Zwei Artikel, vier Facings, Artikel A erst ab 3 Facings führbar: der Greedy verliert 33,3 %. Von Hand nachrechenbar.",
    "Standard (12 Artikel, 30 % Nichtkauf)": "12 Artikel, Fläche 21 Facings (1,75 je Artikel), 30 % Nichtkauf im Gleichverteilungsplan, Margen 0,3 bis 1,5.",
    "Handbeispiel Brot, Müsli, Aufstrich (H3)": "Drei Artikel, drei Facings, höchstens zwei je Artikel: das Optimum listet den Verkaufsschlager mit der kleinsten Marge aus. Von Hand nachrechenbar.",
    "Starke Substitution (5 % Nichtkauf)": "Kaum jemand verzichtet: Wer den Artikel nicht findet, kauft einen anderen. Die Kannibalisierung zählt dann am meisten.",
    "Kaum Substitution (90 % Nichtkauf, Gegenfall)": "Fast alle kaufen nichts: Artikel nehmen sich fast nichts weg. Gegenfall zur Hauptaussage.",
    "Gleiche Margen (Gegenfall)": "Alle Artikel haben dieselbe Marge: dann geht durch Ausweichkäufe fast nichts verloren (Käufe wandern nur zwischen Artikeln gleicher Marge). Gegenfall zur Hauptaussage.",
    "Falsches Wahlmodell (Geschmacksstreuung 1,5)": "Die Kundschaft besteht aus zwei Gruppen mit verschiedenem Geschmack; geplant wird mit einem einzigen MNL (Abschnitt E5).",
    "30 Artikel": "Größte Instanz der App: 30 Artikel, Fläche 53 Facings. Das exakte Optimum kommt auf dem Prüfrechner in wenigen Millisekunden (auf Streamlit Cloud nicht gemessen).",
}

# --- Handbeispiele (Zahlen von Hand nachrechenbar; tests/test_handbeispiele.py rechnet sie unabhängig mit Brüchen nach) ---------------------------------
H1_TABLES = {"A": (0, 10, 17, 22, 25), "B": (0, 8, 12, 15), "C": (0, 6, 10)}   # Deckungsbeitrag je Facing-Zahl; Zuwächse fallen
H1_S = 5
H2_TABLES = {"A": (0, None, None, 13, 16), "B": (0, 8, 14)}                   # Artikel A erst ab 3 Facings führbar
H2_S = 4
H3_NAMES = ("Standardbrot", "Müsli", "Bio-Aufstrich")
H3_V = ((0, 6, 8), (0, 1, 2), (0, 4, 7))     # Attraktivität V(0), V(1), V(2)
H3_M = (1, 2, 2)                              # Marge je Stück
H3_V0, H3_S, H3_U = 3, 3, 2
