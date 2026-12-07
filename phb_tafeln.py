"""Wahrscheinlichkeitstafeln (Poisson, Binomial) nur aus den vier Grundrechenarten und `decimal`: auf jeder Plattform dieselben Bits.

Weder `scipy` noch `math.exp` (C-Bibliothek) kommen vor. Die Tafeln speisen die exakte Kette (`phb_model.py`), den Bayes-Filter
(`phb_bayes.py`) und die Zufallszahlen (`phb_zufall.py`): Eine Zufallszahl wird mit der Verteilungsfunktion aus denselben Tafeln
verglichen, aus denen die Kette ihre Wahrscheinlichkeiten nimmt, so bleiben Zufall und exakte Rechnung ohne Modellbruch vergleichbar."""

from __future__ import annotations

import decimal
from functools import lru_cache

import numpy as np

_CTX = decimal.Context(prec=45)
KMAX_POISSON = 400   # größter Wert, den die Poisson-Tafel führt (mu <= 3: schon ab etwa 40 ist die Masse kleiner als 1e-30)


def exact_exp(x: float) -> float:
    """e^x auf jeder Plattform bitgleich (45 Stellen, einmal auf double gerundet)."""
    return float(_CTX.exp(decimal.Decimal(x)))


@lru_cache(maxsize=256)
def poisson_pmf(mu: float, kmax: int = KMAX_POISSON) -> np.ndarray:
    """P(D = k) für k = 0..kmax, D ~ Poisson(mu); Rekursion p_k = p_{k-1} mu / k. Nur lesen, nie ändern."""
    if mu < 0:
        raise ValueError("mu muss >= 0 sein")
    p = np.zeros(kmax + 1)
    p[0] = exact_exp(-mu)
    for k in range(1, kmax + 1):
        p[k] = p[k - 1] * mu / k
    p.setflags(write=False)
    return p


@lru_cache(maxsize=256)
def poisson_sf(mu: float, kmax: int = KMAX_POISSON) -> np.ndarray:
    """sf[k] = P(D >= k) für k = 0..kmax + 1 (Summe von hinten: kleine Werte bleiben genau). sf[0] = 1 bis auf Rundung."""
    p = poisson_pmf(mu, kmax)
    sf = np.zeros(kmax + 2)
    acc = 0.0
    for k in range(kmax, -1, -1):
        acc += p[k]
        sf[k] = acc
    sf.setflags(write=False)
    return sf


def poisson_cdf_table(mu: float, kmax: int = KMAX_POISSON) -> np.ndarray:
    """Verteilungsfunktion F[k] = P(D <= k), vorn abgeschnitten, sobald 1 - F unter 1e-17 liegt; das letzte Element ist genau 1."""
    p = poisson_pmf(mu, kmax)
    cdf = []
    acc = 0.0
    for k in range(kmax + 1):
        acc += p[k]
        cdf.append(acc)
        if acc >= 1.0 - 1e-17:
            break
    cdf[-1] = 1.0
    return np.array(cdf)


@lru_cache(maxsize=512)
def binomial_rows(nmax: int, theta: float) -> tuple[np.ndarray, ...]:
    """rows[n][s] = P(Bin(n, theta) = s) für n = 0..nmax und s = 0..n. Potenz und Rekursion nur mit Grundrechenarten."""
    if not 0.0 <= theta < 1.0:
        raise ValueError("theta muss in [0, 1) liegen")
    q = 1.0 - theta
    rows = []
    for n in range(nmax + 1):
        row = np.zeros(n + 1)
        p0 = 1.0
        for _ in range(n):
            p0 *= q
        row[0] = p0
        for s in range(n):
            row[s + 1] = row[s] * ((n - s) * theta) / ((s + 1) * q)
        row.setflags(write=False)
        rows.append(row)
    return tuple(rows)


@lru_cache(maxsize=64)
def binomial_cdf_matrix(nmax: int, theta: float) -> np.ndarray:
    """cdf[n, s] = P(Bin(n, theta) <= s); Spalten bis zur Breite W, ab der überall 1 - cdf unter 1e-16 liegt, letzte Spalte genau 1.

    Für n < W ist cdf[n, s] = 1 ab s = n (die Auffüllung ist exakt); nur wenn W <= n abgeschnitten wird, ist die Masse oberhalb
    unter 1e-16 und gilt als nicht vorhanden."""
    rows = binomial_rows(nmax, theta)
    full = np.ones((nmax + 1, nmax + 1))
    for n, row in enumerate(rows):
        acc = 0.0
        for s in range(n + 1):
            acc += row[s]
            full[n, s] = acc
        full[n, n:] = 1.0
    width = nmax + 1
    for w in range(1, nmax + 2):
        if np.all(1.0 - full[:, w - 1] < 1e-16):
            width = w
            break
    cdf = full[:, :width].copy()
    cdf[:, -1] = 1.0
    return cdf
