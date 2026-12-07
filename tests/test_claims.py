"""Claims: jede Zahl der Tabelle „Befunde“ der README („Zahl → Test“, Spalte „Test“) wird hier aus derselben Rechnung wie in der App nachgerechnet.

Exakte Zahlen (Kette) gegen den gerundeten Wert der README; gefrorene Messungen (Raster, Bayes-Zellen) als Aussagen über die Dateien, dazu eine
Neuberechnung einzelner Zellen gegen die Datei (die Datei ist kein Orakel, sondern eingefrorene Rechnung; die Neuberechnung findet Drift)."""

import math
import sys
from pathlib import Path

import pytest

import phb_constants as C
import phb_evaluation as ev
import phb_frozen as F
import phb_model as M
from phb_bayes import simulate
from phb_zufall import Strom, strom_seed

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import phb_make_tabellen as MK  # noqa: E402

H_, C_ = 0.05, 1.0
STD = ev.Settings()                       # μ = 1, θ = 2 %, S = 3, T = 28, k = 3, c = 1, h = 0,05


@pytest.fixture(scope="module")
def zeilen():
    return ev.regeln(STD)


@pytest.fixture(scope="module")
def raster():
    return F.laden_raster()


@pytest.fixture(scope="module")
def bayes():
    return F.laden_bayes()


def rund(x, n=1):
    return round(100 * x, n)


# ---------------------------------------------------------------- Standardfall (μ = 1, θ = 2 %): exakt

def test_orakel_verliert_2_3_prozent(zeilen):
    assert rund(ev.zeile(zeilen, "orakel").e.lost_frac) == 2.3


def test_nur_jahresinventur_mit_s_3_verliert_61_7_prozent(zeilen):
    assert rund(ev.zeile(zeilen, "blind").e.lost_frac) == 61.7


def test_nur_jahresinventur_abgestimmt_s_18_verliert_38_5_prozent_und_kostet_das_4_1_fache(zeilen):
    b, o = ev.zeile(zeilen, "blind_best"), ev.zeile(zeilen, "orakel")
    assert b.e.S == 18 and not b.rand
    assert rund(b.e.lost_frac) == 38.5
    assert round(b.kosten, 3) == 0.507 and round(o.kosten, 4) == 0.1225
    assert round(b.kosten / o.kosten, 1) == 4.1


def test_inventur_alle_28_tage(zeilen):
    i, ia = ev.zeile(zeilen, "inventur"), ev.zeile(zeilen, "inventur_best")
    assert rund(i.e.lost_frac) == 7.7 and i.e.cnt == pytest.approx(13.0, abs=1e-9)
    assert (ia.e.T, ia.e.S) == (28, 4) and rund(ia.e.lost_frac) == 3.4 and round(ia.kosten, 4) == 0.1848


def test_nullverkaufsregel_k3(zeilen):
    n, na = ev.zeile(zeilen, "null"), ev.zeile(zeilen, "null_best")
    assert rund(n.e.lost_frac) == 10.4
    assert (na.e.k, na.e.S) == (3, 4) and rund(na.e.lost_frac) == 6.4
    assert round(na.e.cnt_rule, 1) == 12.1                        # Zählungen der Regel ohne Jahresinventur
    assert round(100 * na.e.false_rule / na.e.cnt_rule) == 33     # davon ohne Befund


def test_sechs_masse_gehen_weit_auseinander(zeilen):
    m = ev.fuenf_masse(ev.zeile(zeilen, "blind_best").e, ev.zeile(zeilen, "orakel").e)
    assert len(m) == 6                                    # die Überschrift der App und die README sagen „sechs Maße“
    werte = [round(100 * v, 1) for v in m.values()]
    assert werte == [38.5, 25.4, 37.0, 99.1, 83.0, 26.9]


def test_sechs_masse_definitionen(zeilen):
    """README, Zeile „sechs Maße“: Bezüge der Maße (Anteil an μ · 364, Tage mit D > P, in % der Orakel-Verkäufe, Tage mit X > 0, mittleres X geteilt durch S, Tage mit X = S)."""
    b, o = ev.zeile(zeilen, "blind_best").e, ev.zeile(zeilen, "orakel").e
    assert b.S == 18 and o.S == STD.s                               # „blind abgestimmt (S = 18)“; das Orakel hat im Standardfall S = 3
    assert b.lost_frac == pytest.approx(b.lost / (STD.mu * 364))
    assert b.x_units_share == pytest.approx(b.x_sum / 364 / b.S)    # „fehlende Stücke je Buchstück“
    assert ev.fuenf_masse(b, o)["Verkaufsverlust gegen das Orakel (in % der Orakel-Verkäufe)"] == pytest.approx((o.sold - b.sold) / o.sold)
    # Tage mit entgangener Nachfrage = Anteil der Tage mit D > P: ohne Schwund und mit täglicher Zählung ist P = S = 2, also P(D > 2) = 1 − 2,5/e bei μ = 1
    e = M.auswerten(2, 1.0, 0.0, T=1)
    assert e.loss_days_share == pytest.approx(1.0 - 2.5 / math.e, abs=1e-12) and e.days_x == 0.0
    # Tage mit leerem Regal bei Buchbestand S = Tage mit X = S: bei S = 1 ist X > 0 gleichbedeutend mit X = S
    k = M.auswerten(1, 1.0, 0.1, horizon=2)
    assert k.days_leer == pytest.approx(k.days_x) and k.days_x > 0.0


def test_zaehlkonvention_je_befundzeile(zeilen):
    """README, Abschnitt „Befunde“: „Zählungen im Jahr“ mit, „Zählungen der Regel“ und „ohne Befund“ ohne die Jahresinventur; beim Orakel kostet jede Zählung 0."""
    i, nb, o, b = ev.zeile(zeilen, "inventur").e, ev.zeile(zeilen, "null_best").e, ev.zeile(zeilen, "orakel").e, ev.zeile(zeilen, "blind").e
    assert (i.cnt, i.cnt_rule) == (pytest.approx(13.0), pytest.approx(12.0))                      # 12 Regelzählungen und die Jahresinventur
    assert nb.cnt == pytest.approx(nb.cnt_rule + 1.0) and round(nb.cnt, 1) == 13.1 and round(nb.cnt_rule, 1) == 12.1
    assert (o.cnt, o.cnt_rule) == (pytest.approx(364.0), pytest.approx(363.0)) and (b.cnt, b.cnt_rule) == (1.0, 0.0)
    # Orakel: jede Zählung kostet 0, auch die Jahresinventur; die anderen Regeln zahlen c für sie
    orakel_c50 = ev.zeile(ev.regeln(ev.Settings(c=50.0)), "orakel")
    assert orakel_c50.kosten == pytest.approx(ev.zeile(zeilen, "orakel").kosten) and orakel_c50.kosten == pytest.approx(o.cost(H_, 0.0))
    assert ev.zeile(ev.regeln(ev.Settings(c=50.0)), "blind").kosten - ev.zeile(zeilen, "blind").kosten == pytest.approx(49.0 / 364)
    # Voreinstellung des Preset „Schnelldreher“: etwa 6 Regelzählungen im Jahr (ohne Jahresinventur)
    sd = ev.zeile(ev.regeln(ev.Settings(**C.PRESETS["Schnelldreher (μ 2, Schwund 2 %)"])), "null").e
    assert round(sd.cnt_rule) == 6 and sd.cnt == pytest.approx(sd.cnt_rule + 1.0)


def test_filter_zaehlt_nur_die_jahresinventur_und_zahlt_dafuer_c():
    """README, Methodik: Der Filter zählt außer der Jahresinventur nie, und diese eine Zählung steht mit c in seinen Kosten."""
    lauf = simulate(3, 1.0, 0.02, 40, Strom(strom_seed(1, 1)), "bayes")
    assert (lauf.cnt == 1.0).all() and (lauf.cnt_rule == 0.0).all()
    assert lauf.kosten(H_, 1.0)[0] - lauf.kosten(H_, 0.0)[0] == pytest.approx(1.0 / 364)


def test_falsche_zellen_stehen_in_readme_und_gefrorener_datei(bayes):
    """README, Befunde und Grenzen: die vier Zellen (μ; θ) der falschen Annahmen."""
    assert [(zl["mu"], zl["theta"]) for zl in bayes["falsch"]] == list(C.FALSCH_ZELLEN)
    text = "(μ; θ) = " + ", ".join(f"({ev.z(m, 0 if m == int(m) else 1)}; {ev.prozent(t, 0)} %)" for m, t in C.FALSCH_ZELLEN)
    assert text == "(μ; θ) = (1; 2 %), (1; 5 %), (0,5; 2 %), (2; 2 %)"
    readme = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    assert readme.count(text) >= 1


def test_umkehrpunkt_72_1():
    c = M.umkehrpunkt_zaehlpreis(M.tafel(1.0, 0.02), H_)
    assert round(c, 1) == 72.1


def test_zaehlpreis_zwischen_72_und_83_null_regel_billiger_als_blind():
    """Der Umkehrpunkt 72,1 gilt für Inventur gegen blind; „k Tage ohne Verkauf“ ist bis etwa 83 noch billiger als die blinde Regel."""
    t = M.tafel(1.0, 0.02)

    def kosten(c_):
        return (M.bestes(t.blind, H_, c_)[0].cost(H_, c_), M.beste_inventur(t, H_, c_)[0].cost(H_, c_), M.beste_nullverkaufsregel(t, H_, c_)[0].cost(H_, c_))

    blind, inv, null = kosten(75.0)
    assert (round(blind, 4), round(inv, 4), round(null, 4)) == (0.7105, 0.7184, 0.6916)      # Inventur schon teurer als blind, die k-Regel noch billiger
    assert null < blind < inv
    assert ev.regel_ueber_c(STD, None, 82.0) == "null" and ev.regel_ueber_c(STD, None, 83.0) == "blind"
    # der Text des Verdikts behauptet darüber kein „kein Zählen lohnt“
    assert "kein Zählen" not in ev.verdict_zaehlpreis(72.1, 75.0)[1]


def test_null_regel_gewinnt_ausserhalb_des_rasters_noch_bei_mu_0_7():
    """Die Grenze μ ≤ 0,61 gilt für das Zufallsraster, keine feste Schwelle: bei θ = 0,1 % gewinnt die k-Regel bei μ = 0,7 noch knapp, bei μ = 0,75 nicht."""
    def abstand(mu):
        t = M.tafel(mu, 0.001)
        i, n = M.beste_inventur(t, H_, C_)[0], M.beste_nullverkaufsregel(t, H_, C_)[0]
        return n.cost(H_, C_) / i.cost(H_, C_) - 1

    assert round(100 * abstand(0.7), 2) == -0.09
    assert round(100 * abstand(0.75), 2) == 0.33


def test_ueberbestellen_ueber_den_rand_der_suche_bringt_mehr():
    """Bei h = 0,005 liegt das beste S der blinden Regel am Rand (60); jenseits davon sinken Verlust und Kosten weiter: 25,3 % ist nur eine obere Schranke."""
    kosten = {S: M.auswerten(S, 1.0, 0.02).cost(0.005, C_) for S in (60, 80, 120)}
    verlust = {S: M.auswerten(S, 1.0, 0.02).lost_frac for S in (60, 80, 120)}
    assert kosten[120] < kosten[80] < kosten[60] and verlust[120] < verlust[80] < verlust[60]
    assert [rund(verlust[S]) for S in (60, 80, 120)] == [25.3, 22.4, 18.6]
    assert [round(kosten[S], 4) for S in (60, 80, 120)] == [0.2960, 0.2807, 0.2691]


def test_tage_mit_phantombestand_liegen_im_raster_meist_hoch_aber_nicht_immer_nahe_100(raster, zeilen):
    """Das Maß „Tage mit Phantombestand“ der abgestimmten blinden Regel: in 90 von 120 Instanzen mindestens 90 %, kleinster Wert 67 %."""
    anteile = [M.auswerten(z["blind"]["S"], z["mu"], z["theta"]).x_share for z in raster["zeilen"]]
    assert sum(1 for a in anteile if a >= 0.90) == 90 and sum(1 for a in anteile if a >= 0.95) == 79 and sum(1 for a in anteile if a < 0.80) == 8
    assert round(100 * min(anteile)) == 67
    assert rund(ev.zeile(zeilen, "blind_best").e.x_share) == 99.1                 # Standardfall


def test_regalplatz_3_blind_61_7_gegen_inventur_7_7():
    zl = ev.regeln(STD, 3)
    assert rund(ev.zeile(zl, "blind_best").e.lost_frac) == 61.7 and ev.zeile(zl, "blind_best").rand
    assert rund(ev.zeile(zl, "inventur_best").e.lost_frac) == 7.7
    # dieselben Zahlen wie in den Zeilen „S = 3“, weil die Suche nach S bei 3 endet (README, Zeile „Regalplatz“)
    assert ev.zeile(zl, "blind_best").e.S == 3 and (ev.zeile(zl, "inventur_best").e.T, ev.zeile(zl, "inventur_best").e.S) == (28, 3)
    assert ev.zeile(zl, "blind_best").e.lost_frac == ev.zeile(ev.regeln(STD), "blind").e.lost_frac
    assert ev.zeile(zl, "inventur_best").e.lost_frac == ev.zeile(ev.regeln(STD), "inventur").e.lost_frac


def test_filter_hat_keine_regalgrenze_wahrer_bestand_ueber_s(bayes):
    """README, Zeile „Regalplatz“: Der Regler begrenzt nur die Suche nach S der exakten Regeln; beim Filter liegt der größte wahre Bestand in allen 18 Zellen über S."""
    assert len(bayes["zellen"]) == 18 and all(z["max_p"] > z["S"] for z in bayes["zellen"])


def test_kleiner_schwund_blind_17_7_prozent_ueber_dem_orakel():
    zl = ev.regeln(ev.Settings(theta=0.001))
    assert round(100 * (ev.zeile(zl, "blind_best").kosten / ev.zeile(zl, "orakel").kosten - 1), 1) == 17.7
    assert ev.zeile(zl, "inventur_best").e.T == 182


def test_niedrige_lagerkosten_blind_am_rand_der_suche():
    zl = ev.regeln(ev.Settings(h=0.005))
    b, i = ev.zeile(zl, "blind_best"), ev.zeile(zl, "inventur_best")
    assert b.rand and b.e.S == 60 and rund(b.e.lost_frac) == 25.3
    assert (i.e.T, i.e.S) == (56, 9) and round(i.kosten, 4) == 0.0529


def test_hohe_lagerkosten_machen_kleines_s_billiger():
    zl = ev.regeln(ev.Settings(h=0.5))
    assert ev.zeile(zl, "blind_best").e.S == 2 and round(ev.zeile(zl, "blind_best").kosten, 3) == 0.808
    assert rund(ev.zeile(zl, "orakel").e.lost_frac, 0) == 37        # das Orakel selbst lässt bei hohen Lagerkosten Nachfrage liegen


def test_starker_schwund_blind_verliert_83_6_und_abgestimmt_72_4_prozent():
    zl = ev.regeln(ev.Settings(theta=0.05))
    assert rund(ev.zeile(zl, "blind").e.lost_frac) == 83.6 and rund(ev.zeile(zl, "blind_best").e.lost_frac) == 72.4
    assert rund(ev.zeile(zl, "inventur_best").e.lost_frac) == 7.8


def test_beste_regel_nach_zaehlpreis():
    """Inventur bis etwa 13, „k Tage ohne Verkauf“ von etwa 13 bis etwa 83, danach die Jahresinventur allein (die drei Regeln im Vergleich)."""
    erwartet = {0.5: "inventur", 1.0: "inventur", 12.0: "inventur", 14.0: "null", 50.0: "null", 80.0: "null", 85.0: "blind", 100.0: "blind"}
    for c_, regel in erwartet.items():
        assert ev.regel_ueber_c(STD, None, c_) == regel, c_


# ---------------------------------------------------------------- Presets (Hilfetexte)

def test_preset_schnelldreher_nullverkaufsregel_6_zaehlungen():
    zl = ev.regeln(ev.Settings(**C.PRESETS["Schnelldreher (μ 2, Schwund 2 %)"]))
    assert round(ev.zeile(zl, "null").e.cnt_rule) == 6


def test_preset_selten_verkauft_k_8_gegen_inventur():
    zl = ev.regeln(ev.Settings(**C.PRESETS["Selten verkauft (μ 0,5, Schwund 1 %)"]))
    n, i = ev.zeile(zl, "null_best"), ev.zeile(zl, "inventur_best")
    assert n.e.k == 8 and (i.e.T, i.e.S) == (56, 2)
    assert round(100 * (i.kosten / n.kosten - 1), 1) == 4.4          # die Inventur kostet 4,4 % mehr als die Regel
    assert round(100 * (1 - n.kosten / i.kosten), 1) == 4.2          # die Regel ist 4,2 % billiger als die Inventur


def test_preset_zaehlpreis_100_blind_ist_die_billigste_einfache_regel():
    zl = ev.regeln(ev.Settings(**C.PRESETS["Zählung ist teuer (Zählpreis 100, Gegenfall)"]))
    assert ev.billigste_einfache_regel(zl) == "blind_best"


# ---------------------------------------------------------------- Zufallsraster (gefroren, exakt gerechnet)

def test_raster_ist_die_reproduzierbare_instanzliste(raster):
    inst = F.raster_instanzen()
    assert len(inst) == C.N_RASTER == len(raster["zeilen"])
    assert [(z["mu"], z["theta"]) for z in raster["zeilen"]] == inst
    assert raster["seed"] == C.SEED_RASTER and raster["h"] == H_ and raster["c"] == C_
    assert all(0.3 <= m <= 3.0 and 0.003 <= t <= 0.06 for m, t in inst)


def test_raster_neu_gerechnet_gleich_datei(raster):
    for i in (0, 57, 119):
        zl = raster["zeilen"][i]
        assert not MK._vergleich(zl, F.instanz_rechnen(zl["mu"], zl["theta"]), f"zeile{i}")


def test_raster_zaehlungen(raster):
    s = ev.raster_statistik(raster)
    assert s["n"] == 120
    assert s["sieger"] == {"blind": 0, "inventur": 89, "null": 31}
    assert s["null_gewinnt"] == 31 and round(s["mu_max_null"], 3) == 0.608
    assert (s["null_mu_hoch"], s["n_mu_hoch"]) == (0, 66) and (s["null_mu_sehr_hoch"], s["n_mu_sehr_hoch"]) == (0, 29)
    assert (s["blind_ueber_10"], s["blind_ueber_20"], s["blind_ueber_50"]) == (95, 64, 32)
    assert round(100 * s["blind_min"], 1) == 3.2 and round(100 * s["blind_max"], 1) == 84.0 and round(100 * s["blind_median"], 1) == 23.8
    assert s["orakel_billiger"] == 120 == s["n"] and round(s["verhaeltnis_min"], 2) == 1.12 and round(s["verhaeltnis_max"], 2) == 1.90
    assert (s["t_kurz_th_hoch"], s["n_th_hoch"]) == (43, 43) and (s["t_lang_th_niedrig"], s["n_th_niedrig"]) == (21, 55)
    assert s["blind_am_rand"] == 0


def test_raster_null_gewinnt_nur_bei_kleinem_mu(raster):
    gewinner = [z for z in raster["zeilen"] if z["null"]["cost"] < z["inventur"]["cost"] - 1e-12]
    assert len(gewinner) == 31 and all(z["mu"] < 0.61 for z in gewinner)
    assert all(z["theta"] < 0.06 for z in gewinner)


# ---------------------------------------------------------------- Bayes-Filter (gefrorene Simulation)

def test_bayes_datei_hat_18_zellen_und_getrennte_stroeme(bayes):
    assert len(bayes["zellen"]) == 18 and bayes["seed"] == C.SEED_BAYES and (bayes["n_abstimmen"], bayes["n_messen"]) == (1500, 3000)
    for z in bayes["zellen"]:
        assert z["null_lik"] == 0 and z["clip"] < 1e-6 and not z["rand"]
        assert z["se"] < 0.0004
        assert z["cnt"] == pytest.approx(1.0)          # der Filter zählt nie, nur die Jahresinventur


def test_bayes_in_allen_18_zellen_billiger(bayes):
    u = ev.bayes_uebersicht(bayes)
    assert (u["billiger"], u["gleich"], u["teurer"]) == (18, 0, 0)
    assert round(100 * -u["vs_beste_max"], 1) == 1.9 and round(100 * -u["vs_beste_min"], 1) == 30.9
    assert round(100 * -u["vs_inventur_max"], 1) == 1.9 and round(100 * -u["vs_inventur_min"], 1) == 33.5
    assert round(100 * u["vs_orakel_min"], 1) == 3.7 and round(100 * u["vs_orakel_max"], 1) == 34.5


def test_bayes_abstand_waechst_mit_dem_schwund(bayes):
    u = ev.bayes_uebersicht(bayes)
    for mu in C.ZELLEN_MU:
        reihe = [r["vs_inventur"] for r in u["zeilen"] if r["mu"] == mu]
        assert reihe == sorted(reihe, reverse=True)           # je größer θ, desto größer der Vorteil (negativer)


def test_bayes_zweiter_zufalls_seed_gleiche_ordnung(bayes):
    assert bayes["seed2"] == C.SEED_BAYES_2 == 444 and len(bayes["zellen_seed2"]) == 18
    s2 = ev.bayes_zweiter_seed(bayes)
    assert (s2["billiger"], s2["gleich"], s2["teurer"]) == (18, 0, 0)
    assert s2["s_gleich"] == 18
    assert s2["abstand_max"] < 3.0                      # größter Abstand der Filter-Kosten zwischen den Seeds, in Standardfehlern des Abstands
    assert round(100 * -s2["vs_beste_max"], 1) == 1.9 and round(100 * -s2["vs_beste_min"], 1) == 31.1


@pytest.mark.parametrize("mu,th", [(0.5, 0.05), (1.0, 0.02)])
def test_bayes_zelle_neu_gerechnet_gleich_datei(bayes, mu, th):
    datei = F.bayes_zelle_finden(bayes, mu, th)
    neu = F.bayes_zelle(mu, th)
    for k in ("S", "cost", "se", "lost_frac", "cnt", "max_p"):
        assert neu[k] == pytest.approx(datei[k], rel=1e-9, abs=1e-12), k
    assert [s for s, _ in neu["kurve"]] == [s for s, _ in datei["kurve"]]
    assert [k for _, k in neu["kurve"]] == pytest.approx([k for _, k in datei["kurve"]], rel=1e-9)


def test_falsche_annahmen(bayes):
    u = ev.falsch_uebersicht(bayes)
    assert u["n_varianten"] == 24 and u["besser"] == 0 and u["teurer_als_inventur"] == 1
    assert round(100 * u["theta_min"], 1) == 0.1 and round(100 * u["theta_max"], 1) == 27.1
    assert round(100 * u["mu_min"], 1) == -0.2 and round(100 * u["mu_max"], 1) == 3.2
    # „in 0 von 24 außerhalb von zwei Standardfehlern billiger“: die −0,2 % sind nominell billiger, aber im Rauschen
    assert len(bayes["falsch"]) == 4 and len(u["zeilen"]) == 4
    nominell = [v["rel"] for zl in u["zeilen"] for art in ("theta_hat", "mu_hat") for v in zl[art].values() if v["rel"] < 0.0]
    assert nominell and all(not v["besser"] for zl in u["zeilen"] for art in ("theta_hat", "mu_hat") for v in zl[art].values())
    # Grenzen-Text: in 23 von 24 Varianten bleibt der Filter außerhalb von zwei Standardfehlern billiger als die beste Inventur
    billiger_als_inventur = sum(1 for zl in u["zeilen"] for art in ("theta_hat", "mu_hat") for v in zl[art].values() if v["cost"] < zl["inventur"] - 2.0 * v["se"])
    assert billiger_als_inventur == 23


def test_hybrid_zaehlen_bei_verdacht_hilft_nicht(bayes):
    u = ev.hybrid_uebersicht(bayes)
    assert (u["n"], u["billiger"], u["gleich"], u["teurer"]) == (7, 0, 1, 6) and u["tau_am_rand"] == 7 and u["tau_max"] == 12.0
    assert u["rel_min"] > 0.0 and round(100 * u["rel_min"], 2) == 0.03 and round(100 * u["rel_max"], 1) == 4.5
    assert all(r["rel"] >= 0.0 for r in u["zeilen"])


def test_kappung_deckel_macht_den_filter_schlechter(bayes):
    u = ev.kappung_uebersicht(bayes)
    z_klein, z_gross = u["zeilen"]
    assert (z_klein["theta"], z_gross["theta"]) == (0.02, 0.05)
    assert round(100 * z_gross["x"][14]["rel"]) == 133 and round(z_gross["x"][14]["cost"], 3) == 0.354 and round(z_gross["p"], 3) == 0.152
    assert round(100 * z_gross["x"][14]["lost"], 1) == 31.0 and round(100 * z_gross["p_lost"], 1) == 5.2
    assert round(100 * z_gross["x"][30]["rel"]) == 27 and z_gross["x"][70]["rel"] == 0.0
    assert round(100 * z_klein["x"][14]["rel"], 1) == 8.6 and z_klein["x"][30]["rel"] == 0.0


def test_filter_ueber_p_hat_endliche_tafel_mit_gemessenem_rest(bayes):
    """„braucht keine Obergrenze für den Fehlbestand“: die Tafel über P ist endlich, der abgeschnittene Rest wird gemessen und liegt unter 10⁻⁶."""
    assert all(z["clip"] < 1e-6 for z in bayes["zellen"])
    assert all(z["clip"] < 1e-6 for z in bayes["zellen_seed2"])


def test_gefrorene_dateien_sind_gueltiges_json_ohne_nan():
    for datei in (F.DATEI_RASTER, F.DATEI_BAYES):
        text = datei.read_text(encoding="utf-8")
        assert "NaN" not in text and "Infinity" not in text and math.isfinite(len(text))
