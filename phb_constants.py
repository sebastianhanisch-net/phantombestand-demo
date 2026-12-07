"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Alle Zahlen des Modells sind Annahmen (erfundene Raten, erfundene Kosten), keine Handelsdaten."""

# --- Regler ---------------------------------------------------------------------------------------------------------------------------------
MU_MIN, MU_MAX, DEFAULT_MU = 0.3, 3.0, 1.0            # Verkäufe je Tag (Poisson-Mittel der Nachfrage)
THETA_MIN, THETA_MAX, DEFAULT_THETA = 0.001, 0.06, 0.02   # Schwund je Stück und Tag (erfundene Rate)
S_MIN, S_MAX, DEFAULT_S = 1, 40, 3                    # Auffüllstand
T_MIN, T_MAX, DEFAULT_T = 2, 182, 28                  # Zählabstand der Inventur (Tage)
K_MIN, K_MAX, DEFAULT_K = 1, 13, 3                    # Tage ohne Verkauf bis zur Zählung
C_MIN, C_MAX, DEFAULT_C = 0.1, 200.0, 1.0             # Zählpreis (in entgangenen Verkäufen)
H_MIN, H_MAX, DEFAULT_H = 0.005, 0.5, 0.05            # Lagerkosten je Stück und Tag (in entgangenen Verkäufen)
SEED_MAX, DEFAULT_SEED = 999999, 7
ANSICHTEN = ("kosten", "zaehlen", "schaetzen")
ANSICHT_NAMEN = {"kosten": "Was kostet der falsche Bestand?", "zaehlen": "Wann zählen?", "schaetzen": "Schätzen statt zählen"}
PLATZ_MIN, PLATZ_MAX = 2, 60                          # Regalplatz (größtes erlaubtes S) im Abschnitt „Wann lohnt Zählen gar nicht?“

# --- feste Annahmen -------------------------------------------------------------------------------------------------------------------------
HORIZONT = 364                                         # Tage; am Ende genau eine Jahresinventur
BAYES_S_MAX = 15                                       # größter Auffüllstand, für den die App den Bayes-Filter live rechnet (Rechenzeit)
N_LIVE = 1000                                          # Artikel der Live-Simulation des Filters
N_GEGENPROBE = 2000                                    # Artikel der Live-Gegenprobe im Methoden-Expander
TAGE_PFAD = 60                                         # Länge des gezeigten Einzelpfads

# --- gefrorene Messungen ------------------------------------------------------------------------------------------------------------------
SEED_RASTER = 20261207                                 # Zufalls-Seed der 120 Zufallsinstanzen
N_RASTER = 120
SEED_BAYES = 333                                       # Zufalls-Seed der gefrorenen Bayes-Zellen (Abstimmen und Messen auf getrennten Strömen)
SEED_BAYES_2 = 444                                     # zweiter Zufalls-Seed: die 18 Zellen noch einmal (Robustheit der Ordnung)
ZELLEN_MU = (0.5, 1.0, 2.0)
ZELLEN_THETA = (0.001, 0.002, 0.005, 0.01, 0.02, 0.05)
FALSCH_FAKTOREN_THETA = (0.25, 0.5, 2.0, 4.0)
FALSCH_FAKTOREN_MU = (0.7, 1.4)
FALSCH_ZELLEN = ((1.0, 0.02), (1.0, 0.05), (0.5, 0.02), (2.0, 0.02))
HYBRID_TAUS = (2.0, 4.0, 8.0, 12.0)
HYBRID_ZELLEN = ((0.5, 0.02), (0.5, 0.05), (1.0, 0.01), (1.0, 0.02), (1.0, 0.05), (2.0, 0.02), (2.0, 0.05))
KAPPUNG_XMAX = (14, 30, 70)
KAPPUNG_ZELLEN = ((1.0, 0.02), (1.0, 0.05))

# --- Farben ---------------------------------------------------------------------------------------------------------------------------------
COLOR_REGAL = "#2F6B65"
COLOR_BUCH = "#c05a2b"
COLOR_BLIND = "#c05a2b"
COLOR_INVENTUR = "#4c78a8"
COLOR_NULL = "#8f6bb3"
COLOR_BAYES = "#2F6B65"
COLOR_ORAKEL = "#7a7a7a"
COLOR_OTHER = "rgba(150,150,150,0.55)"

# --- Presets (Schnellstart); S ist jeweils der Auffüllstand ohne Phantombestand (Orakel) ------------------------------------------------------
PRESETS = {
    "Standard (μ 1, Schwund 2 %)": {"mu": 1.0, "theta": 0.02, "s": 3, "t": 28, "k": 3, "c": 1.0, "h": 0.05},
    "Selten verkauft (μ 0,5, Schwund 1 %)": {"mu": 0.5, "theta": 0.01, "s": 2, "t": 56, "k": 8, "c": 1.0, "h": 0.05},
    "Starker Schwund (μ 1, Schwund 5 %)": {"mu": 1.0, "theta": 0.05, "s": 3, "t": 28, "k": 3, "c": 1.0, "h": 0.05},
    "Kleiner Schwund (μ 1, 0,1 %, Gegenfall)": {"mu": 1.0, "theta": 0.001, "s": 3, "t": 182, "k": 5, "c": 1.0, "h": 0.05},
    "Schnelldreher (μ 2, Schwund 2 %)": {"mu": 2.0, "theta": 0.02, "s": 5, "t": 28, "k": 2, "c": 1.0, "h": 0.05},
    "Zählung ist teuer (Zählpreis 100, Gegenfall)": {"mu": 1.0, "theta": 0.02, "s": 3, "t": 28, "k": 3, "c": 100.0, "h": 0.05},
}
PRESET_HELP = {
    "Standard (μ 1, Schwund 2 %)": "Ein Verkauf je Tag im Mittel, jedes Stück verschwindet mit 2 % je Tag unbemerkt (erfundene Rate). Auffüllstand 3, Zählpreis 1.",
    "Selten verkauft (μ 0,5, Schwund 1 %)": "Ein Verkauf alle zwei Tage, 1 % Schwund: Hier schlägt die Regel „k Tage ohne Verkauf“ die Inventur.",
    "Starker Schwund (μ 1, Schwund 5 %)": "Jedes Stück verschwindet mit 5 % je Tag (erfundene Rate): Ohne Zählung geht die meiste Nachfrage verloren.",
    "Kleiner Schwund (μ 1, 0,1 %, Gegenfall)": "Gegenfall: bei 0,1 % Schwund je Stück und Tag liegen die Kosten der Regel ohne Zählung nur 17,7 % über denen des Orakels (bei 2 %: 314 %).",
    "Schnelldreher (μ 2, Schwund 2 %)": "Zwei Verkäufe je Tag: Die Regel „k Tage ohne Verkauf“ löst bei k = 2 nur etwa 6-mal im Jahr aus und ist teurer als die Inventur.",
    "Zählung ist teuer (Zählpreis 100, Gegenfall)": "Gegenfall: Eine Zählung kostet so viel wie 100 entgangene Verkäufe, dann lohnt sich das Zählen nicht.",
}
