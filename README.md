# Phantombestand: Das System sagt „da“, das Regal ist leer – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-phantombestand-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`), Seite „Handel und Filiale“. *Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden.*

Eine erfundene Filiale mit **einem Artikel**: Stücke verschwinden unbemerkt (Schwund), das System bucht nur die Verkäufe ab und zeigt deshalb zu viel (**Phantombestand**, englisch
phantom inventory), und aufgefüllt wird nach dem Buchbestand, also zu wenig. Die Demo vergleicht fünf Regeln: nur die Jahresinventur („blind“), eine **Inventur alle T Tage**, die
Regel **„k Tage ohne Verkauf“**, das **Orakel** (täglich und kostenlos zählen, nur Vergleichsgröße) und einen **Bayes-Filter**, der den wahren Bestand aus den Verkäufen schätzt. Drei Reiter:
*Was kostet der falsche Bestand?*, *Wann zählen?*, *Schätzen statt zählen*. Die einfachen Regeln sind **exakt** gerechnet (eine Kette über die fehlenden Stücke, ohne Zufall); der Filter
und die Gegenprobe sind Simulationen mit bitgleichem Zufall (SplitMix64).

## Warum dieses Problem

Das System sagt „da“, das Regal ist leer: Wer nach dem Buchbestand auffüllt, bestellt nichts nach und verliert die Nachfrage, bis die nächste Zählung den Fehler aufdeckt. Zählen kostet aber
auch, und ein Verkauf unterhalb des Bestands unterscheidet die größeren Bestände nicht voneinander. Die Kernfragen: **Wie viel kostet der falsche Bestand? Wann lohnt das Zählen, und wann lohnt es gar nicht?
Wann reicht Schätzen?** Die Demo zeigt auch die Fälle, in denen die einfache Antwort („öfter zählen“) falsch ist.

## Befunde und Korrekturen

Zwei Fehler der Vorarbeit sind in dieser Demo behoben und mit der Demo selbst neu gemessen; die Zahlen unten stammen aus dem Code dieser Demo, nicht aus der Vorarbeit.

* **Der erste Filter war falsch.** Er fasste den Fehlbestand X ab 14 Stück zu einem Zustand zusammen („Deckel“). Ohne Zählung wächst X weit darüber; der Filter überschätzt dann den Bestand und füllt
  zu wenig auf. Bei μ = 1 und θ = 5 % kostet der Filter mit Deckel 14 **0,354** je Tag statt **0,152** mit dem Filter über den wahren Bestand P (31,0 % statt 5,2 % entgangene Nachfrage). Die App zeigt das als
  Lehrbeispiel (Reiter 3). Der Filter der Demo rechnet über P und braucht keine Obergrenze für den Fehlbestand (die Tafel über P ist endlich; der abgeschnittene Rest wird gemessen und lag unter 10⁻⁶).
* **Genau eine Jahresinventur.** Teilt der Zählabstand T die 364 Tage, fiele die letzte Regelzählung mit der Jahresinventur zusammen; diese Demo zählt sie einmal. Der Zählpreis, ab dem die blinde Regel
  die beste Inventur einholt, liegt deshalb bei **72,1**.
* **Suchbereich.** Die blinde Regel sucht S bis 60, die anderen Regeln bis 4 μ + 12. Bei sehr niedrigen Lagerkosten liegt das beste S der blinden Regel am Rand (die App meldet das); die Zahl ist dann
  eine obere Schranke für den Verlust, der bei unbegrenztem S bleibt; Überbestellen kann mehr bringen als gezeigt.

## Modell

Ein Artikel, Nachfrage D je Tag Poisson mit Mittel μ, Verkauf y = min(D, P) mit dem wahren Regalbestand P. Von den nach dem Verkauf verbliebenen Stücken verschwindet jedes mit der Wahrscheinlichkeit θ
je Tag unbemerkt (nur negative Fehler). Der Buchbestand B sinkt nur mit den Verkäufen; **Phantombestand** X = B − P ≥ 0. Aufgefüllt wird nach dem Buchbestand auf S (Lieferzeit 0). **Anfangszustand:** Am Tag 1 liegt das Regal voll und das System stimmt
(P₁ = B₁ = S, X₁ = 0, Zähler der Nullverkaufsregel 0; der Filter glaubt sicher an P = S). Ein Tag läuft in der Reihenfolge Verkauf, Schwund, (Zählung), Auffüllen. Eine **Zählung** setzt
B := P am Tagesende nach dem Schwund (Preis c). Horizont H = 364 Tage; am Ende gibt es genau eine Jahresinventur, die in jeder Regel anfällt und c kostet (nur beim Orakel kostet jede Zählung 0, auch diese).
Kosten je Tag = (p · entgangene Nachfrage + h · Bestand nach Schwund + c · Zählungen) / H mit p = 1 als reiner Recheneinheit (ein entgangener
Verkauf ist die Einheit; p ist weder Umsatz noch Marge noch ein Eurobetrag; in den Filterformeln der App steht p zusätzlich für einen möglichen Regalbestand), Lagerkosten h = 0,05 und Zählpreis c = 1 (Kosten einer Zählung in Einheiten eines entgangenen Verkaufs) als Standard (beides Regler).
Die Lagerkosten gelten für den Bestand nach Verkauf und Schwund, **vor** dem Auffüllen desselben Tages; aufgefüllte Stücke gehen erst am Folgetag in die Lagerkosten ein, soweit sie nach dem Verkauf dieses Tages noch im Regal liegen.
Das ist eine Festlegung der Demo und nicht weiter begründet; eine Umstellung auf den Bestand nach dem Auffüllen würde die Befunde ändern und ist nicht gerechnet.
Die Kosten je Tag sind eine Zufallsgröße (Nachfrage und Schwund sind zufällig); alle Kosten-, Verlust- und Zählzahlen dieser README sind Erwartungswerte (exakte Kette) bzw. Mittel über simulierte Artikel, auch die Zahl der Zählungen: Sie ist beim festen Zählabstand T fest,
bei der Nullverkaufsregel und bei der Zählung bei Verdacht zufällig. Herleitung und Formeln stehen im Expander 📐 der App, mit Lesehilfe; der Expander 💬 In einfachen Worten fasst die Demo ohne Formeln zusammen ([ausführlich erklärt](https://sebastianhanisch.net/phantombestand-erklaert.html)).

**Exakte Kette.** Wird nach dem Buchbestand aufgefüllt, ist B zu jedem Tagesanfang gleich S und P = S − X; der Zustand ist nur X (und für die Nullverkaufsregel der Zähler der Tage ohne Verkauf). Die Kette über 364 Tage wird
exakt gerechnet. Für den Filter gilt das nicht (er füllt nach der Schätzung auf); er wird simuliert, mit Regal und Buchbestand einzeln.

## Methodik

| Regel | Was sie tut | Stellgrößen |
|---|---|---|
| Nur Jahresinventur („blind“) | füllt nach dem Buchbestand auf und zählt einmal zum Jahresende | S |
| Inventur alle T Tage | zählt am Ende der Tage T, 2T, … unter 364 (Tageszähler t mod T = 0), danach Auffüllen auf S | T aus 7, 14, 28, 56, 91, 182; S |
| k Tage ohne Verkauf | zählt, sobald an k Tagen in Folge nichts verkauft wurde: Der Zähler der Tage ohne Verkauf steigt an jedem Tag ohne Verkauf, fällt bei einem Verkauf auf 0 zurück und wird nach jeder Zählung auf 0 gesetzt | k aus 2, 3, 5, 8, 13; S |
| Orakel | zählt täglich und kostenlos (jede Zählung kostet 0, auch die Jahresinventur; Vergleichsgröße, keine Regel eines Betriebs) | S |
| Bayes-Filter | führt eine Überzeugung über den wahren Bestand P (Start: sicher S), füllt nach der Schätzung auf (S − gerundeter Erwartungswert, eine Heuristik ohne Optimalitätsaussage); zählt außer der Jahresinventur nie | S; kennt θ und μ |

Jede einfache Regel gibt es in zwei Fassungen: **mit dem eingestellten S** und **abgestimmt** (S, bei der Inventur auch T, bei der Nullverkaufsregel auch k nach Kosten gewählt). Der Filter wird auf einem Zufallsstrom
abgestimmt (1500 Artikel) und auf einem anderen gemessen (3000 Artikel). Alle simulierten Regeln einer Zelle (Filter, Varianten, Gegenprobe) sehen dieselben Zufallszahlen (gemeinsamer Zufall); die einfachen Regeln sind exakt gerechnet und haben keinen Zufall.

Der Filter ist nicht gleich informiert wie die Inventur: Er kennt die Schwundrate und die Nachfrage. Reiter 3 prüft, was falsche Annahmen und eine zusätzliche „Zählung bei Verdacht“ ändern. Den Filter selbst
leitet die Demo nicht her (siehe `kalman-filter-demo`, `particle-filter-demo`).

Der Filter zählt außer der Jahresinventur nie (in den 18 gefrorenen Zellen im Mittel genau 1 Zählung); diese eine Zählung steht mit dem Zählpreis c in seinen Kosten, wie bei jeder einfachen Regel. Das Auffüllen nach dem gerundeten Erwartungswert ist eine Heuristik der Demo: Sie zeigt nicht,
dass sie optimal ist; S wird nach Kosten abgestimmt. Die Zusatzvariante **„Zählung bei Verdacht“** (Reiter 3) lässt den Filter zusätzlich zählen, sobald der geschätzte Fehlbestand E[X] = B′ − E[P′] (Buchbestand nach dem Verkauf minus erwarteter wahrer Bestand nach Verkauf und Schwund, in Stück)
mindestens τ erreicht (τ aus 2, 4, 8, 12); nach der Zählung glaubt der Filter wieder sicher an den gezählten Bestand. Der **Deckel** gehört zum Lehrbeispiel (Filter über den Fehlbestand X): Alle X ab dem Deckel gelten dort als ein Zustand; der Filter der Demo über P hat keinen.

Wörter der Demo: **abgestimmt** heißt: S (bei der Inventur auch T, bei der Nullverkaufsregel auch k) nach den geringsten Kosten gewählt. Das **Zufallsraster** sind die 120 festen Zufallsinstanzen (μ zwischen 0,3 und 3, θ zwischen 0,3 und 6 %, Zufalls-Seed 20261207). Ein **Buchstück** ist ein Stück des Buchbestands S zu Tagesbeginn; „fehlende Stücke je Buchstück“ ist der mittlere Phantombestand geteilt durch S.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen sind Modellannahmen (erfundene Raten und Kosten) und gelten nur unter den genannten Voraussetzungen; die Spalte „Test“ nennt den Beleg. Standardfall: μ = 1, θ = 2 % je Stück und Tag, h = 0,05, c = 1, S = 3, T = 28, k = 3, exakt gerechnet.

Bezugsgrößen: „% der Nachfrage“ und „verloren“ sind der Anteil der erwarteten entgangenen Nachfrage an der gesamten erwarteten Nachfrage μ · 364 der 364 Tage; Kosten sind Kosten je Tag in Einheiten eines entgangenen Verkaufs. „Zählungen im Jahr“ schließen die Jahresinventur ein, „Zählungen der Regel“ und „ohne Befund“ nicht;
„ohne Befund“ heißt: Es fehlte nichts, gezählt als Anteil der Regelzählungen. Das Orakel ist mit nach Kosten gewähltem S gerechnet (im Standardfall S = 3, dasselbe wie die Zeilen „S = 3“). Die Zählpreise der Tabelle sind in entgangenen Verkäufen angegeben. Genauigkeit: „72,1“ ist der Schnittpunkt (Bisektion, auf eine Stelle gerundet);
die „etwa 13“ und „etwa 83“ sind auf ganze Zählpreise gerundete Grenzen.

| Frage | Befund | Test |
|---|---|---|
| Was verliert das Orakel? | 2,3 % der Nachfrage (Orakel mit nach Kosten gewähltem S, im Standardfall S = 3) | `test_claims.py::test_orakel_verliert_2_3_prozent` |
| Nur Jahresinventur, S = 3? | 61,7 % der Nachfrage gehen verloren | `test_claims.py::test_nur_jahresinventur_mit_s_3_verliert_61_7_prozent` |
| Hilft Überbestellen? | mit abgestimmtem S = 18 noch 38,5 % verloren; Kosten 0,507 je Tag gegen 0,1225 beim Orakel (das 4,1-Fache) | `test_claims.py::test_nur_jahresinventur_abgestimmt_s_18_verliert_38_5_prozent_und_kostet_das_4_1_fache` |
| Inventur alle 28 Tage? | S = 3: 7,7 % verloren, 13 Zählungen im Jahr (einschließlich der Jahresinventur: 12 Regelzählungen und diese eine); abgestimmt (S = 4): 3,4 %, Kosten 0,1848 | `test_claims.py::test_inventur_alle_28_tage`, `test_claims.py::test_zaehlkonvention_je_befundzeile` |
| „k Tage ohne Verkauf“, k = 3? | S = 3: 10,4 % verloren; abgestimmt (S = 4): 6,4 %, 12,1 Zählungen, davon 33 % ohne Befund (Regelzählungen ohne die Jahresinventur; mit ihr 13,1 Zählungen im Jahr; „ohne Befund“: Es fehlte nichts) | `test_claims.py::test_nullverkaufsregel_k3`, `test_claims.py::test_zaehlkonvention_je_befundzeile` |
| Welches Maß für „falscher Bestand“? (sechs Maße) | blind abgestimmt (S = 18): 38,5 % entgangene Nachfrage (Anteil an μ · 364), 25,4 % Tage mit entgangener Nachfrage (Anteil der Tage, an denen die Nachfrage den Regalbestand übersteigt), 37,0 % Verkaufsverlust gegen das Orakel (in % der Orakel-Verkäufe), 99,1 % Tage mit Phantombestand (Anteil der Tage mit X > 0), 83,0 % fehlende Stücke je Buchstück (mittlerer Phantombestand geteilt durch S), 26,9 % Tage mit leerem Regal bei Buchbestand S (Anteil der Tage, an denen das System S zeigt und das Regal leer ist) | `test_claims.py::test_sechs_masse_gehen_weit_auseinander`, `test_claims.py::test_sechs_masse_definitionen` |
| Ab welchem Zählpreis ist die blinde Regel besser als die beste Inventur? | ab 72,1 (verglichen wird bei jedem Zählpreis jede Regel mit nach Kosten gewähltem S, die Inventur auch mit gewähltem T); gegenüber der besten der drei einfachen Regeln erst ab etwa 83 (bei 75 ist „k Tage ohne Verkauf“ noch billiger als die blinde Regel) | `test_claims.py::test_umkehrpunkt_72_1`, `test_claims.py::test_zaehlpreis_zwischen_72_und_83_null_regel_billiger_als_blind`, `test_model.py::test_umkehrpunkt_ist_der_schnittpunkt_und_liegt_ueber_der_alten_planzahl` |
| Welche der drei einfachen Regeln bei welchem Zählpreis? | Inventur bis etwa 13, „k Tage ohne Verkauf“ von etwa 13 bis etwa 83, danach die Jahresinventur allein (geprüft: bei 12 ist die Inventur, bei 14 „k Tage ohne Verkauf“, bei 82 noch „k Tage ohne Verkauf“, bei 83 die Jahresinventur allein am billigsten; jede Regel mit nach Kosten gewähltem S, T bzw. k) | `test_claims.py::test_beste_regel_nach_zaehlpreis` |
| Regalplatz auf 3 Stück begrenzt? (Regler „Regalplatz“ = größtes erlaubtes S, 2 bis 60; er begrenzt nur die Suche nach S bei den exakt gerechneten Regeln, nicht den Filter) | blind 61,7 % verloren, beste Inventur 7,7 %: dieselben Zahlen wie in den Zeilen „S = 3“, weil die Suche bei S = 3 endet (blind und Inventur wählen dann S = 3, die Inventur T = 28); das Modell kennt keine Grenze des Regals selbst, beim Filter liegt der größte wahre Bestand eines Artikels in allen 18 Zellen über S | `test_claims.py::test_regalplatz_3_blind_61_7_gegen_inventur_7_7`, `test_claims.py::test_filter_hat_keine_regalgrenze_wahrer_bestand_ueber_s` |
| Gegenfall: kleiner Schwund (θ = 0,1 %)? | Kosten der blinden Regel nur 17,7 % über dem Orakel; beste Inventur alle 182 Tage | `test_claims.py::test_kleiner_schwund_blind_17_7_prozent_ueber_dem_orakel` |
| Starker Schwund (θ = 5 %)? | blind 83,6 % verloren (abgestimmt 72,4 %), beste Inventur 7,8 % | `test_claims.py::test_starker_schwund_blind_verliert_83_6_und_abgestimmt_72_4_prozent` |
| Niedrige Lagerkosten (h = 0,005)? | das beste S der blinden Regel liegt am Rand der Suche (60), 25,3 % verloren; Inventur alle 56 Tage, S = 9: Kosten 0,0529 | `test_claims.py::test_niedrige_lagerkosten_blind_am_rand_der_suche` |
| Hohe Lagerkosten (h = 0,5)? | blind abgestimmt S = 2, Kosten 0,808; das Orakel lässt 37 % der Nachfrage liegen | `test_claims.py::test_hohe_lagerkosten_machen_kleines_s_billiger` |
| 120 Zufallsinstanzen (μ 0,3 bis 3, θ 0,3 bis 6 %): welche Regel gewinnt? | Inventur in 89, „k Tage ohne Verkauf“ in 31, blind in 0 Instanzen | `test_claims.py::test_raster_zaehlungen` |
| Wann gewinnt „k Tage ohne Verkauf“? | in diesem Zufallsraster nur bei μ ≤ 0,61 (größtes μ der 31 Instanzen: 0,608); bei μ ≥ 0,8 in 0 von 66, bei μ > 1,6 in 0 von 29; bei θ = 0,1 % und μ = 0,7 gewinnt sie außerhalb des Rasters noch knapp (−0,09 %: ihre Kosten gegenüber denen der besten Inventur, jeweils mit nach Kosten gewähltem T bzw. k und S, bei c = 1 und h = 0,05), die Grenze ist also keine feste Schwelle | `test_claims.py::test_raster_zaehlungen`, `test_raster_null_gewinnt_nur_bei_kleinem_mu`, `test_claims.py::test_null_regel_gewinnt_ausserhalb_des_rasters_noch_bei_mu_0_7` |
| Wie viel verliert „nur Jahresinventur“ mit abgestimmtem S im Raster? | 3,2 bis 84,0 % (Median 23,8 %); mehr als 10 % in 95, mehr als 20 % in 64, mehr als 50 % in 32 von 120 Instanzen | `test_claims.py::test_raster_zaehlungen` |
| Ist das Orakel billiger als jede einfache Regel? | in 120 von 120 Instanzen; die billigste einfache Regel kostet das 1,12- bis 1,90-Fache | `test_claims.py::test_raster_zaehlungen` |
| Zählabstand bei starkem Schwund? | bei θ ≥ 2 % ist das beste T höchstens 28 Tage in 43 von 43 Instanzen (bei θ < 1 % mindestens 91 Tage in 21 von 55) | `test_claims.py::test_raster_zaehlungen` |
| Bayes-Filter gegen die billigste einfache Regel (18 Zellen: μ 0,5 / 1 / 2, θ 0,1 bis 5 %)? | in 18 von 18 Zellen billiger (außerhalb von zwei Standardfehlern): 1,9 bis 30,9 % weniger Kosten als die billigste einfache Regel, 1,9 bis 33,5 % weniger als die beste Inventur; 3,7 bis 34,5 % über dem Orakel; Standardfehler höchstens 0,0003 | `test_claims.py::test_bayes_in_allen_18_zellen_billiger`, `test_bayes_datei_hat_18_zellen_und_getrennte_stroeme` |
| Bleibt das mit einem zweiten Zufalls-Seed (444)? | ja: 18 von 18 Zellen billiger (1,9 bis 31,1 % unter der billigsten einfachen Regel), dasselbe S in 18 von 18, größter Abstand der Filter-Kosten zwischen den Seeds unter 3 Standardfehlern des Abstands | `test_claims.py::test_bayes_zweiter_zufalls_seed_gleiche_ordnung` |
| Wächst der Vorteil mit dem Schwund? | ja, in jeder μ-Zeile | `test_claims.py::test_bayes_abstand_waechst_mit_dem_schwund` |
| Falsche Annahmen des Filters (24 Varianten: Rate Faktor 0,25 bis 4, μ Faktor 0,7 und 1,4, in den vier Zellen (μ; θ) = (1; 2 %), (1; 5 %), (0,5; 2 %), (2; 2 %))? | in 0 von 24 außerhalb von zwei Standardfehlern billiger als mit der richtigen Annahme; Rate falsch: +0,1 bis +27,1 %, μ falsch: −0,2 bis +3,2 %; in 1 von 24 teurer als die beste Inventur | `test_claims.py::test_falsche_annahmen` |
| Hilft die Auslöseregel „Zählen, sobald der geschätzte Fehlbestand τ erreicht“ (Zählpreis 1, 7 Zellen, τ aus 2, 4, 8, 12)? | in 0 von 7 billiger, in 1 gleich, in 6 teurer als der Filter allein (0,03 bis 4,5 % Mehrkosten); in 7 von 7 war das größte τ das beste; das größte geprüfte τ (12) liegt am Rand der geprüften Werte, der Befund heißt also nur, dass weniger Zählen besser war, und gilt bis τ = 12 (τ ist die Schwelle für den geschätzten Fehlbestand E[X] in Stück, siehe „Methodik“) | `test_claims.py::test_hybrid_zaehlen_bei_verdacht_hilft_nicht` |
| Was kostet der Deckel (alle Fehlbestände X ab dem Deckel als ein Zustand zusammengefasst)? | μ = 1, θ = 5 %: Deckel 14: 0,354 statt 0,152 (+133 %); Deckel 30: +27 %; Deckel 70: gleich; θ = 2 %: Deckel 14 +8,6 % | `test_claims.py::test_kappung_deckel_macht_den_filter_schlechter`, `test_oracle_phantombestand.py::test_deckel_14_macht_den_filter_schlechter` |
| Handbeispiel: drei Tage (S = 3, Nachfrage 1, 3, 2, ein Stück verschwindet am Tag 1) | ohne Zählung 1,05, mit Zählung nach Tag 1 und Zählpreis 1: 1,10 (Gegenfall), bei Zählpreis 0,5: 0,60 | `test_handbeispiele.py::test_h1_kosten_und_gegenfall` |
| Presets | Hilfetexte: μ = 0,5 / k = 8: die Inventur kostet 4,4 % mehr als die Regel (die Regel ist 4,2 % billiger); μ = 2 / k = 2 zählt etwa 6-mal im Jahr (Regelzählungen, ohne die Jahresinventur); bei Zählpreis 100 ist die blinde Regel die billigste einfache | `test_claims.py::test_preset_selten_verkauft_k_8_gegen_inventur`, `test_preset_schnelldreher_nullverkaufsregel_6_zaehlungen`, `test_preset_zaehlpreis_100_blind_ist_die_billigste_einfache_regel` |

Die gefrorenen Messungen (`phb_tab_regeln.json`, `phb_tab_bayes.json`) lassen sich neu erzeugen und nachprüfen (siehe „Lokal ausführen“); zwei Bayes-Zellen und drei Instanzen rechnet der Test bei jedem Lauf neu und vergleicht sie mit der Datei.

## Ehrliche Grenzen

* **Modell, nicht Handel.** Alle Raten und Kosten sind erfunden. Wie hoch Schwund und Phantombestand in einer echten Filiale sind, zeigt diese Demo nicht.
* **Nur negative Fehler.** Fehlbuchungen nach oben (das System zeigt weniger, als da ist), Falschwahl an der Kasse und Verderb sind nicht modelliert.
* **Ein Artikel, Lieferzeit 0.** Mehrere Artikel mit gemeinsamer Zählung (Zählpreis je Gang), Lieferzeit, Regal gegen Lager, Mindestmengen und Auffüllen in Packungen fehlen.
* **Nachfrage Poisson, konstant.** Ein Wochenprofil, Aktionen und Saison sind nicht Teil dieser Demo.
* **Lagerkostenbasis und Recheneinheit.** Die Lagerkosten gelten für den Bestand nach Verkauf und Schwund, vor dem Auffüllen desselben Tages; das ist eine Festlegung der Demo und nicht weiter begründet.
  Eine Umstellung auf den Bestand nach dem Auffüllen würde die Befunde ändern und ist nicht gerechnet. Der Satz p = 1 ist nur die Recheneinheit (ein entgangener Verkauf); er ist weder Umsatz noch Marge
  noch ein Eurobetrag, und die Kosten der Demo sind keine Geldbeträge.
* **Die Schwundrate ist eine Annahme.** In der Literatur ist dokumentiert, dass Buch und Regal auseinanderlaufen: Bei einem britischen Händler waren 39,4 % der Zählsätze negativ
  (das System zeigte also mehr als vorhanden; Rekik u. a. 2026, Journal of Business Logistics 47(3), ein Händler, 11 Läden, Volltext der arXiv-Fassung gelesen). Eine Rate je Stück und Tag lässt sich daraus nicht ableiten: Diese Demo übernimmt
  keine Feldzahl als eigene Aussage.
* **Quellen im Abstract-Stand.** Dass Buch und Regal in der Praxis abweichen (DeHoratius/Raman 2008, Management Science 54(4):627–641), die Regelform „Inspektion nach Schwelle“ (Kök/Shang 2007,
  Manufacturing & Service Operations Management 9(2):185–205) und die Schätzung des Bestands aus Verkäufen (DeHoratius/Mersereau/Schrage 2008, Manufacturing & Service Operations Management 10(2):257–277)
  sind bekannt; gelesen ist nur die Kurzfassung. Die Demo behauptet keine Neuheit der Methode.
* **Ein Artikel, eine Rate.** Die Zellen und das Zufallsraster sind Rechenbeispiele über erfundene Raten, keine Stichprobe von Artikeln; die Zählungen („89 von 120“) gelten für diese 120 Zufallsinstanzen bei Zählpreis 1 und Lagerkosten 0,05.
* **Filter und Inventur sind nicht gleich informiert.** Der Filter kennt Schwundrate und Nachfrage; die Inventur braucht beides nicht. Der Filter braucht Annahmen über Schwundrate und Nachfrage und gilt nur im Modell (ein Artikel, Lieferzeit 0); in den 24 geprüften Varianten falscher Annahmen (Rate Faktor 0,25 bis 4, μ Faktor 0,7 und 1,4, in 4 Zellen mit (μ; θ) = (1; 2 %), (1; 5 %), (0,5; 2 %), (2; 2 %)) blieb er in 23 billiger als die beste Inventur.

Weitere Grenzen der Messung: Die Filter-Zellen sind Simulationen (Zufalls-Seed 333). Mit einem zweiten Zufalls-Seed (444, Abstimmen und Messen neu) bleibt die Ordnung: 18 von 18 Zellen wieder billiger als die billigste einfache Regel, in 18 von 18 dasselbe S; mehr als zwei Zufalls-Seeds sind **nicht** geprüft.
Ob „billiger außerhalb von zwei Standardfehlern“ bei anderen Zählpreisen als 1 und anderen Lagerkosten als 0,05 gilt, zeigt nur der Live-Lauf des Reiters 3 bei der eingestellten Konstellation (S dort nicht abgestimmt).
Die Zählung bei Verdacht ist nur für den Zählpreis 1 gemessen. Die Demo ist im Browser **nicht** durchgeklickt (AppTest und Tests laufen, ein Lauf im Browser steht aus).

## Verifikation

* **Kern (exakt):** die Kette über (X, Zähler) gegen eine **dritte Umsetzung** mit ausdrücklichem Buchbestand (Pfadsumme, `tests/test_oracle_phantombestand.py`, `tests/test_handbeispiele.py`); Erhaltung der Wahrscheinlichkeit in jeder Übergangsmatrix, Randfälle (θ = 0, T = 1, k = 1, S = 1), Zählzahlen ohne Zufall (T = 7 gibt 52, T = 28 gibt 13, T = 182 gibt 2 Zählungen), Eigenschaften (mehr Schwund, mehr Verlust; häufiger zählen, weniger Verlust; Orakel nie teurer).
* **Orakel-Tests** (`tests/test_oracle_phantombestand.py`): Simulation gegen die Kette (|z| < 4); Überzeugung des Filters und Bestellmenge gegen eine **Aufzählung mit Wörterbüchern ohne Matrizen** an Einzelpfaden; erwartete Kosten des Filters gegen die **vollständige Aufzählung aller Verkaufsverläufe** einer Kleinstinstanz (S = 2, vier Tage); Filter über P gegen Filter über X ohne Deckel (Kosten je Artikel gleich); Deckel 14 schlechter; Poisson- und Binomialtafeln gegen scipy (wenn installiert).
* **Handbeispiele H1 bis H8** (`tests/test_handbeispiele.py`): drei Tage von Hand mit Gegenfall; ein Tag geschlossen (3/e − 1, 1/e); Bayes von Hand (1/2, 1 − 1/e, 1/(1 + 2/e)); Zählfolge und Wartezeit auf k Nulltage (8,85 Tage Wartezeit, Näherung 41,1 Zählungen im Jahr; exakt 40,9 bei μ = 0,5, θ = 0, S = 12, k = 3); kleinster Fall S = 1; Pfadsumme; drei Definitionen von „fehlerhaft“; Nullverkaufsregel bei μ = 2.
* **Zufall:** `phb_rng.py` ist eine bytegleiche Kopie der Vorlage `rng_splitmix64_exact.py`; `phb_zufall.py` zieht daraus Poisson und Binomial über Tabellen aus den vier Grundrechenarten (plattformstabil); feste Anker, Häufigkeiten gegen die Tafeln (`tests/test_zufall.py`). Die gefrorenen Dateien werden als Band (relative Toleranz) neu gerechnet.
* **Claims:** jede Zahl der Tabelle „Befunde“ in `tests/test_claims.py`; die README-Grenzen stehen wortgleich in der App (`tests/test_readme.py`).
* **Verdikte** (`tests/test_verdicts.py`): jede Schwelle und jede genannte Zahl an von Hand gesetzten Werten.
* **Presets, Layout, Oberfläche:** vollständig, innerhalb der Reglergrenzen, Standard-Preset gleich Standardeinstellung; die Presets behaupten Gegenfälle, die an der Kette nachgerechnet sind; Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben, jede Regleränderung hebt es auf (`tests/test_layout.py`); AppTest-Rauchtest (jeder Button, jeder Regler an Minimum und Maximum, jede der drei Ansichten) und Footer-Test.

## Tests

229 Tests (rund 75 Sekunden, ein Rechenkern), darunter:

- **Orakel** (`tests/test_oracle_phantombestand.py`, 19 Tests, jeweils ein anderer Rechenweg): Kette über X gegen die Pfadsumme mit ausdrücklichem Buchbestand; Simulation gegen die Kette (|z| < 4); Überzeugung des Filters und Bestellmenge gegen eine Aufzählung mit Wörterbüchern; erwartete Kosten des Filters gegen die vollständige Aufzählung aller Verkaufsverläufe einer Kleinstinstanz; Filter über P gegen Filter über X ohne Deckel; Deckel 14 schlechter; Poisson- und Binomialtafeln gegen scipy (`importorskip`).
- **Handbeispiele** (`tests/test_handbeispiele.py`, 20 Tests): H1 bis H8 von Hand oder geschlossen hergeleitet (drei Tage mit Gegenfall, ein Tag mit 3/e − 1 und 1/e, Bayes von Hand, Wartezeit auf k Nulltage, kleinster Fall, Pfadsumme, drei Definitionen von „fehlerhaft“, Nullverkaufsregel bei μ = 2).
- **Kette und Kern** (`test_model.py`, 30 Tests): Erhaltung der Wahrscheinlichkeit, Zählzahlen ohne Zufall, Randfälle (θ = 0, T = 1, k = 1, S = 1), Eigenschaften (mehr Schwund, mehr Verlust; häufiger zählen, weniger Verlust; Orakel nie teurer), Umkehrpunkt des Zählpreises; Zufall (`test_zufall.py`, 8 Tests): feste Anker und Häufigkeiten gegen die Tafeln.
- **Zahl → Test** (`test_claims.py`, 40 Tests): jede Zahl der Tabelle „Befunde“, dazu das Neurechnen einzelner Zellen und Instanzen gegen die gefrorenen Dateien (die vollständige Neurechnung ist `tools/phb_make_tabellen.py --check`) und der zweite Zufalls-Seed.
- **Verdikte** (`test_verdicts.py`, `test_evaluation.py`): jede Schwelle und jede genannte Zahl an von Hand gesetzten Werten.
- **Oberfläche:** Presets (`test_presets.py`), Layout je Reiter (`test_layout.py`), AppTest-Rauchtest (`test_app.py`, `test_app_ansichten.py`: jeder Knopf, jeder Regler an Minimum und Maximum, jede der drei Ansichten), Footer, Laufzeit-Importe, `modul_frisch`, README (`test_readme.py`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: drei Reiter, Expander „Wie wir das erreichen“, „Was die Demo nicht zeigt“, „Mathematische Formulierung“ |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu (Streamlit Cloud) |
| `phb_bayes.py` | Simulation (Regal und Buchbestand einzeln): einfache Regeln und Bayes-Filter über P und über X mit Deckel |
| `phb_constants.py` | Regler-Grenzen, feste Annahmen, Farben, Presets |
| `phb_evaluation.py` | Kennzahlen, Vergleiche, Rasterstatistik und Verdikte |
| `phb_frozen.py` | gefrorene Messungen: Zufallsraster, Bayes-Zellen, falsche Annahmen, Zählung bei Verdacht, Deckel |
| `phb_handbeispiel.py` | das Handbeispiel über drei Tage (ganze Zahlen) |
| `phb_layout.py` | fester Kopf (Stylesheet) |
| `phb_model.py` | exakte Kette über (X, Zähler), Regelsuche, Umkehrpunkt des Zählpreises |
| `phb_presets.py` | Permalink, Presets (Schnellstart, aktives Preset hervorgehoben), Zufalls-Seed-Button |
| `phb_rng.py` | SplitMix64 (bytegleiche Kopie der Vorlage des Portfolios) |
| `phb_tab_bayes.json` | gefrorene Bayes-Zellen (Simulation, Zufalls-Seed 333) |
| `phb_tab_regeln.json` | gefrorenes Zufallsraster der einfachen Regeln (exakt, 120 Instanzen) |
| `phb_tafeln.py` | Poisson- und Binomialtafeln aus den vier Grundrechenarten |
| `phb_texts.py` | Texte der App (Einleitung, Erklärtabellen, Grenzen, Formelblock) |
| `phb_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `phb_zufall.py` | Zufallsströme (Poisson, Binomial) aus SplitMix64 |
| `README.md` | diese Datei |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tools/phb_make_tabellen.py` | erzeugt und prüft die gefrorenen Dateien |
| `tests/` | Zufall, Kette, Handbeispiele, Orakel, Claims, Verdikte, Presets, Layout, AppTest, Footer, Laufzeit-Importe, README |
| `BAUSTAND.md` | Bauprotokoll: gebaute Teile, Abweichungen, Befehle zum Neurechnen |

## Bewusst nicht umgesetzt

* **Positive Fehler** (Fehlbuchungen nach oben), **Lieferzeit** und Verzug, **mehrere Artikel** mit gemeinsamer Zählung, **Verderb**, Regal gegen Lager: nicht modelliert, nicht gemessen.
* **Lagerkosten auf den Bestand nach dem Auffüllen:** nicht gerechnet; die Basis (Bestand nach Verkauf und Schwund, vor dem Auffüllen) ist eine Festlegung der Demo.
* **Wochenprofil, Aktionen, Saison:** die Nachfrage ist konstant Poisson.
* **Lernen der Rate und der Nachfrage aus den Daten:** der Filter bekommt beide als Annahme; Reiter 3 prüft nur, was falsche Annahmen kosten.
* **Echte Daten und eine reale Schwundrate, Aussagen über reale Filialen oder Händler, RFID:** nicht Teil dieser Demo; es gibt kein Preset „wie bei einem Händler“.
* **PDF-Export:** nicht umgesetzt; die Adresszeile spiegelt die Konfiguration, das genügt zum Teilen eines Szenarios.
* **Rückmeldungs-Knöpfe:** keine.

## Quellen

| Quelle | Gelesen | Verwendet für |
|---|---|---|
| Rekik, Oliva, Syntetos, Glock: „Inventory record inaccuracy in grocery retailing: Impact of promotions and product perishability, and targeted effect of audits“, Journal of Business Logistics 47(3), e70079, 2026, doi 10.1111/jbl.70079 (gelesen: arXiv 2506.05357, dritte Fassung) | Volltext der arXiv-Fassung (Abschnitte 3 bis 5 und Tabellen 1 bis 4; der Text kam über einen Textumsetzer, einen Drittdienst); die Zeitschriftenfassung und die Verlagsseite sind nicht gelesen, die Angaben zur Zeitschrift stammen von einer Hochschulseite | nur die Richtung: bei einem britischen Händler (11 Läden) waren 39,4 % der Zählsätze negativ; keine Rate, keine Kalibrierung |
| DeHoratius, Raman: „Inventory Record Inaccuracy: An Empirical Analysis“, Management Science 54(4), 2008, S. 627–641, doi 10.1287/mnsc.1070.0789 | Abstract (über die Literaturdatenbank IDEAS); Verlagsseite nicht erreichbar, Volltext nicht gelesen | Abweichungen zwischen Buch und Ist sind empirisch dokumentiert |
| Kök, Shang: „Inspection and Replenishment Policies for Systems with Inventory Record Inaccuracy“, Manufacturing & Service Operations Management 9(2), 2007, S. 185–205, doi 10.1287/msom.1060.0136 | Abstract | bekannte Regelform: Inspektion nach Schwelle |
| DeHoratius, Mersereau, Schrage: „Retail Inventory Management When Records Are Inaccurate“, Manufacturing & Service Operations Management 10(2), 2008, S. 257–277, doi 10.1287/msom.1070.0203 | Abstract bzw. Kurzfassung (über eine Suchzusammenfassung und einen Eintrag der Kellogg School); Heft und Seiten stammen daraus, Verlagsseite nicht erreichbar, Volltext nicht gelesen | bekannte Regelform: Überzeugung über den wahren Bestand aus den Verkäufen |
| Raman, DeHoratius, Ton: „Execution: The Missing Link in Retail Operations“, California Management Review 43(3), 2001, S. 136–152 | nur Sekundärquelle: Zusammenfassung der Redaktion der Chicago Booth Review; der Aufsatz selbst ist nicht gelesen (die frei zugängliche Fassung ist ein Scan ohne Text) | Hintergrund (Abweichungen zwischen Buch und Ist bei Händlern); keine Zahl der Demo |

Literaturwert-Tests gibt es nicht (keine Quelle mit einem Wert zu genau diesem Modell im Volltext); das ist offen. Weitere Grundlagenliteratur zu Bestandsfehlern, die genannt wurde, ist **nicht gelesen**: Kang/Gershwin 2005 (eine Suche blieb ohne Treffer) und Chen/Mersereau 2015 (Titel und Fundstelle nicht geprüft).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Gefrorene Messungen neu erzeugen oder prüfen (einzelner Rechenkern):

```bash
python tools/phb_make_tabellen.py regeln            # Zufallsraster neu rechnen (rund eine Minute)
python tools/phb_make_tabellen.py bayes             # Bayes-Zellen und Varianten neu rechnen (rund 13 Minuten)
python tools/phb_make_tabellen.py --check regeln    # nachrechnen und mit der Datei vergleichen
python tools/phb_make_tabellen.py --check bayes     # alle 18 Zellen nachrechnen
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [Handel und Filiale](https://sebastianhanisch.net/handel-filiale-optimierung.html).
