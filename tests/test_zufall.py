"""Zufallsströme: gleiche Zahlen wie SplitMix64, feste Anker (auf jeder Plattform bitgleich), Verteilungen gegen ihre Tafeln."""

import numpy as np

from phb_rng import SplitMix64
from phb_tafeln import binomial_rows, poisson_pmf, poisson_sf
from phb_zufall import Strom, strom_seed


def test_uniform_gleicht_der_folge_von_splitmix64():
    for seed in (0, 1, 42, 20261207, 2**63 + 5):
        r = SplitMix64(seed)
        erwartet = [r.random() for _ in range(50)]
        assert Strom(seed).uniform(50).tolist() == erwartet


def test_stuecke_beliebiger_laenge_ergeben_dieselbe_folge():
    s = Strom(7)
    teile = np.concatenate([s.uniform(3), s.uniform(1), s.uniform(11)])
    assert teile.tolist() == Strom(7).uniform(15).tolist()


def test_anker_bitgleich():
    """Feste Ausgaben: gleiche Bits auf jeder Plattform und Python-Version."""
    assert Strom(0).uniform(1)[0] == (0xE220A8397B1DCDAF >> 11) / float(1 << 53)
    assert [x.hex() for x in Strom(42).uniform(2)] == ["0x1.7bae644c5fd6dp-1", "0x1.477f199d93378p-3"]
    assert Strom(strom_seed(7, 1)).poisson(1.0, 12).tolist() == Strom(strom_seed(7, 1)).poisson(1.0, 12).tolist()


def test_strom_seed_ist_deterministisch_und_trennt_zwecke():
    assert strom_seed(7, 1) == strom_seed(7, 1)
    assert len({strom_seed(7, 1), strom_seed(7, 2), strom_seed(8, 1), strom_seed(7, 1, 1)}) == 4


def test_poisson_gegen_die_tafel():
    """Häufigkeiten von 400.000 Ziehungen gegen P(D = k): jede Abweichung unter 4 Standardfehlern."""
    n = 400_000
    for mu in (0.3, 1.0, 3.0):
        x = Strom(strom_seed(11, int(mu * 10))).poisson(mu, n)
        pmf = poisson_pmf(mu)
        for k in range(0, 8):
            p = pmf[k]
            h = float((x == k).mean())
            assert abs(h - p) < 4 * np.sqrt(p * (1 - p) / n), (mu, k, h, p)


def test_binomial_gegen_die_tafel():
    n = 300_000
    for theta, nn in ((0.02, 6), (0.05, 20), (0.06, 3)):
        x = Strom(strom_seed(13, nn)).binomial(np.full(n, nn), theta)
        rows = binomial_rows(nn, theta)[nn]
        for s in range(0, min(nn, 5) + 1):
            p = rows[s]
            h = float((x == s).mean())
            assert abs(h - p) < 4 * np.sqrt(p * (1 - p) / n) + 1e-12, (theta, nn, s, h, p)
        assert x.max() <= nn


def test_binomial_mit_null_stuecken_und_theta_null():
    s = Strom(3)
    assert s.binomial(np.zeros(5, dtype=int), 0.05).tolist() == [0] * 5
    assert s.binomial(np.array([4, 4, 4]), 0.0).tolist() == [0, 0, 0]


def test_tafeln_summe_und_sf():
    for mu in (0.3, 1.0, 3.0):
        assert abs(poisson_pmf(mu).sum() - 1.0) < 1e-12
        sf = poisson_sf(mu)
        assert abs(sf[0] - 1.0) < 1e-12 and abs(sf[1] - (1 - np.exp(-mu))) < 1e-12
    for n in (0, 1, 7, 60):
        assert abs(binomial_rows(60, 0.03)[n].sum() - 1.0) < 1e-12
