"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt Zahlen, nicht Seeds. Der Test prüft die Grenzen (>= 0,10; < Referenz; zwei Standardfehler)
und jede genannte Zahl direkt."""

import phb_evaluation as ev


# ---------------------------------------------------------------- Kernfrage 1

def test_verdict_kosten_warnung_ab_zehn_prozent_verlust_mit_abgestimmtem_s():
    kind, text = ev.verdict_kosten(1.0, 0.02, 3, 0.05, 0.30, 5, 0.12, 0.40)
    assert kind == "warning"
    assert "μ = 1,0 und 2,0 % Schwund" in text
    assert "**30,0 %** der Nachfrage verloren (Auffüllstand S = 3)" in text
    assert "Orakel, das täglich kostenlos zählt, verliert 5,0 %" in text
    assert "abgestimmten S = 5 bleiben **12,0 %** verloren (Kosten 40 % über dem Orakel)" in text
    assert "Voraussetzungen: erfundene Rate" in text


def test_verdict_kosten_grenze_bei_zehn_prozent_ist_einschliesslich():
    assert ev.verdict_kosten(1.0, 0.02, 3, 0.05, 0.30, 5, 0.10, 0.2)[0] == "warning"
    kind, text = ev.verdict_kosten(1.0, 0.001, 3, 0.02, 0.05, 4, 0.0999, 0.03)
    assert kind == "info"
    assert "Hier schadet der falsche Bestand wenig" in text and "S = 4 verliert die Regel ohne Zählung 10,0 % der Nachfrage" in text
    assert "(Orakel: 2,0 %)" in text and "3 % über denen des Orakels" in text


# ---------------------------------------------------------------- Kernfrage 3 (Umkehrpunkt)

def test_verdict_zaehlpreis_unter_und_ueber_dem_umkehrpunkt():
    kind, text = ev.verdict_zaehlpreis(12.34, 1.0)
    assert kind == "info" and "etwa **12,3 entgangenen Verkäufen je Zählung**" in text and "Zählpreis 1,0 liegt darunter: Zählen lohnt sich" in text
    text2 = ev.verdict_zaehlpreis(12.34, 12.34)[1]                      # genau am Umkehrpunkt: nicht darunter
    assert "liegt darüber" in text2
    assert "liegt darüber" in ev.verdict_zaehlpreis(12.34, 100.0)[1]
    # Der Umkehrpunkt gilt nur für Inventur gegen blind: die Regel „k Tage ohne Verkauf“ kann darüber noch billiger sein (Aussagenprüfung)
    assert "kein Zählen" not in text2 and "kann noch billiger sein" in text2 and "nicht mehr billiger als die Jahresinventur allein" in text2


def test_verdict_zaehlpreis_ohne_umkehrpunkt_nennt_die_obergrenze():
    kind, text = ev.verdict_zaehlpreis(None, 1.0, 1000.0)
    assert kind == "info" and "bis zu einem Zählpreis von 1000 entgangenen Verkäufen keinen Umkehrpunkt" in text


# ---------------------------------------------------------------- Regalplatz

def test_verdict_platz_grenze():
    kind, text = ev.verdict_platz(8, 8, 0.1, 0.05, 0.02)
    assert kind == "info" and "begrenzt die Regeln hier nicht" in text and "ist 8" in text
    kind, text = ev.verdict_platz(3, 8, 0.25, 0.10, 0.03)
    assert kind == "warning"
    assert "Regalplatz auf 3 Stück begrenzt (die blinde Regel wollte S = 8)" in text
    assert "**25,0 %**" in text and "die beste Inventur 10,0 %" in text and "das Orakel 3,0 %" in text


# ---------------------------------------------------------------- Kernfrage 2

STAT = {"n": 120, "null_gewinnt": 17, "mu_max_null": 0.834, "n_mu_hoch": 90, "null_mu_hoch": 4, "n_mu_sehr_hoch": 40, "null_mu_sehr_hoch": 0, "c": 1.0, "h": 0.05}


def test_verdict_zaehlen_nennt_die_zaehlungen_des_rasters():
    kind, text = ev.verdict_zaehlen(STAT, "inventur_best", 1.0, None, 3)
    assert kind == "info"
    assert "(120 Instanzen, μ 0,3 bis 3, Schwund 0,3 bis 6 % je Stück und Tag, Zählpreis 1, Lagerkosten 0,05)" in text
    assert "in **17 von 120** Instanzen billiger als die beste Inventur; das größte μ dieser Instanzen ist 0,83" in text
    assert "Bei μ ≥ 0,8 gewinnt sie in 4 von 90 Instanzen, bei μ > 1,6 in 0 von 40" in text
    assert "(μ = 1,0) ist die Inventur in festem Abstand die billigste abgestimmte Regel" in text
    assert "ohne Befund" not in text


def test_verdict_zaehlen_namen_und_fehlalarm():
    assert "die Jahresinventur allein" in ev.verdict_zaehlen(STAT, "blind_best", 1.0, None, 3)[1]
    assert "ist die Regel „k Tage ohne Verkauf“ die billigste abgestimmte Regel" in ev.verdict_zaehlen(STAT, "null_best", 1.0, None, 3)[1]
    text = ev.verdict_zaehlen(STAT, "null_best", 0.5, 0.874, 5)[1]
    assert "Bei k = 5 sind 87 % der Zählungen der Regel ohne Befund (nichts fehlte)." in text
    stat0 = dict(STAT, mu_max_null=None, null_gewinnt=0)
    assert "ist 0,83" not in ev.verdict_zaehlen(stat0, "blind_best", 1.0, None, 3)[1] and "ist -" in ev.verdict_zaehlen(stat0, "blind_best", 1.0, None, 3)[1]


# ---------------------------------------------------------------- Kernfrage 4

def _zeile(urteil, bayes=0.0500, einf=0.0600, se=0.0010):
    return {"bayes": bayes, "se": se, "orakel": 0.0400, "beste_einfache": "inventur", "inventur": einf, "null": 0.07, "blind": 0.09,
            "vs_beste": (bayes - einf) / einf, "urteil": urteil}


def test_verdict_bayes_billiger_teurer_gleich():
    kind, text = ev.verdict_bayes(1.0, 0.02, _zeile("billiger"))
    assert kind == "success" and "kostet 0,0500 je Tag, die billigste einfache Regel 0,0600: **16,7 % weniger**" in text
    assert "(Standardfehler 0,0010; Orakel 0,0400)" in text and "Der Filter kennt Rate und Nachfrage" in text
    kind, text = ev.verdict_bayes(1.0, 0.02, _zeile("teurer", bayes=0.0700))
    assert kind == "warning" and "**16,7 % mehr**" in text
    kind, text = ev.verdict_bayes(1.0, 0.02, _zeile("gleich", bayes=0.0601))
    assert kind == "info" and "kein Unterschied außerhalb der Streuung (zwei Standardfehler)" in text


def test_verdict_bayes_ohne_gefrorene_zelle():
    kind, text = ev.verdict_bayes(1.3, 0.025, None)
    assert kind == "info" and "μ = 1,3 und θ = 2,5 %" in text and "die 18 gemessenen Zellen" in text


def test_urteil_gegen_zwei_standardfehler_grenzen():
    assert ev.urteil_gegen(0.0500, 0.001, 0.0521) == "billiger"          # 2,1 Standardfehler darunter
    assert ev.urteil_gegen(0.0500, 0.001, 0.0519) == "gleich"            # 1,9 Standardfehler
    assert ev.urteil_gegen(0.0541, 0.001, 0.0520) == "teurer"
    assert ev.urteil_gegen(0.0539, 0.001, 0.0520) == "gleich"
    assert ev.urteil_gegen(0.05, 0.0, 0.05) == "gleich"


# ---------------------------------------------------------------- Deckel

def test_verdict_kappung_nennt_die_gemessenen_werte():
    z = {"mu": 1.0, "theta": 0.05, "p": 0.0800, "p_lost": 0.10, "x": {14: {"cost": 0.1000, "lost": 0.30, "S": 3, "rel": 0.25}}}
    kind, text = ev.verdict_kappung(z, 14)
    assert kind == "warning"
    assert "ab 14 Stück zusammen, kostet er bei μ = 1,0 und θ = 5,0 % 0,1000 je Tag statt 0,0800 ohne Deckel (25 % mehr)" in text
    assert "verliert 30,0 % statt 10,0 % der Nachfrage" in text


# ---------------------------------------------------------------- Hilfsfunktionen

def test_formatierung_und_relativ():
    assert ev.z(1.26, 1) == "1,3"
    assert ev.z(3.14159, 3) == "3,142" and ev.prozent(0.1234) == "12,3" and ev.prozent(0.5, 0) == "50"
    assert ev.relativ(1.5, 1.0) == 0.5 and ev.relativ(1.0, 0.0) == 0.0


# ---------------------------------------------------------------- Zusammenfassungen über die gefrorenen Zellen

def test_vorzeichen_und_minuszeichen():
    assert ev.vorzeichen(0.271) == "+27,1" and ev.vorzeichen(-0.0019) == "−0,2" and ev.vorzeichen(0.0004) == "0,0" and ev.vorzeichen(-0.0001) == "0,0"
    assert ev.vorzeichen(0.046, 0) == "+5" and ev.vorzeichen(-0.5, 0) == "−50"


def test_verdict_bayes_gesamt_darunter_und_gemischt():
    u = {"n": 18, "billiger": 17, "gleich": 1, "teurer": 0, "vs_inventur_min": -0.335, "vs_inventur_max": -0.019}
    kind, text = ev.verdict_bayes_gesamt(u)
    assert kind == "info"
    assert "In 17 von 18 gemessenen Zellen ist der Filter billiger als die billigste einfache Regel" in text and "in 1 gleich, in 0 teurer" in text
    assert "gegen die beste Inventur liegt er 1,9 bis 33,5 % darunter" in text and "Annahmen über Rate und μ" in text
    assert "bekannter Rate und bekanntem μ" not in text
    gemischt = ev.verdict_bayes_gesamt(dict(u, vs_inventur_max=0.02))[1]
    assert "zwischen −33,5 % und +2,0 %" in gemischt and "darunter" not in gemischt


def test_verdict_falsch_nennt_spannen_und_zaehlungen():
    u = {"theta_min": 0.001, "theta_max": 0.271, "mu_min": -0.002, "mu_max": 0.032, "besser": 0, "n_varianten": 24, "teurer_als_inventur": 1}
    kind, text = ev.verdict_falsch(u)
    assert kind == "info"
    assert "(Faktor 0,25 bis 4) kostet der Filter +0,1 % bis +27,1 % gegenüber der richtigen Annahme" in text
    assert "(Faktor 0,7 und 1,4) −0,2 % bis +3,2 %" in text
    assert "in 0 von 24 Varianten ist er außerhalb der Streuung billiger" in text and "in 1 von 24 Varianten teurer" in text


def test_verdict_hybrid_nennt_zaehler_und_rand():
    u = {"n": 7, "billiger": 0, "gleich": 1, "teurer": 6, "rel_min": 0.0003, "rel_max": 0.045, "tau_am_rand": 7, "tau_max": 12.0}
    kind, text = ev.verdict_hybrid(u)
    assert kind == "info"
    assert "in 0 von 7 Zellen billiger als der Filter ohne Zählung, in 1 gleich, in 6 teurer" in text
    assert "zwischen 0,0 % und +4,5 %" in text and "In 7 von 7 Zellen war das größte geprüfte τ (12) das beste" in text


def test_hybrid_urteile_an_handgesetzten_zellen():
    def zelle(ohne, mit, se=0.001):
        return {"mu": 1.0, "theta": 0.02, "ohne": {"cost": ohne, "se": se, "cnt": 1.0}, "tau": {"4.0": {"cost": mit, "se": se, "cnt": 3.0}, "12.0": {"cost": mit + 0.01, "se": se, "cnt": 2.0}}}

    daten = {"hybrid": [zelle(0.150, 0.140), zelle(0.150, 0.1499), zelle(0.150, 0.160)]}      # Abstand 2 Standardfehler: 0,0028
    u = ev.hybrid_uebersicht(daten)
    assert [r["urteil"] for r in u["zeilen"]] == ["billiger", "gleich", "teurer"]
    assert (u["billiger"], u["gleich"], u["teurer"]) == (1, 1, 1) and u["tau_am_rand"] == 0
    assert u["zeilen"][0]["tau"] == 4.0 and u["zeilen"][0]["mit_cnt"] == 3.0
