"""Texte der App (Einleitung, Erklärtabellen, Grenzen, Formelblock). Zahlen aus Messungen stehen hier nicht: Verdikte kommen aus `phb_evaluation`."""

import phb_constants as C

EINLEITUNG = """
In einer **erfundenen Filiale** liegt ein **Artikel** im Regal. Das System bucht nur die Verkäufe ab. Stücke, die unbemerkt verschwinden (**Schwund**: hier eine
erfundene Rate je Stück und Tag), bleiben im **Buchbestand** stehen und fehlen im **Regal**: Das System sagt „da“, das Regal ist leer (**Phantombestand**,
englisch phantom inventory). Aufgefüllt wird nach dem Buchbestand, also zu wenig.

Verglichen werden die Regeln nach ihren **Kosten**: Zählarbeit plus entgangene Verkäufe (dazu kleine Lagerkosten), gemessen in Einheiten eines entgangenen Verkaufs. Ein entgangener Verkauf kostet 1,
eine Zählung zunächst ebenfalls 1 (der Zählpreis, einstellbar). Das ist nur eine Recheneinheit, weder Umsatz noch Marge; wie viel das in Euro wäre, sagt die Demo nicht.

Die Demo fragt dreimal: **Was kostet der falsche Bestand?** und **Wann lohnt das Zählen, wann gar nicht?** (die ersten beiden Reiter), **Wann reicht Schätzen?**
(Reiter 3: ein Filter, englisch Bayes filter, schätzt den wahren Bestand aus den Verkäufen). *Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden*:
Schwundraten und Kosten sind Modellannahmen, keine Handelsdaten, und keine Zahl gilt für eine echte Filiale. Wer zuerst eine kurze Fassung ohne Fachwörter möchte, öffnet „💬 In einfachen Worten“. Weiter unten: die **Kernfragen** mit Verdikt und die
Expander **🔧 Wie wir das erreichen – vollständiger Methodenvergleich**, **🚧 Was die Demo nicht zeigt** und **📐 Mathematische Formulierung**.
"""

KOSTEN_ANNAHME = (f"Kosten je Tag in Einheiten eines entgangenen Verkaufs (p = 1 ist nur die Recheneinheit, weder Umsatz noch Marge noch ein Eurobetrag): Kosten = (p · entgangene Nachfrage + h · Bestand nach Schwund + c · Zählungen) / {C.HORIZONT} Tage. "
                  "Die Lagerkosten gelten für den Bestand nach Verkauf und Schwund, vor dem Auffüllen desselben Tages; das ist eine Festlegung der Demo und nicht weiter begründet, und eine Umstellung auf den Bestand nach dem Auffüllen würde die Befunde ändern und ist nicht gerechnet. "
                  "Am Ende des Jahres gibt es genau eine Jahresinventur, die in jeder Regel anfällt und den Zählpreis c kostet, auch beim Filter; nur beim Orakel kostet jede Zählung 0, auch diese.")

REGELN_TABELLE = """
| Regel | Was sie tut | Was sie nicht weiß | Stellgrößen |
|---|---|---|---|
| **Nur Jahresinventur** („blind“) | Füllt nach dem Buchbestand auf S auf und zählt einmal zum Jahresende. | Dass im Regal weniger liegt als im System steht. | S |
| **Inventur alle T Tage** | Zählt das Regal am Ende der Tage T, 2T, … unter 364 (Tageszähler t mod T = 0; die Zählung setzt das System auf den wahren Bestand) und füllt danach auf S auf. | Wann etwas fehlt: zählt auch, wenn nichts fehlt. | T, S |
| **k Tage ohne Verkauf** | Zählt, sobald an k Tagen in Folge nichts verkauft wurde (ein leeres Regal verkauft nichts). Der Zähler der Tage ohne Verkauf steigt an jedem Tag ohne Verkauf, fällt bei einem Verkauf auf 0 zurück und wird nach jeder Zählung auf 0 gesetzt. | Ob der Nullverkauf Zufall oder ein leeres Regal ist: bei häufigen Verkäufen löst die Regel kaum aus. | k, S |
| **Orakel** | Zählt täglich und kostenlos (jede Zählung kostet 0, auch die Jahresinventur). Nur Vergleichsgröße, nie eine Regel, die ein Betrieb hätte. | – | S |
| **Bayes-Filter** (Reiter 3) | Schätzt den wahren Bestand aus den Verkäufen (Start: sicher S) und füllt nach der Schätzung auf S auf (S − gerundeter Erwartungswert, eine Heuristik ohne Optimalitätsaussage). Zählt außer der Jahresinventur nie. | Er muss die Schwundrate θ und die Nachfrage μ kennen. | S (und θ, μ als Annahme) |

*Zwei Fassungen jeder Regel:* **mit dem eingestellten S** (Standardfassung: S wie ohne Phantombestand gewählt) und **abgestimmt** (S, bei der Inventur auch T, bei der
Nullverkaufsregel auch k nach Kosten gewählt; Suchbereiche: T aus 7, 14, 28, 56, 91, 182; k aus 2, 3, 5, 8, 13; S bis 4 μ + 12 bei diesen Regeln, bis 60 bei der blinden Regel).
"""

EXAKT_TEXT = f"""
**Was gerechnet wird.** Wird nach dem Buchbestand aufgefüllt (Lieferzeit 0), steht das System zu jedem Tagesanfang auf S, und der wahre Bestand ist P = S − X, wobei X die
fehlenden Stücke zählt. X wächst zwischen zwei Zählungen nur um den Schwund. Der Zustand ist deshalb nur X (und für die Regel „k Tage ohne Verkauf“ der Zähler der Tage ohne
Verkauf); die Kette über {C.HORIZONT} Tage wird exakt gerechnet, ohne Zufall. Zählungen setzen X auf 0.

**Anfangszustand.** Am Tag 1 liegt das Regal voll und das System stimmt: P₁ = B₁ = S, X₁ = 0 (der Zähler der Tage ohne Verkauf steht auf 0, der Filter glaubt sicher an P = S). Ein Tag läuft in der Reihenfolge
Verkauf, Schwund, (Zählung), Auffüllen.

**Erwartungswerte.** Die Kosten je Tag sind eine Zufallsgröße, weil Nachfrage und Schwund zufällig sind. Die Kette liefert ihren Erwartungswert; die Simulation das Mittel über die simulierten Artikel. Das gilt auch für die Zahl der
Zählungen: Sie ist beim festen Zählabstand T fest, bei der Regel „k Tage ohne Verkauf“ und bei der Zählung bei Verdacht zufällig.

**Wofür sie gilt.** Für Regeln, die nach dem Buchbestand auffüllen (blind, Inventur, Nullverkauf, Orakel). Für den Bayes-Filter gilt sie nicht: Er füllt nach der Schätzung auf, dann
ist der Buchbestand nicht S, und er wird simuliert (Reiter „Schätzen statt zählen“).

**Zählkonvention.** Zählungen fallen auf das Ende der Tage T, 2T, … unter {C.HORIZONT}; am Ende von Tag {C.HORIZONT} gibt es genau eine Zählung, die Jahresinventur. Fällt eine Regelzählung
auf Tag {C.HORIZONT}, ist sie diese Zählung und zählt nicht doppelt. Die Jahresinventur fällt in jeder Regel an und kostet den Zählpreis c; nur beim Orakel kostet jede Zählung 0, auch sie.
„Zählungen im Jahr“ schließen sie ein, „Zählungen der Regel“ und „ohne Befund“ nicht.

**Wie geprüft.** Die Kette wird in den Tests mit einer zweiten Rechnung verglichen (Pfadsumme über Buchbestand und Regal einzeln, ohne die Vereinfachung B = S), mit geschlossenen
Formeln (ein Tag, ein Stück) und mit der Simulation (Tab „Simulation“).
"""

SCHAETZEN_TEXT = """
**Was der Filter tut (ohne Herleitung; Filter allgemein siehe `kalman-filter-demo` und `particle-filter-demo`).** Der Filter führt eine Wahrscheinlichkeitsverteilung über den wahren
Bestand P. Jeden Tag: (1) Er sieht den Verkauf y. (2) Er gewichtet jede Möglichkeit mit der Wahrscheinlichkeit, y zu sehen. (3) Er verschiebt die Verteilung um y nach unten und lässt
den Schwund wirken. (4) Er füllt auf S auf, gemessen am geschätzten Bestand (Erwartungswert, gerundet). Das ist eine Heuristik der Demo ohne Optimalitätsaussage; S wird nach Kosten abgestimmt.
Zu Beginn glaubt der Filter sicher an P = S. Außer der Jahresinventur zählt er nie; diese eine Zählung steht mit dem Zählpreis in seinen Kosten.

**Zählung bei Verdacht (Zusatzvariante).** Der Filter zählt zusätzlich, sobald der geschätzte Fehlbestand E[X] (Buchbestand nach dem Verkauf minus erwarteter wahrer Bestand, in Stück) mindestens τ erreicht; danach glaubt er sicher an den
gezählten Bestand. Der Deckel gehört zum Lehrbeispiel (Filter über den Fehlbestand X, alle X ab dem Deckel gelten als ein Zustand); der Filter der Demo über den wahren Bestand hat keinen.

**Welche Tage etwas verraten.** Ein Verkauf unterhalb des Bestands unterscheidet die Bestände über y nicht voneinander: y < p hat für jedes p > y dieselbe Wahrscheinlichkeit. Er schließt nur
kleinere Bestände aus und stärkt p = y. Informativ sind Tage, an denen der Bestand ausverkauft ist (y = p), und Tage ohne Verkauf (bei leerem Regal sicher, bei vollem Regal unwahrscheinlich).

**Voraussetzungen.** Der Filter kennt die Schwundrate und die Nachfrage; die Inventur braucht beides nicht. Der Vergleich ist also „mit Wissen über die Rate“ gegen „ohne“, kein
Vergleich gleich informierter Verfahren. Reiter 3 prüft, was falsche Annahmen kosten.
"""

GRENZEN = """
* **Modell, nicht Handel.** Alle Raten und Kosten sind erfunden. Wie hoch Schwund und Phantombestand in einer echten Filiale sind, zeigt diese Demo nicht.
* **Nur negative Fehler.** Fehlbuchungen nach oben (das System zeigt weniger, als da ist), Falschwahl an der Kasse und Verderb sind nicht modelliert.
* **Ein Artikel, Lieferzeit 0.** Mehrere Artikel mit gemeinsamer Zählung (Zählpreis je Gang), Lieferzeit, Regal gegen Lager, Mindestmengen und Auffüllen in Packungen fehlen.
* **Nachfrage Poisson, konstant.** Ein Wochenprofil, Aktionen und Saison sind nicht Teil dieser Demo.
* **Lagerkostenbasis und Recheneinheit.** Die Lagerkosten gelten für den Bestand nach Verkauf und Schwund, vor dem Auffüllen desselben Tages; das ist eine Festlegung der Demo und nicht weiter begründet.
  Eine Umstellung auf den Bestand nach dem Auffüllen würde die Befunde ändern und ist nicht gerechnet. Der Satz p = 1 ist nur die Recheneinheit (ein entgangener Verkauf); er ist weder Umsatz noch Marge
  noch ein Eurobetrag, und die Kosten der Demo sind keine Geldbeträge.
* **Die Schwundrate ist eine Annahme.** In der Literatur ist dokumentiert, dass Buch und Regal auseinanderlaufen: In 11 Läden eines britischen Lebensmittelhändlers waren 39,4 % der gezählten Bestandssätze negativ
  (das System zeigte also mehr als vorhanden; Rekik u. a. 2026, Journal of Business Logistics 47(3), Volltext der arXiv-Fassung gelesen). Dieselbe Arbeit berichtet, dass DeHoratius und Raman (2008, Management Science
  54(4):627–641) in 37 Filialen eines US-Händlers Abweichungen zwischen Buch und Regal untersucht haben (hier nach Rekik u. a. zitiert). Eine Rate je Stück und Tag lässt sich daraus nicht ableiten: Diese Demo übernimmt
  keine Feldzahl als eigene Aussage.
* **Die Methode ist nicht neu.** Dass unbemerkter Schwund die Nachbestellung einfrieren kann, zeigen Kang und Gershwin in einer Simulation (IIE Transactions 37(9):843–859, 2005; gelesen in der Manuskriptfassung von 2004).
  Farias, Li und Peng (arXiv 2006.13126) nennen Kök und Shang (2007, Manufacturing & Service Operations Management 9(2):185–205) und DeHoratius, Mersereau und Schrage (2008, Manufacturing & Service Operations Management
  10(2):257–277) als Verfahren, die aus dem Verkaufsverlauf eines einzelnen Artikels Bestandsfehler erkennen oder ihre Folgen mindern; diese beiden Arbeiten sind nicht selbst gelesen. Die Demo behauptet keine Neuheit der Methode.
* **Ein Artikel, eine Rate.** Die Zellen und das Zufallsraster sind Rechenbeispiele über erfundene Raten, keine Stichprobe von Artikeln; die Zählungen („89 von 120“) gelten für diese 120 Zufallsinstanzen bei Zählpreis 1 und Lagerkosten 0,05.
* **Filter und Inventur sind nicht gleich informiert.** Der Filter kennt Schwundrate und Nachfrage; die Inventur braucht beides nicht. Der Filter braucht Annahmen über Schwundrate und Nachfrage und gilt nur im Modell (ein Artikel, Lieferzeit 0); in den 24 geprüften Varianten falscher Annahmen (Rate Faktor 0,25 bis 4, μ Faktor 0,7 und 1,4, in 4 Zellen mit (μ; θ) = (1; 2 %), (1; 5 %), (0,5; 2 %), (2; 2 %)) blieb er in 23 billiger als die beste Inventur.
"""

FORMEL_HINWEIS = ("Das Modell ist vollständig für Regeln, die nach dem Buchbestand auffüllen; der Filter in Reiter 3 verwendet dieselbe Dynamik und ordnet nach der Schätzung. "
                  "Nicht modelliert (siehe „Was die Demo nicht zeigt“): positive Fehler, Lieferzeit, mehrere Artikel.")
