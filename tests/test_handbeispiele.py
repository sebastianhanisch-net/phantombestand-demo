"""Handbeispiele H1 bis H8: jede Zahl von Hand oder geschlossen hergeleitet, dann gegen die Demo geprüft.

Zählkonvention dieser Demo: genau eine Jahresinventur am Ende des Horizonts; eine Regelzählung am letzten Tag zählt nicht doppelt."""

from math import comb, exp, factorial

import pytest

from phb_bayes import nachtraeglich
from phb_handbeispiel import SCHWUND_BEISPIEL, S_BEISPIEL, NACHFRAGE_BEISPIEL, beispiel, kosten, verlauf
from phb_model import auswerten


def nahe(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def pois(d, mu):
    return exp(-mu) * mu**d / factorial(d)


# ---------------------------------------------------------------- H1

def test_h1_ohne_zaehlung_zeile_fuer_zeile():
    # Tag 1: Nachfrage 1, Regal 3 -> 2, Buch 3 -> 2; Schwund: Regal 1, Buch 2; Auffüllen +1: Regal 2, Buch 3, Phantom 1
    # Tag 2: Nachfrage 3, Regal 2: verkauft 2, verloren 1; Regal 0, Buch 1; Auffüllen +2: Regal 2, Buch 3
    # Tag 3: Nachfrage 2: verkauft 2; Regal 0, Buch 1; Auffüllen +2: Regal 2, Buch 3
    a = beispiel()["ohne"]
    assert a["zeilen"][0] == (1, 1, 1, 2, 3, 1)
    assert a["zeilen"][1] == (2, 3, 2, 2, 3, 1)
    assert a["zeilen"][2] == (3, 2, 2, 2, 3, 1)
    assert (a["verkauft"], a["verloren"], a["halten"]) == (5, 1, 1)


def test_h1_mit_zaehlung_nach_tag_1():
    # Zählung: Buch := Regal = 1, Auffüllen +2: Regal 3, Buch 3; Tag 2 verkauft 3 (verloren 0); Tag 3 verkauft 2
    b = beispiel()["mit"]
    assert b["zeilen"][0] == (1, 1, 1, 3, 3, 0)
    assert b["zeilen"][1] == (2, 3, 3, 3, 3, 0)
    assert b["zeilen"][2] == (3, 2, 2, 3, 3, 0)
    assert (b["verkauft"], b["verloren"], b["halten"]) == (6, 0, 2)


def test_h1_kosten_und_gegenfall():
    bsp = beispiel()
    assert nahe(kosten(bsp["ohne"], 0, 1.0), 1.05)           # 1 · 1 + 0,05 · 1
    assert nahe(kosten(bsp["mit"], 1, 1.0), 1.10)            # 0 + 0,05 · 2 + 1 · 1
    assert kosten(bsp["mit"], 1, 1.0) > kosten(bsp["ohne"], 0, 1.0)      # Gegenfall: Zählung lohnt bei Zählpreis 1 nicht
    assert nahe(kosten(bsp["mit"], 1, 0.5), 0.60) and kosten(bsp["mit"], 1, 0.5) < kosten(bsp["ohne"], 0, 1.0)


def test_h1_beispieldaten_sind_die_der_app():
    assert (S_BEISPIEL, NACHFRAGE_BEISPIEL, SCHWUND_BEISPIEL) == (3, (1, 3, 2), (1, 0, 0))


def test_h1_ohne_schwund_bleibt_buch_gleich_regal():
    v = verlauf(3, (1, 3, 2), (0, 0, 0), set())
    assert all(z[5] == 0 for z in v["zeilen"])
    assert v["verloren"] == 0


# ---------------------------------------------------------------- H2

def test_h2_ein_tag_mit_und_ohne_fehlendes_stueck():
    mu, e1 = 1.0, exp(-1.0)
    ohne = mu - (1 - e1) - (1 - 2 * e1)
    mit = mu - (1 - e1)
    assert nahe(ohne, 3 * e1 - 1) and nahe(mit, e1)
    assert nahe(sum(pois(d, mu) * max(d - 2, 0) for d in range(60)), ohne, 1e-12)
    assert nahe(sum(pois(d, mu) * max(d - 1, 0) for d in range(60)), mit, 1e-12)
    assert round(mit / ohne, 2) == 3.55
    # die Demo: ein Tag, theta = 0, S = 2 -> entgangene Nachfrage 3/e - 1 (X = 0 am ersten Tag)
    assert nahe(auswerten(2, 1.0, 0.0, horizon=1).lost, ohne)


def test_h2_leeres_regal_verliert_die_ganze_nachfrage():
    # Zwei Tage, S = 1, theta = 1/2: Am Tag 2 ist das Regal leer (X = S), wenn am Tag 1 nichts verkauft wurde (e^-1) und das Stück verschwand (1/2).
    q = exp(-1.0) * 0.5
    r = auswerten(1, 1.0, 0.5, horizon=2)
    l0 = exp(-1.0)                                  # E[(D-1)+] bei einem Stück im Regal
    assert nahe(r.lost, l0 + (1 - q) * l0 + q * 1.0)    # leeres Regal: die ganze Nachfrage 1 geht verloren
    assert nahe(r.days_leer, q)


# ---------------------------------------------------------------- H3

def test_h3_bayes_von_hand():
    e1 = exp(-1.0)
    # Buch 2, ein Stück fehlt (P = 1) oder nicht (P = 2), je 1/2: der wahre Bestand ist 1 oder 2
    def post(y):
        return nachtraeglich([0.0, 0.5, 0.5], y, 1.0)

    assert nahe(post(0)[1], 0.5)                       # Nullverkauf: bei beiden Beständen gleich wahrscheinlich (P(D = 0)), kein Hinweis
    assert nahe(post(1)[1], 1 - e1)                    # y = 1: P = 1 mit Wahrscheinlichkeit 1 - 1/e (nachträglich Phantom)
    assert post(2)[1] == 0.0 and post(2)[2] == 1.0     # y = 2: P = 1 ausgeschlossen
    # drei Möglichkeiten P in {0, 1, 2}, Gleichverteilung, Nullverkauf: Hinweis auf leeres Regal
    q0 = nachtraeglich([1 / 3] * 3, 0, 1.0)
    assert nahe(q0[0], 1 / (1 + 2 * e1))
    assert nahe(q0[1] / q0[0], e1) and nahe(q0[2] / q0[0], e1)
    assert nahe(q0.sum(), 1.0) and nahe(post(1).sum(), 1.0)
    # Likelihood y = 1: P(D = 1) = 1/e (P = 2) gegen P(D >= 1) = 1 - 1/e (P = 1)
    assert nahe(pois(1, 1.0), e1) and nahe(1 - pois(0, 1.0), 1 - e1)


def test_h3_verkauf_unterhalb_des_bestands_unterscheidet_nur_die_bestaende_bis_zum_verkauf():
    """Texte der App (Aussagenprüfung): Ein Verkauf y unterhalb des Bestands unterscheidet die Bestände über y nicht voneinander,
    schließt kleinere aus und stärkt p = y; hat die Überzeugung bei p <= y keine Masse, bleibt sie unverändert."""
    prior = [0.0, 0.0, 0.0, 0.4, 0.6]
    nach = nachtraeglich(prior, 1, 1.0)
    assert all(nahe(a, b) for a, b in zip(nach, prior))                       # keine Masse bei p <= 1: nichts ändert sich
    prior2 = [0.1, 0.2, 0.3, 0.1, 0.3]
    nach2 = nachtraeglich(prior2, 1, 1.0)
    assert nach2[0] == 0.0                                                     # p < y fällt weg
    assert nahe(nach2[3] / nach2[4], prior2[3] / prior2[4])                    # Verhältnis der Bestände über y bleibt
    assert nahe(nach2[2] / nach2[3], prior2[2] / prior2[3])
    assert not nahe(nach2[1], prior2[1])                                       # p = y wird anders gewichtet
    assert nach2[1] > prior2[1]                                                # und gestärkt (P(D >= 1) gegen P(D = 1))
    assert not nahe(nachtraeglich([0.0, 0.5, 0.5], 1, 1.0)[1], 0.5)            # Handbeispiel der App: 1/2 → 1 − 1/e


# ---------------------------------------------------------------- H4

def zaehltage(verkaeufe, k):
    z, tage = 0, []
    for t, y in enumerate(verkaeufe, start=1):
        if y == 0:
            z += 1
            if z >= k:
                tage.append(t)
                z = 0
        else:
            z = 0
    return tage


def erwartete_wartezeit(q, k):
    return (1 - q**k) / ((1 - q) * q**k)


def test_h4_zaehlfolge_von_hand():
    folge = [1, 0, 0, 2, 0, 0, 0]
    assert zaehltage(folge, 3) == [7]
    assert zaehltage(folge, 2) == [3, 6]
    assert zaehltage(folge, 1) == [2, 3, 5, 6, 7]
    assert zaehltage(folge, 4) == []


def test_h4_wartezeit_zwei_wege():
    assert nahe(erwartete_wartezeit(0.4, 1), 1 / 0.4)
    assert nahe(erwartete_wartezeit(0.5, 2), 6.0)

    def rekursion(q, k):
        a, b = 0.0, 0.0
        for _ in range(k):
            a, b = 1 + q * a, q * b + (1 - q)
        return a / (1 - b)

    for q, k in ((0.5, 3), (exp(-0.5), 3), (exp(-0.5), 8), (exp(-1.0), 3)):
        assert nahe(erwartete_wartezeit(q, k), rekursion(q, k), 1e-10)


def test_h4_zaehlrate_gegen_die_kette():
    w = erwartete_wartezeit(exp(-0.5), 3)
    assert round(w, 2) == 8.85
    rate = 364 / w
    assert round(rate, 1) == 41.1
    r = auswerten(12, 0.5, 0.0, k=3)
    assert abs(r.cnt_rule - rate) < 1.0
    assert nahe(r.cnt, r.cnt_rule + 1.0)             # eine Jahresinventur kommt hinzu
    assert round(r.cnt_rule, 1) == 40.9              # exakt (μ = 0,5, θ = 0, S = 12): 364 / 8,85 = 41,1 ist nur die Erneuerungsnäherung


# ---------------------------------------------------------------- H5

def test_h5_kleinster_fall_geschlossen():
    mu, th = 1.0, 0.1
    e = exp(-mu)
    q = e * th                       # P(X = 1 am Tag 2): nichts verkauft, das eine Stück verschwindet
    l0 = mu - (1 - e)
    lost = l0 + ((1 - q) * l0 + q * mu)
    hold = e * (1 - th) * (1 + (1 - q))
    r = auswerten(1, mu, th, horizon=2)
    assert nahe(r.lost, lost, 1e-12)
    assert nahe(r.hold, hold, 1e-12)
    assert nahe(r.days_x, q, 1e-12)
    assert abs(q - 0.0367879441) < 1e-9


# ---------------------------------------------------------------- H6 (dritte Umsetzung: Pfadsumme mit ausdrücklichem Buchbestand)

def pfadsumme(S, mu, theta, H, T=None, k=None, dmax=40):
    """Zustand (P, B, z) mit B ausdrücklich, Nachfrage einzeln bis dmax. Am Tag H zählt nur die Jahresinventur."""
    zust = {(S, S, 0): 1.0}
    lost = hold = cnt = xs = xm = leer = 0.0
    for t in range(1, H + 1):
        neu = {}
        for (P, B, z), m in zust.items():
            if B != P:
                xs += m
            xm += m * (B - P)
            if P == 0 and B > 0:
                leer += m
            for d in range(dmax + 1):
                pd = pois(d, mu)
                y = min(d, P)
                lost += m * pd * (d - y)
                L = P - y
                for sh in range(L + 1):
                    ps = pd * comb(L, sh) * theta**sh * (1 - theta) ** (L - sh)
                    P1 = L - sh
                    B1 = B - y
                    hold += m * ps * P1
                    zaehlen = bool(T is not None and t % T == 0)
                    z1 = z
                    if k:
                        if y == 0:
                            z1 = z + 1
                            if z1 >= k:
                                zaehlen, z1 = True, 0
                        else:
                            z1 = 0
                    if t == H:
                        continue                     # Tag H: nur die Jahresinventur, unten gezählt
                    if zaehlen:
                        cnt += m * ps
                        B1 = P1
                    ordr = max(S - B1, 0)
                    key = (P1 + ordr, B1 + ordr, z1)
                    neu[key] = neu.get(key, 0.0) + m * ps
        zust = neu
    cnt += 1.0
    return dict(lost=lost, hold=hold, cnt=cnt, xs=xs, xm=xm, leer=leer)


@pytest.mark.parametrize("name,T,k", [("blind", None, None), ("alle 3 Tage", 3, None), ("k = 2", None, 2), ("täglich", 1, None)])
def test_h6_pfadsumme_gegen_kette(name, T, k):
    S, mu, th, Hh = 3, 1.0, 0.15, 10
    a = pfadsumme(S, mu, th, Hh, T, k)
    b = auswerten(S, mu, th, T=T, k=k, horizon=Hh)
    assert abs(a["lost"] - b.lost) < 1e-9
    assert abs(a["hold"] - b.hold) < 1e-9
    assert abs(a["cnt"] - b.cnt) < 1e-9
    assert abs(a["xs"] - b.days_x) < 1e-9
    assert abs(a["xm"] - b.x_sum) < 1e-9
    assert abs(a["leer"] - b.days_leer) < 1e-9


def test_h6_die_drei_regeln_unterscheiden_sich_und_grenzfaelle():
    S, mu, th, Hh = 3, 1.0, 0.15, 10
    kosten_drei = {round(auswerten(S, mu, th, T=T, k=k, horizon=Hh).cost(0.05, 1.0), 9) for T, k in ((None, None), (3, None), (None, 2))}
    assert len(kosten_drei) == 3
    # theta = 0: Zählungen ändern die Verkäufe nicht
    assert abs(auswerten(S, mu, 0.0, horizon=Hh).lost - auswerten(S, mu, 0.0, T=3, horizon=Hh).lost) < 1e-12
    # täglich zählen: Hh Zählungen (die am letzten Tag ist die Jahresinventur) und nie ein Phantombestand
    t1 = auswerten(S, mu, th, T=1, horizon=Hh)
    assert abs(t1.cnt - Hh) < 1e-12 and t1.days_x == 0.0


# ---------------------------------------------------------------- H7

def test_h7_drei_definitionen_von_fehlerhaft():
    a = beispiel()["ohne"]
    regal, buch = a["zeilen"][-1][3:5]
    assert (regal, buch) == (2, 3)
    assert sum(1 for z in a["zeilen"] if z[5] > 0) / 3 == 1.0          # Artikel-Tage mit Abweichung: 100 %
    assert abs((buch - regal) / buch - 1 / 3) < 1e-12                  # fehlende Stücke je Buchstück: 33 %
    S, mu, th, Hh = 3, 1.0, 0.2, 10
    p = pfadsumme(S, mu, th, Hh)
    r = auswerten(S, mu, th, horizon=Hh)
    assert abs(p["xm"] - r.x_sum) < 1e-9
    assert abs(p["leer"] - r.days_leer) < 1e-9
    assert r.leer_share <= r.x_units_share <= r.x_share
    for kleiner in (auswerten(5, 1.0, 0.0),):
        assert kleiner.x_share == kleiner.x_units_share == kleiner.leer_share == 0.0


# ---------------------------------------------------------------- H8

def test_h8_nullverkaufsregel_gegen_zufall():
    q = exp(-2.0)
    assert erwartete_wartezeit(q, 5) > 25000
    r = auswerten(8, 2.0, 0.01, k=5)
    assert 1.0 <= r.cnt < 1.2
    r2 = auswerten(6, 0.5, 0.005, k=3)
    assert 41.0 <= r2.cnt <= 43.0
