"""Orakel-Tests: unabhängige Nachrechnung der Kernaussagen, ohne die Hilfsfunktionen der Demo.

* Exakte Kette (X, z) gegen eine Pfadsumme mit ausdrücklichem Buchbestand (andere Zustandsbeschreibung, Nachfrage einzeln summiert).
* Simulation gegen die exakte Kette (z-Wert der Kosten).
* Filter über den wahren Bestand P: Überzeugung und Bestellung gegen eine Aufzählung mit Wörterbüchern (ohne Matrizen); erwartete Kosten gegen die
  vollständige Aufzählung aller Verkaufsverläufe einer Kleinstinstanz.
* Filter über P gegen Filter über den Fehlbestand X (ohne Deckel dieselben Zahlen); der Deckel xmax = 14 ist schlechter (Lehrbeispiel).
* Poisson- und Binomialtafeln gegen scipy (nur wenn scipy installiert ist)."""

import math
from math import comb, exp, factorial

import numpy as np
import pytest

import phb_bayes as B
import phb_model as M
from phb_zufall import Strom, strom_seed

H_, C_ = 0.05, 1.0


def pois(d, mu):
    return exp(-mu) * mu**d / factorial(d)


# ---------------------------------------------------------------- Kette gegen Pfadsumme (dritte Umsetzung)

def pfad(S, mu, theta, Hz, T=None, k=None, dmax=40):
    zust = {(S, S, 0): 1.0}
    lost = hold = cnt = 0.0
    for t in range(1, Hz + 1):
        neu = {}
        for (P, Bk, z), m in zust.items():
            for d in range(dmax + 1):
                pd = pois(d, mu)
                y = min(d, P)
                lost += m * pd * (d - y)
                L = P - y
                for sh in range(L + 1):
                    ps = pd * comb(L, sh) * theta**sh * (1 - theta) ** (L - sh)
                    P1 = L - sh
                    B1 = Bk - y
                    hold += m * ps * P1
                    zaehlen = bool(T is not None and t % T == 0)
                    z1 = z
                    if k:
                        z1 = z + 1 if y == 0 else 0
                        if z1 >= k:
                            zaehlen, z1 = True, 0
                    if t == Hz:
                        continue
                    if zaehlen:
                        cnt += m * ps
                        B1 = P1
                    q = max(S - B1, 0)
                    key = (P1 + q, B1 + q, z1)
                    neu[key] = neu.get(key, 0.0) + m * ps
        zust = neu
    return lost, hold, cnt + 1.0


@pytest.mark.parametrize("S,mu,th,Hz,T,k", [(2, 0.7, 0.1, 12, None, None), (4, 1.5, 0.05, 9, 4, None), (3, 0.5, 0.08, 14, None, 3),
                                           (1, 2.0, 0.2, 8, 2, None), (5, 1.0, 0.03, 10, None, 1), (3, 1.2, 0.0, 6, 3, None)])
def test_kette_gleich_pfadsumme(S, mu, th, Hz, T, k):
    lost, hold, cnt = pfad(S, mu, th, Hz, T, k)
    e = M.auswerten(S, mu, th, T=T, k=k, horizon=Hz)
    assert e.lost == pytest.approx(lost, abs=1e-9) and e.hold == pytest.approx(hold, abs=1e-9) and e.cnt == pytest.approx(cnt, abs=1e-9)


# ---------------------------------------------------------------- Simulation gegen Kette

@pytest.mark.parametrize("S,mu,th,pol,T,k", [(4, 1.0, 0.02, "blind", None, None), (4, 1.0, 0.02, "periodisch", 28, None), (4, 0.5, 0.02, "null", None, 3),
                                            (6, 2.0, 0.05, "periodisch", 14, None), (3, 2.0, 0.02, "null", None, 2)])
def test_simulation_gleich_kette(S, mu, th, pol, T, k):
    lauf = B.simulate(S, mu, th, 6000, Strom(strom_seed(5, 1)), pol, T=T, k=k)
    ex = M.auswerten(S, mu, th, T=T, k=k)
    km, ks = lauf.kosten(H_, C_)
    assert abs(km - ex.cost(H_, C_)) < 4.0 * ks, (km, ks, ex.cost(H_, C_))
    vm, vs = lauf.verlust()
    assert abs(vm - ex.lost_frac) < 4.0 * vs + 1e-12
    if pol != "blind":
        assert abs(lauf.zaehlungen() - ex.cnt) < 0.2 + 0.05 * ex.cnt            # Zählzahl: Poisson-ähnliche Streuung der Zählungen je Artikel


# ---------------------------------------------------------------- Filter über P: Aufzählung ohne Matrizen

def lik(y, p, mu):
    if y < p:
        return pois(y, mu)
    if y == p:
        return 1.0 - sum(pois(d, mu) for d in range(p))
    return 0.0


def schritt_aufzaehlung(bel: dict, y: int, theta: float, mu: float, S: int):
    """Überzeugung {p: Wahrscheinlichkeit} -> nach Verkauf y, Schwund, Bestellung. Rückgabe: (neue Überzeugung, Bestellung)."""
    post = {p: w * lik(y, p, mu) for p, w in bel.items()}
    z = sum(post.values())
    post = {p: w / z for p, w in post.items() if w > 0}
    nach = {}
    for p, w in post.items():
        rest = p - y
        for sh in range(rest + 1):
            nach[rest - sh] = nach.get(rest - sh, 0.0) + w * comb(rest, sh) * theta**sh * (1 - theta) ** (rest - sh)
    ep = sum(p * w for p, w in nach.items())
    q = max(0, S - math.floor(ep + 0.5))
    return {p + q: w for p, w in nach.items()}, q


@pytest.mark.parametrize("S,mu,th", [(3, 1.0, 0.05), (2, 0.5, 0.1), (5, 2.0, 0.03)])
def test_filter_ueberzeugung_gleich_aufzaehlung(S, mu, th):
    lauf = B.simulate(S, mu, th, 1, Strom(strom_seed(21, S)), "bayes", horizon=60, spur=True)
    bel = {S: 1.0}
    for zeile in lauf.verlauf:
        logbel = zeile["bel"]
        for p in range(len(logbel)):
            assert logbel[p] == pytest.approx(bel.get(p, 0.0), abs=1e-9), (zeile["t"], p)
        if zeile["t"] < len(lauf.verlauf):
            bel, q = schritt_aufzaehlung(bel, zeile["y"], th, mu, S)
            assert q == zeile["order"], zeile["t"]


# ---------------------------------------------------------------- erwartete Kosten des Filters: alle Verkaufsverläufe aufgezählt

def erwartung_filter(S, mu, theta, Hz):
    """Exakte erwartete (entgangene Nachfrage, Bestand nach Schwund) der Bestellregel des Filters über alle Verläufe (Aufzählung)."""
    def rek(joint: dict, t: int):
        # joint[p] = gemeinsame Wahrscheinlichkeit (Verlauf bis hierher, wahrer Bestand p)
        lost = sum(w * sum(pois(d, mu) * max(d - p, 0) for d in range(0, 60)) for p, w in joint.items())
        e_hold = 0.0
        for p, w in joint.items():
            for d in range(0, 60):
                e_hold += w * pois(d, mu) * (p - min(d, p)) * (1 - theta)
        if t == Hz:
            return lost, e_hold
        ymax = max(joint)
        for y in range(ymax + 1):
            post = {p: w * lik(y, p, mu) for p, w in joint.items()}
            m = sum(post.values())
            if m <= 1e-15:
                continue
            nach = {}
            for p, w in post.items():
                rest = p - y
                for sh in range(rest + 1):
                    nach[rest - sh] = nach.get(rest - sh, 0.0) + w * comb(rest, sh) * theta**sh * (1 - theta) ** (rest - sh)
            ep = sum(p * w for p, w in nach.items()) / m
            q = max(0, S - math.floor(ep + 0.5))
            l2, h2 = rek({p + q: w for p, w in nach.items()}, t + 1)
            lost += l2
            e_hold += h2
        return lost, e_hold

    return rek({S: 1.0}, 1)


def test_erwartete_kosten_des_filters_gegen_vollstaendige_aufzaehlung():
    S, mu, th, Hz = 2, 1.0, 0.2, 4
    lost, hold = erwartung_filter(S, mu, th, Hz)
    lauf = B.simulate(S, mu, th, 40000, Strom(strom_seed(99, 1)), "bayes", horizon=Hz)
    sl = lauf.lost.std(ddof=1) / math.sqrt(lauf.n)
    sh = lauf.hold.std(ddof=1) / math.sqrt(lauf.n)
    assert abs(lauf.lost.mean() - lost) < 4 * sl, (lauf.lost.mean(), lost, sl)
    assert abs(lauf.hold.mean() - hold) < 4 * sh, (lauf.hold.mean(), hold, sh)
    assert lauf.null_lik == 0 and lauf.clip_masse < 1e-9


def test_aufzaehlung_stimmt_fuer_den_ersten_tag_von_hand():
    # Ein Tag, S = 2, kein Phantombestand: entgangene Nachfrage 3/e - 1, Bestand nach Schwund (1 - theta) * E[(2 - D)+]
    lost, hold = erwartung_filter(2, 1.0, 0.1, 1)
    assert lost == pytest.approx(3 * exp(-1) - 1, abs=1e-12)
    e_rest = 2 * pois(0, 1.0) + 1 * pois(1, 1.0)
    assert hold == pytest.approx(0.9 * e_rest, abs=1e-12)


# ---------------------------------------------------------------- Filter über P gegen Filter über X; Deckel

def test_p_filter_gleich_x_filter_ohne_deckel():
    for S, mu, th in ((3, 1.0, 0.05), (4, 1.0, 0.02)):
        a = B.simulate(S, mu, th, 150, Strom(strom_seed(7, 1)), "bayes", horizon=140)
        b = B.simulate(S, mu, th, 150, Strom(strom_seed(7, 1)), "bayes_x", xmax=60, horizon=140)
        assert np.max(np.abs(a.kosten_je_artikel(H_, C_, horizon=140) - b.kosten_je_artikel(H_, C_, horizon=140))) < 1e-9
        assert a.null_lik == 0 and b.null_lik == 0 and a.clip_masse < 1e-9


def test_deckel_14_macht_den_filter_schlechter():
    """Die Planung rechnete den Filter über X mit Deckel 14: er überschätzt den Bestand und bestellt zu wenig. Gleiche Zufallszahlen, gleiches S."""
    S, mu, th, n = 3, 1.0, 0.05, 1500
    p = B.simulate(S, mu, th, n, Strom(strom_seed(7, 2)), "bayes")
    x = B.simulate(S, mu, th, n, Strom(strom_seed(7, 2)), "bayes_x", xmax=14)
    assert x.kosten(H_, C_)[0] > p.kosten(H_, C_)[0]
    assert x.verlust()[0] > p.verlust()[0]


# ---------------------------------------------------------------- Tafeln gegen scipy

def test_tafeln_gegen_scipy():
    stats = pytest.importorskip("scipy.stats")
    from phb_tafeln import binomial_rows, poisson_pmf, poisson_sf

    for mu in (0.3, 1.0, 3.0):
        k = np.arange(0, 30)
        assert np.max(np.abs(poisson_pmf(mu)[:30] - stats.poisson.pmf(k, mu))) < 1e-12
        sf = poisson_sf(mu)
        assert np.max(np.abs(sf[:30] - stats.poisson.sf(k - 1, mu))) < 1e-12
    for n, th in ((10, 0.02), (40, 0.05)):
        rows = binomial_rows(n, th)
        for m in (0, 1, 5, n):
            assert np.max(np.abs(rows[m][: m + 1] - stats.binom.pmf(np.arange(m + 1), m, th))) < 1e-12
