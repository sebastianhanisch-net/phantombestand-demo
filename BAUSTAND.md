# BAUSTAND phantombestand-demo (Stück 2 der Seite „Handel und Filiale“)

Stand 2026-12-07, Sitzung `bau-phantom2` (setzt den Bau der Sitzung `bau-phantom` fort, die durch einen Ausfall der Sicherheitsprüfung gestoppt wurde, nicht durch einen Fehler im Inhalt).
Lokal gebaut, `git init -b main`, **nichts committet, nichts gepusht, kein Repo angelegt, nicht deployt**, keine Website-Änderung, kein Browser-Lauf, kein Docker.
Slug `phantom`, Präfix `phb_`, Port 11252 (laut Auftrag; kein Eintrag in `.claude/launch.json`).

## Bestandsaufnahme am Anfang (Schritt 1)

Beim Start lag der Bau weiter, als der Auftrag sagte: alle Module, die App mit drei Reitern und allen Expandern, beide gefrorenen Messdateien (mit der **Demo-eigenen** Neumessung, SplitMix64), die Tests und eine README bis auf den Abschnitt „Tests“ (Platzhalter `__TESTS__`) waren vorhanden. Nur `BAUSTAND.md` fehlte. Testlauf am Anfang: 212 grün, 2 rot (README-Platzhalter und die fehlende `BAUSTAND.md` in der Dateistruktur).

| Teil | Zustand am Anfang |
|---|---|
| Module `phb_*.py`, `modul_frisch.py`, `tools/phb_make_tabellen.py` | fertig |
| `app.py` (drei Reiter, Expander, Mathematik, Footer) | fertig |
| `phb_tab_regeln.json` (120 Instanzen, exakt), `phb_tab_bayes.json` (18 Zellen, falsche Annahmen, Zählung bei Verdacht, Deckel, **zweiter Zufalls-Seed 444**) | fertig, mit der Demo selbst gerechnet |
| Tests (Orakel, Handbeispiele, Claims, Verdikte, Presets, Layout, AppTest, Footer, Laufzeit-Importe, README) | fertig, 212 grün |
| README | fertig bis auf Abschnitt „Tests“; ein Satz veraltet (zweiter Zufalls-Seed als „nicht geprüft“ bezeichnet, obwohl die Datei ihn enthält) |
| `BAUSTAND.md`, Werkzeug-Läufe (`text_lint`, `readme_links`, `readme_test_counts`, `ruff`) | fehlte bzw. nicht dokumentiert |

## Was ich in dieser Sitzung geändert habe (nur Vorhandenes, das falsch oder unvollständig war)

1. **README Abschnitt „Tests“** gefüllt (214 Tests, Aufschlüsselung). Platzhalter weg.
2. **Zweiter Zufalls-Seed (444):** `phb_frozen.py` und die Datei enthielten die 18 Zellen mit Seed 444 schon, aber nichts las sie, und die README nannte die Robustheit „nicht geprüft“ (falsch). Neu: `phb_evaluation.bayes_zweiter_seed`, ein Satz unter der Zellentabelle in Reiter 3, ein Test (`test_claims.py::test_bayes_zweiter_zufalls_seed_gleiche_ordnung`), eine Zeile in der Zahl-→-Test-Tabelle, README-Satz auf „zwei Seeds geprüft, mehr nicht“ geändert.
3. `BAUSTAND.md` angelegt (diese Datei).
4. `.ruff_cache/` im Demo-Ordner entfernt (Werkzeug-Zwischenspeicher, nicht Teil der Demo).

Sonst nichts geändert, nichts überschrieben.

## Testzahlen

214 Tests, alle grün (rund 80 s, ein Rechenkern, `OMP_NUM_THREADS=1`).
Orakel `tests/test_oracle_phantombestand.py`: 19. Handbeispiele `tests/test_handbeispiele.py`: 19. Rest: Kette und Kern 30, Claims 30, Verdikte und Auswertung 37, Zufall 8, Presets 12, Layout 18, AppTest 15 (`test_app`, `test_app_ansichten`), `modul_frisch` 16, README 7, Footer 2, Laufzeit-Importe 1.

Werkzeuge (aus dem Website-Repo, nur lesend):
* `text_lint.py --demos ../phantombestand-demo --strict`: 0 Fehler, 0 Warnungen.
* `readme_links.py --offline --demos phantombestand-demo`: 0 Fehler, 0 Warnungen (7 Links).
* `readme_test_counts.py check phantombestand-demo`: 1 ok, 0 veraltet (README nennt 214, gesammelt 214).
* `ruff check .`: alle Prüfungen bestanden.
* `grep TODO|__TESTS__`: keine Treffer außer der Verbotsliste in `tests/test_readme.py` und dem Verweis darauf in dieser Datei.
* `phb_make_tabellen.py --check regeln`: 0 Abweichungen (alle 120 Instanzen neu gerechnet, Toleranz 1e-9).
* `phb_make_tabellen.py --check bayes`: 0 Abweichungen (alle 18 Zellen mit Zufalls-Seed 333 neu gerechnet, rund 10 Minuten).
* Zweiter Zufalls-Seed: die 18 Zellen mit Seed 444 in einem einmaligen Lauf (nicht Teil des Werkzeugs) neu gerechnet: 0 Abweichungen. Stichprobe der übrigen Teile (falsche Annahme Rate ×4 und μ ×1,4 bei μ = 1, θ = 2 %; Zählung bei Verdacht τ = 8 bei μ = 1, θ = 2 %; Deckel 14 und 70 bei μ = 1, θ = 5 %): 5 Zellen, 0 Abweichungen. **Nicht** vollständig neu gerechnet: die übrigen Varianten der Teile „falsche Annahmen“, „Zählung bei Verdacht“ und „Deckel“ (rund 65 Zellen, geschätzt eine halbe Stunde; `--check bayes` prüft nur die 18 Zellen).
* **Einmalige Gegenprobe der Kette gegen die unabhängige Kette der Nachprüfung** (`handel-planung\nachpruefung\phantom\np_kette.py`, nur gelesen, ohne Code der Demo): 420 Fälle (μ 0,5 / 1 / 2, θ 0,1 / 0,5 / 2 / 5 %, S 1 / 2 / 3 / 5 / 8, blind, Inventur alle 7 / 28 / 91 Tage, k = 2 / 3 / 5). Größte Abweichung: Kosten 5,1·10⁻¹⁴, entgangene Nachfrage 2,5·10⁻¹⁴, Zählungen 9,0·10⁻¹². Das ist kein Test der Demo (die Nachprüfung liegt außerhalb), nur diese Nachrechnung; im Test steht die Pfadsumme.
* Letzter Gesamtlauf nach allen Änderungen: **214 passed in 79 s**.

## Kernzahlen der Demo gegen den Plan (die Neumessung der Demo gilt)

Alle Zahlen: Modellannahmen (erfundene Raten und Kosten), Zählpreis c = 1, Lagerkosten h = 0,05, ein Artikel, Lieferzeit 0, nur Schwund.

| Größe | Plan / `NEUMESSUNG_bayes.md` | Demo (gefroren, Test) | Bemerkung |
|---|---|---|---|
| Orakel, μ = 1 | 2,3 % | 2,3 % | gleich |
| blind, S = 3, θ = 2 % | 61,7 % | 61,7 % | gleich |
| blind abgestimmt, θ = 2 % | S 18, 38,5 %, 0,5072 | S 18, 38,5 %, 0,507 | gleich |
| Inventur alle 28 Tage, θ = 2 %, abgestimmt | S 4, 3,4 %, 0,1875 | S 4, 3,4 %, **0,1848** | der Plan zählt bei T, das 364 teilt, die letzte Zählung doppelt; die Demo zählt die Jahresinventur genau einmal (Gegenrechnung mit der Kette der Nachprüfung: siehe unten) |
| Umkehrpunkt Inventur gegen blind | 36,1 (Plan, mit Doppelzählung); Nachprüfung 72,15 ohne Doppelzählung | **72,146** (angezeigt 72,1) | gleich der Nachprüfung (72,15 auf zwei Stellen gerundet); Test `test_umkehrpunkt_72_1` |
| Nullverkauf billiger als Inventur, Zufallsraster | 37 von 120, alle μ ≤ 0,61 (Plan, anderer Zufalls-Seed) | **31 von 120**, größtes μ 0,608; bei μ ≥ 0,8: 0 von 66; bei μ > 1,6: 0 von 29 | andere Instanzen (Zufalls-Seed 20261207, SplitMix64); Aussage „keine Schwelle, nur Anhalt“ bleibt |
| blind im Raster | 4,1 bis 86,8 % (Plan) | 3,2 bis 84,0 % (Median 23,8 %) | andere Instanzen |
| Orakel billiger als jede einfache Regel | 120 von 120 | 120 von 120 (Verhältnis 1,12 bis 1,90) | gleich |
| Bayes-Filter, 12 Zellen (θ ≥ 0,5 %) gegen beste Inventur | −6,9 bis −34,3 % (`NEUMESSUNG`, numpy-Zufall) | **−6,7 bis −33,5 %** (SplitMix64, Inventur mit einer Jahresinventur) | gleiche Ordnung, 12 von 12 billiger |
| Bayes-Filter, 18 Zellen (θ 0,1 bis 5 %) gegen billigste einfache Regel | nicht gemessen | **18 von 18 billiger** (außerhalb von zwei Standardfehlern), 1,9 bis 30,9 % weniger; gegen beste Inventur 1,9 bis 33,5 %; 3,7 bis 34,5 % über dem Orakel; zweiter Zufalls-Seed 444: 18 von 18, 1,9 bis 31,1 %, dasselbe S in 18 von 18 | die Zellen mit θ = 0,1 und 0,2 % sind neu (Plan: nur 6 Zellen K) |
| Deckel 14, μ = 1, θ = 5 % | 0,3482 gegen 0,1520 (30,4 gegen 5,2 %) | 0,354 gegen 0,152 (31,0 gegen 5,2 %) | gleiche Größenordnung, anderer Zufallsstrom |
| falsche Rate im Filter | +4 bis +28 %, keine Zelle besser | +0,1 bis +27,1 % (θ), −0,2 bis +3,2 % (μ), 0 von 24 besser, 1 von 24 teurer als die beste Inventur | wie `NEUMESSUNG` (Ausnahme μ = 2, θ = 2 %, Faktor 4) |
| Zählung bei Verdacht | 7 von 7 Zellen teurer als Filter allein | 6 teurer, 1 gleich (außerhalb von zwei Standardfehlern), bestes τ = größtes geprüftes τ in 7 von 7 | der Plan-Satz „Hybrid senkt 24 bis 32 %“ steht nirgends |

## Entscheidungen (konservativ, ohne Rückfrage)

* **Filter ohne Kappung:** der Filter der Demo rechnet über den wahren Bestand P (Tafel 3S + 6, Randmasse wird gemessen und ist in allen 18 Zellen < 1e-6); der Filter über X mit Deckel (14, 30, 70) bleibt nur als Lehrbeispiel („Rechenfehler der Planung“) und als zweiter Rechenweg im Orakel-Test.
* **Eine Jahresinventur:** teilt T die 364 Tage, zählt die Demo am Jahresende einmal (Plan zählte doppelt); Umkehrpunkt entsprechend.
* **Wertebereich θ:** Regler 0,001 bis 0,06, beschriftet „erfundene Rate“; Presets ohne „typisch“-Wert (Plan Z5b).
* **Nicht gebaut, bewusst:** Preset „Handbeispiel H1“ (das Handbeispiel steht im Expander-Tab „Handbeispiel“), Quantil-Politik des Filters, Wochenprofil, Fehlalarme des Filters, `phb_tab_kosten.json` (die c- und h-Kurven rechnet die App live exakt, unter 0,01 s je Zelle), getrennte `phb_rules.py` (Regeln stehen in `phb_model.py`). Alles als Grenze in README und App genannt oder nicht behauptet.
* **Quellen:** Stufen wie im Plan (Rekik u. a. Volltext, übrige Abstract); keine Feldzahl als eigene Aussage; „65 %“, „41 %“, „+11 %“ stehen nirgends (Test).
* **Footer:** der Standard-Footer steht in `app.py` und in `tests/test_footer.py` geprüft; `set_demo_footer.py` nicht aufgerufen (die Demo ist nicht auf der Website registriert, das Werkzeug schreibt dorthin).
* **Claim:** Die Sitzung `bau-phantom` hält den Claim auf `phantombestand-demo` weiter; ohne `--force` konnte ich ihn nicht übernehmen und habe ihn nicht erzwungen. Im Ordner arbeitete in dieser Zeit nur diese Sitzung.

## Was fehlt oder unsicher ist

* **Nicht geprüft:** Browser (Aussehen, Spaltenbreiten, Diagramme, Rechenzeit der Live-Simulation im Browser), Linux-/Docker-Lauf (die Simulationen sind als Band getestet, die Neurechnung der gefrorenen Dateien als enge Toleranz 1e-9; ob Linux dieselben Bits liefert, ist offen), Streamlit Cloud (Python 3.14).
* **Offen für den Auftraggeber:** Repo in `sebastianhanisch-net`, Deploy, `claim_review.py` (Aussagenprüfung), Erklärseite, Website-Einbindung und Rückverweise (`zensierte-nachfrage-demo` u. a.), `set_demo_footer.py` nach Einbindung.
* **Quellen:** DeHoratius/Raman, Kök/Shang, DeHoratius/Mersereau/Schrage nur auf Abstract-Stand; Rekik u. a. Volltext über einen Umsetzer; keine Zeitschriftenseite gelesen.
* **Unsicher:** (a) Ob die Konvention „genau eine Jahresinventur“ die ist, die der Auftraggeber will (der Plan zählte doppelt; die Nachprüfung empfiehlt, die Konvention zu nennen oder zu bereinigen; die Demo nennt sie in README, App und Test). (b) Die Zählung bei Verdacht ist nur für Zählpreis 1 gemessen. (c) Der Vorteil des Filters gilt nur bei bekannter Rate und bekanntem μ und nur im Modell; Wochenprofil und Quantil-Politik der Neumessung sind in der Demo nicht nachgebaut. (d) Einzelne Zellen der 18 sind Simulationen mit Standardfehler bis 0,0003; die Aussage „billiger“ gilt außerhalb von zwei Standardfehlern.

## Nachrechnen

Immer im Demo-Ordner, mit `OMP_NUM_THREADS=1`, Test-venv (`..\_venvs\test\Scripts\python.exe -X utf8 ...`):

```
python -m pytest -q                                     # 214 Tests, rund 80 s
python tools/phb_make_tabellen.py --check regeln        # 120 Instanzen neu rechnen und vergleichen (rund eine Minute)
python tools/phb_make_tabellen.py --check bayes         # 18 Zellen neu rechnen und vergleichen (rund 13 Minuten)
python tools/phb_make_tabellen.py regeln | bayes | bayes2   # Dateien neu erzeugen (nur mit Absicht; schreibt phb_tab_*.json)
python ../sebastianhanisch-website/tools/text_lint.py --demos ../phantombestand-demo --strict
python ../sebastianhanisch-website/tools/readme_links.py --offline --demos phantombestand-demo
python ../sebastianhanisch-website/tools/readme_test_counts.py check phantombestand-demo
ruff check .
```

## Nach der Aussagenprüfung

Stand 2026-12-07, Paket P2 (`handel-planung/aussagenpruefung/aussagen_P2.json`). Nur Texte und Tests geändert; Rechenlogik, gefrorene Dateien, Seeds und Parameter unverändert. **Nichts committet, nichts gepusht, keine Kachel-Datei** (die Demo hat keine Kachel).

**Geändert (README, App, Verdikt- und Hilfetexte):**
* Suchbereich: „obere Schranke für den Verlust, der bei unbegrenztem S bleibt; Überbestellen kann mehr bringen als gezeigt“ (README, `app.py`); die Richtung war umgekehrt (bei h = 0,005 sinkt der Verlust über S = 60 hinaus von 25,3 auf 22,4 und 18,6 %).
* „Fünf Maße“ wird „Sechs Maße“ (Überschrift in `app.py`, README mit dem Verkaufsverlust 37,0 %, Docstring; Testname `test_sechs_masse_gehen_weit_auseinander`; die Funktion heißt aus Rücksicht auf Aufrufer weiter `fuenf_masse`).
* Zählpreis-Frage in der README umformuliert (ab 72,1 gegen die beste Inventur, gegenüber der besten einfachen Regel erst ab etwa 83); `verdict_zaehlpreis` behauptet nicht mehr „kein Zählen lohnt“ (bei c = 75 ist „k Tage ohne Verkauf“ noch billiger als die blinde Regel: 0,6916 gegen 0,7105).
* „Nur bei μ ≤ 0,61“ als Eigenschaft des Zufallsrasters gekennzeichnet (bei θ = 0,1 % und μ = 0,7 gewinnt die k-Regel noch mit −0,09 %, bei μ = 0,75 nicht); „nur Jahresinventur“ im Raster ist die mit abgestimmtem S.
* Falsche Annahmen: „außerhalb von zwei Standardfehlern“ ergänzt; Grenzen-Punkt in README, `GRENZEN` und `verdict_bayes_gesamt` (Filter braucht Annahmen, blieb in 23 von 24 Varianten billiger als die beste Inventur, statt „gilt nur bei bekannter Rate“).
* „Zählen bei Verdacht“: Auslöseregel und Zählpreis 1 in der README genannt. Preset μ = 0,5 / k = 8: „Inventur kostet 4,4 % mehr als die Regel (die Regel ist 4,2 % billiger)“.
* Verkauf unterhalb des Bestands: `SCHAETZEN_TEXT`, README-Satz und Beschriftung der Überzeugungs-Abbildung korrigiert (er unterscheidet die Bestände über dem Verkauf nicht, schließt kleinere aus und stärkt p = y; die Verteilung bleibt nur unverändert, wenn sie dort keine Masse hat).
* „Tage mit Phantombestand“: statt „fast immer nahe 100 %“ jetzt „meist 90 bis 100 % (90 von 120 Rasterinstanzen mindestens 90 %, kleinster Wert 67 %)“.
* Filter über P: „keine Obergrenze für den Fehlbestand (Tafel endlich, Rest unter 10⁻⁶)“; gemeinsamer Zufall nur für die simulierten Regeln; Wartezeit-Satz („Näherung 41,1, exakt 40,9“); Claims-Satz („jede Zahl der Tabelle Befunde“).

**Nicht übernommen:** `app.py` Zeile 144 („Inventur liegt bei jedem S darunter“, Urteil „mit Einschränkung“, Vorschlag leer: kein klarer Verbesserungstext, der Satz folgt aus der Zählung, die den Fehlbestand nur auf 0 setzt). Preset-Hilfetexte unverändert (belegt). Quellen (Rekik u. a., DeHoratius u. a., Kök/Shang) unverändert, da der Bericht sie nicht prüfen konnte.

**Codeverdacht des Berichts (nicht behoben, nur Text):** (1) `verdict_zaehlpreis` gab nur den Inventur-Umkehrpunkt wieder (Text jetzt angepasst, Rechnung gleich); (2) die Abbildungs-Beschriftung widersprach dem Filter selbst (Text angepasst). Kein Rechenfehler gefunden.

**Neue Tests (7):** `test_zaehlpreis_zwischen_72_und_83_null_regel_billiger_als_blind`, `test_null_regel_gewinnt_ausserhalb_des_rasters_noch_bei_mu_0_7`, `test_ueberbestellen_ueber_den_rand_der_suche_bringt_mehr`, `test_tage_mit_phantombestand_liegen_im_raster_meist_hoch_aber_nicht_immer_nahe_100`, `test_filter_ueber_p_hat_endliche_tafel_mit_gemessenem_rest` (alle `test_claims.py`), `test_h3_verkauf_unterhalb_des_bestands_unterscheidet_nur_die_bestaende_bis_zum_verkauf` (`test_handbeispiele.py`), `test_korrigierte_aussagen_der_aussagenpruefung_stehen_in_readme_und_app` (`test_readme.py`); erweitert: `test_falsche_annahmen`, `test_preset_selten_verkauft_k_8_gegen_inventur`, `test_verdict_zaehlpreis_unter_und_ueber_dem_umkehrpunkt`, `test_verdict_bayes_gesamt_darunter_und_gemischt`, `test_h4_zaehlrate_gegen_die_kette`.

**Testzahl:** 221 Tests (vorher 214), alle grün, 75 s gemessen (ein Rechenkern). `readme_test_counts.py check`: 1 ok; `text_lint.py --strict`: 0 Fehler, 0 Warnungen; `readme_links.py --offline`: 0 Fehler; `ruff check`: bestanden. Die Aufteilung oben unter „Testzahlen“ (214) beschreibt den Stand vor der Aussagenprüfung; Claims jetzt 35, Handbeispiele 20, README 8.

## Nach der Erklärseite (Bezugsgrößen und Konventionen)

Stand 2026-12-07, Quelle: `handel-planung/erklaerseiten/phantombestand_auffaelligkeiten.md`. Nur Texte und Tests geändert; Rechenlogik, gefrorene Dateien, Seeds und Parameter unverändert. Nichts committet, nichts gepusht.

* README (Modell, Methodik, Befunde) und App (`phb_texts.py`, `app.py`) nennen jetzt: Anfangszustand, Zählerlogik der T- und der k-Regel, Zählkonvention je Befundzeile (mit/ohne Jahresinventur), Jahresinventur in den Kosten jeder Regel (beim Orakel 0), Zählverhalten und Heuristik des Filters, E[X] und τ der Zählung bei Verdacht, Deckel, Bezug von „% der Nachfrage“, Definitionen der sechs Maße und von „Buchstück“, Standardfall mit S, T, k, S des Orakels, Bezug der −0,09 %, Genauigkeit der Zählpreisgrenzen, Regalplatz = größtes erlaubtes S, die vier Zellen der falschen Annahmen, Zeitpunkt der Lagerkosten, Kosteneinheit in der Einleitung.
* Neue Tests (5, alle `test_claims.py`): `test_sechs_masse_definitionen`, `test_zaehlkonvention_je_befundzeile`, `test_filter_zaehlt_nur_die_jahresinventur_und_zahlt_dafuer_c`, `test_falsche_zellen_stehen_in_readme_und_gefrorener_datei`, `test_filter_hat_keine_regalgrenze_wahrer_bestand_ueber_s`; erweitert: `test_regalplatz_3_blind_61_7_gegen_inventur_7_7`.
* Testzahl: 226 (vorher 221), alle grün.
* Nicht geändert, weil nicht aus dem Code ableitbar: Begründung der Lagerkostenbasis, Umsatz oder Marge bei p, englische Fachbegriffe, Quellenlage (Titel, „Umsetzer“, Grundlagenliteratur).
