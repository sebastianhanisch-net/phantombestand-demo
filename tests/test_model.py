"""Exakte Kette: Randfälle, Erhaltungssätze, Eigenschaften und die Zählzahlen, die sich ohne Zufall ergeben."""

import math

import numpy as np
import pytest

import phb_model as M
from phb_tafeln import binomial_rows, poisson_pmf, poisson_sf

H_, C_ = 0.05, 1.0


# ---------------------------------------------------------------- Erhaltung und Randfälle

@pytest.mark.parametrize("S,mu,th,k,forced", [(1, 0.5, 0.1, None, False), (3, 1.0, 0.02, None, True), (4, 2.0, 0.05, 3, False), (6, 0.3, 0.001, 1, False),
                                              (2, 3.0, 0.06, 13, False)])
def test_uebergangsmatrix_erhaelt_die_wahrscheinlichkeit(S, mu, th, k, forced):
    Mx, V = M._bauen(S, mu, th, k, forced and not k)
    assert np.allclose(Mx.sum(axis=0), 1.0, atol=1e-12)
    assert (Mx >= -1e-15).all()
    assert (V[[0, 1]] >= -1e-15).all()


def test_ohne_schwund_ist_jede_regel_so_gut_wie_das_orakel():
    for T, k in ((None, None), (28, None), (None, 3)):
        e = M.auswerten(4, 1.0, 0.0, T=T, k=k)
        o = M.auswerten(4, 1.0, 0.0, T=1)
        assert e.lost == pytest.approx(o.lost, abs=1e-9) and e.hold == pytest.approx(o.hold, abs=1e-9)
        assert e.days_x == 0.0 and e.x_sum == 0.0 and e.days_leer == 0.0


def test_taeglich_zaehlen_gibt_keinen_phantombestand_und_364_zaehlungen():
    e = M.auswerten(3, 1.0, 0.05, T=1)
    assert e.days_x == 0.0 and e.cnt == pytest.approx(364.0, abs=1e-9) and e.cnt_rule == pytest.approx(363.0, abs=1e-9)


@pytest.mark.parametrize("T,erwartet", [(7, 52), (14, 26), (28, 13), (56, 7), (91, 4), (182, 2), (1, 364)])
def test_zaehlungen_der_inventur_sind_ohne_zufall_bekannt(T, erwartet):
    """T teilt 364: Zählungen an den Tagen T, 2T, ... unter 364 plus die eine Jahresinventur am Tag 364 (keine Doppelzählung)."""
    e = M.auswerten(3, 1.0, 0.02, T=T)
    assert e.cnt == pytest.approx(erwartet, abs=1e-9) and e.cnt_rule == pytest.approx(erwartet - 1, abs=1e-9)


def test_abstand_ab_dem_horizont_ist_die_blinde_regel():
    a = M.auswerten(3, 1.0, 0.02)
    for T in (364, 400):
        b = M.auswerten(3, 1.0, 0.02, T=T)
        assert b.lost == a.lost and b.hold == a.hold and b.cnt == pytest.approx(1.0, abs=1e-12)


def test_abstand_der_nicht_364_teilt_zaehlt_unter_dem_horizont():
    e = M.auswerten(3, 1.0, 0.02, T=100)          # Tage 100, 200, 300 plus Jahresinventur
    assert e.cnt == pytest.approx(4.0, abs=1e-9)


def test_nullverkaufsregel_mit_k_1_zaehlt_jeden_nulltag():
    e = M.auswerten(4, 1.0, 0.0, k=1)
    # theta = 0: Nulltage sind die Tage mit Nachfrage 0 (außer am Jahresende): erwartete Zahl 363 · e^-1
    assert e.cnt_rule == pytest.approx(363 * math.exp(-1.0), rel=1e-9)
    assert e.false_rule == pytest.approx(e.cnt_rule, rel=1e-9)         # ohne Schwund fehlt nie etwas


def test_kleinstes_s_und_fehlerfaelle():
    assert M.auswerten(1, 0.5, 0.02).lost > 0
    with pytest.raises(ValueError):
        M.auswerten(0, 1.0, 0.02)
    with pytest.raises(ValueError):
        M.auswerten(3, 1.0, 0.02, T=7, k=3)


def test_erwarteter_verkauf_gleich_nachfrage_minus_verlust():
    e = M.auswerten(3, 1.0, 0.02, T=28)
    assert e.sold == pytest.approx(364 * 1.0 - e.lost) and 0.0 < e.lost_frac < 1.0
    assert 0.0 <= e.leer_share <= e.x_units_share <= e.x_share <= 1.0


def test_kosten_haengen_linear_von_den_preisen_ab():
    e = M.auswerten(3, 1.0, 0.02, T=28)
    assert e.cost(0.0, 0.0) == pytest.approx(e.lost / 364)
    assert e.cost(H_, 2.0) - e.cost(H_, 1.0) == pytest.approx(e.cnt / 364)
    assert e.cost(0.1, 0.0) - e.cost(0.0, 0.0) == pytest.approx(0.1 * e.hold / 364)
    assert e.cost(0.0, 0.0, p=2.0) == pytest.approx(2 * e.lost / 364)


# ---------------------------------------------------------------- Eigenschaften

def test_mehr_schwund_verliert_mehr_ohne_zaehlung():
    verluste = [M.auswerten(3, 1.0, th).lost for th in (0.0, 0.005, 0.01, 0.02, 0.05)]
    assert all(a < b for a, b in zip(verluste, verluste[1:]))


def test_haeufigeres_zaehlen_verliert_weniger():
    verluste = [M.auswerten(3, 1.0, 0.02, T=T).lost for T in (182, 91, 56, 28, 14, 7, 1)]
    assert all(a > b for a, b in zip(verluste, verluste[1:]))


def test_orakel_verliert_bei_gleichem_s_nie_mehr_nachfrage_als_eine_regel():
    t = M.tafel(1.0, 0.02)
    for kette in [t.blind[:len(t.orakel)], *t.inventur.values(), *t.null.values()]:
        for e, o in zip(kette, t.orakel):
            assert o.lost <= e.lost + 1e-9


def test_bestes_orakel_ist_nie_teurer_als_die_beste_einfache_regel():
    """Bei gleichem S kann eine Regel billiger sein (ihr Regal ist leerer, das spart Lagerkosten); über das beste S hinweg nicht."""
    for mu, th in ((1.0, 0.02), (0.5, 0.05), (2.0, 0.005)):
        t = M.tafel(mu, th)
        o = M.bestes_orakel(t, H_)[0].cost(H_, 0.0)
        for c in (0.0, 1.0, 50.0):
            for e in (M.bestes(t.blind, H_, c)[0], M.beste_inventur(t, H_, c)[0], M.beste_nullverkaufsregel(t, H_, c)[0]):
                assert o <= e.cost(H_, c) + 1e-12, (mu, th, c)


def test_beste_regel_waehlt_das_billigste_s_und_meldet_den_rand():
    t = M.tafel(1.0, 0.02)
    b, rand = M.bestes(t.blind, H_, C_)
    assert all(b.cost(H_, C_) <= e.cost(H_, C_) + 1e-12 for e in t.blind)
    assert rand == (b.S == len(t.blind))
    eng, rand2 = M.bestes(t.blind, H_, C_, platz=2)
    assert eng.S <= 2 and rand2 == (eng.S == 2)
    with pytest.raises(ValueError):
        M.bestes(t.blind, H_, C_, platz=0)


def test_beste_inventur_ist_das_minimum_ueber_alle_abstaende():
    t = M.tafel(1.0, 0.02)
    best, _ = M.beste_inventur(t, H_, C_)
    for T in M.TS:
        assert best.cost(H_, C_) <= min(e.cost(H_, C_) for e in t.inventur[T]) + 1e-12


def test_umkehrpunkt_ist_der_schnittpunkt_und_liegt_ueber_der_alten_planzahl():
    t = M.tafel(1.0, 0.02)
    c = M.umkehrpunkt_zaehlpreis(t, H_)
    assert c is not None
    unten = M.beste_inventur(t, H_, c - 0.01)[0].cost(H_, c - 0.01) - M.bestes(t.blind, H_, c - 0.01)[0].cost(H_, c - 0.01)
    oben = M.beste_inventur(t, H_, c + 0.01)[0].cost(H_, c + 0.01) - M.bestes(t.blind, H_, c + 0.01)[0].cost(H_, c + 0.01)
    assert unten < 0.0 < oben
    assert 72.0 < c < 72.3                   # Nachprüfung: 72,15 ohne Doppelzählung am Jahresende (die Planung rechnete 36,1 mit)


def test_umkehrpunkt_fehlt_wenn_zaehlen_nie_lohnt():
    t = M.tafel(1.0, 0.001)
    c = M.umkehrpunkt_zaehlpreis(t, H_)
    assert c is None or c < 40.0


# ---------------------------------------------------------------- Tafeln und Suchbereich

def test_suchbereich_waechst_mit_mu():
    assert M.smax_regel(0.3) == 14 and M.smax_regel(1.0) == 16 and M.smax_regel(3.0) == 24
    t = M.tafel(0.5, 0.01)
    assert len(t.blind) == 60 and len(t.orakel) == M.smax_regel(0.5) and set(t.inventur) == set(M.TS) and set(t.null) == set(M.KS)


def test_poisson_und_binomial_tafeln_summieren_sich_zu_eins():
    assert abs(poisson_pmf(3.0).sum() - 1.0) < 1e-12
    sf = poisson_sf(2.0)
    assert sf[0] == pytest.approx(1.0) and np.all(np.diff(sf) <= 1e-18)
    assert np.allclose([r.sum() for r in binomial_rows(30, 0.05)], 1.0)
