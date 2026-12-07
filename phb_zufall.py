"""Zufallsströme aus SplitMix64, vektorisiert: gleiche Zufalls-Seeds geben auf jeder Plattform dieselben Zahlen.

Die k-te Ausgabe von `phb_rng.SplitMix64(seed)` ist `mix(seed + k * GAMMA)`. Ein ganzes Feld von Ausgaben lässt sich deshalb mit
`uint64`-Feldern rechnen (die Überläufe sind Absicht und entsprechen der Rechnung modulo 2^64); `Strom.uniform(n)` liefert dieselben
Zahlen wie n Aufrufe von `SplitMix64.random()` (geprüft in `tests/test_zufall.py`).

Poisson und Binomial werden durch Umkehrung der Verteilungsfunktion gezogen (`phb_tafeln.py`): ein Vergleich von u mit Tafelwerten, die nur
aus den Grundrechenarten stammen. Keine Bibliothek mit eigenem Zufall, keine C-Bibliothek: auf Windows und Linux bitgleich."""

from __future__ import annotations

import numpy as np

from phb_rng import MASK
from phb_tafeln import binomial_cdf_matrix, poisson_cdf_table

GAMMA = 0x9E3779B97F4A7C15
_G = np.uint64(GAMMA)
_C1 = np.uint64(0xBF58476D1CE4E5B9)
_C2 = np.uint64(0x94D049BB133111EB)
_S30, _S27, _S31, _S11 = np.uint64(30), np.uint64(27), np.uint64(31), np.uint64(11)
_ZWEI53 = float(1 << 53)
NMAX_BINOM = 256     # größte Stückzahl, für die ein Schwundwurf möglich ist


def mischen(z: np.ndarray) -> np.ndarray:
    """Die Mischfunktion von SplitMix64 auf einem uint64-Feld."""
    with np.errstate(over="ignore"):
        z = (z ^ (z >> _S30)) * _C1
        z = (z ^ (z >> _S27)) * _C2
        return z ^ (z >> _S31)


def mische_zahl(z: int) -> int:
    """Dieselbe Mischfunktion auf einer Python-Zahl (modulo 2^64)."""
    z &= MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)


def strom_seed(*teile: int) -> int:
    """Ein 64-Bit-Zufalls-Seed aus mehreren ganzen Zahlen (Zufalls-Seed der Demo, Zweck, Wiederholung): kein hash(), auf jeder Plattform gleich."""
    z = 0x1234567
    for t in teile:
        z = mische_zahl(z + (int(t) & MASK) * GAMMA + 1)
    return z


class Strom:
    """Ein Zufallsstrom: die Folge von `SplitMix64(seed)`, in Stücken beliebiger Länge abgerufen."""

    def __init__(self, seed: int):
        self.seed = seed & MASK
        self.zaehler = 0
        self._cdf_poisson: dict[float, np.ndarray] = {}

    def uniform(self, n: int) -> np.ndarray:
        """n gleichverteilte Zahlen in [0, 1) mit 53 Bit; nächste Ausgaben der Folge."""
        start = (self.seed + (self.zaehler + 1) * GAMMA) & MASK
        with np.errstate(over="ignore"):
            zustand = np.uint64(start) + np.arange(n, dtype=np.uint64) * _G
        self.zaehler += n
        return (mischen(zustand) >> _S11).astype(np.float64) / _ZWEI53

    def poisson(self, mu: float, n: int) -> np.ndarray:
        """n Poisson(mu)-Zahlen: kleinster Wert k mit F(k) > u."""
        if mu not in self._cdf_poisson:
            self._cdf_poisson[mu] = poisson_cdf_table(mu)
        return np.searchsorted(self._cdf_poisson[mu], self.uniform(n), side="right").astype(np.int64)

    def binomial(self, n_je: np.ndarray, theta: float) -> np.ndarray:
        """Für jedes Element Bin(n_je[i], theta): kleinster Wert s mit F_n(s) > u."""
        n_je = np.asarray(n_je, dtype=np.int64)
        u = self.uniform(n_je.size)
        if theta <= 0.0 or n_je.size == 0:
            return np.zeros(n_je.size, dtype=np.int64)
        if int(n_je.max()) > NMAX_BINOM:
            raise ValueError(f"Binomial: n = {int(n_je.max())} über der Tafelgröße {NMAX_BINOM}")
        cdf = binomial_cdf_matrix(NMAX_BINOM, theta)     # nur von theta abhängig, nicht vom größten n des Tages: gleiche Bits für jede Aufrufreihenfolge
        zeilen = cdf[n_je]
        return (zeilen <= u[:, None]).sum(axis=1).astype(np.int64)
