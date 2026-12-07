"""Exakte Kette des Phantombestand-Modells (Modellannahmen, alle Zahlen erfunden).

Modell: ein Artikel, Nachfrage D je Tag Poisson(mu), Verkauf y = min(D, P) mit dem wahren Regalbestand P. Von den nach dem Verkauf
verbliebenen Stücken verschwindet jedes mit der Wahrscheinlichkeit theta je Tag unbemerkt (Schwund; nur negative Fehler). Der Buchbestand B
sinkt nur mit den Verkäufen. Phantombestand X = B - P >= 0 (fehlende Stücke).

Aufgefüllt wird nach dem Buchbestand auf S (Lieferzeit 0, physisch geliefert). Dann gilt zu jedem Tagesanfang B = S und P = S - X: Bei
Bestellung S - B1 mit B1 = S - y kommen y Stücke ins Regal, und X wächst zwischen zwei Zählungen nur um den Schwund. Der Zustand der
Kette ist deshalb nur X (und für die Regel „k Tage ohne Verkauf“ der Zähler z). Die Vereinfachung gilt nicht für den Bayes-Filter
(`phb_bayes.py`): dort ordnet die Regel nach der Schätzung, und B ist nicht S.

Eine Zählung setzt B := P (Zählung am Tagesende nach dem Schwund, Preis c). Horizont H = 364 Tage; am Ende gibt es **genau eine**
Jahresinventur. Eine Regelzählung am Tag 364 fällt mit ihr zusammen und zählt nicht doppelt (Konvention dieser Demo; die Planung rechnete
bei Zählabständen, die 364 teilen, am Jahresende doppelt: +c/364 je Tag, siehe BAUSTAND.md).

Kosten je Tag = (p * entgangene Nachfrage + h * Bestand nach Schwund + c * Zählungen) / H. p = 1 (Einheit: ein entgangener Verkauf)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from phb_tafeln import binomial_rows, poisson_pmf, poisson_sf

H = 364
P_VERLUST = 1.0        # Einheit der Kosten: ein entgangener Verkauf kostet 1
TS = (7, 14, 28, 56, 91, 182)   # Zählabstände der Inventur-Suche
KS = (2, 3, 5, 8, 13)           # Schwellen der Nullverkaufsregel


@dataclass(frozen=True)
class Ergebnis:
    """Exakte Summen über den Horizont für eine Regel mit festem S (unabhängig von p, h, c)."""

    S: int
    mu: float
    theta: float
    T: int | None
    k: int | None
    horizon: int
    lost: float          # erwartete entgangene Nachfrage (Stück)
    hold: float          # Summe der Bestände nach Schwund (Stück-Tage)
    cnt: float           # Zählungen einschließlich der Jahresinventur
    cnt_rule: float      # Zählungen der Regel ohne Jahresinventur
    false_rule: float    # davon Zählungen ohne Befund (nichts fehlte)
    days_x: float        # Tage mit Phantombestand X > 0
    days_leer: float     # Tage, an denen das System S zeigt und das Regal leer ist (X = S > 0)
    x_sum: float         # Summe der fehlenden Stücke über die Tage
    days_loss: float     # Tage mit entgangener Nachfrage (erwartet)

    @property
    def lost_frac(self) -> float:
        return self.lost / (self.mu * self.horizon)

    @property
    def x_share(self) -> float:
        return self.days_x / self.horizon

    @property
    def leer_share(self) -> float:
        return self.days_leer / self.horizon

    @property
    def x_units_share(self) -> float:
        return (self.x_sum / self.horizon) / self.S

    @property
    def loss_days_share(self) -> float:
        return self.days_loss / self.horizon

    @property
    def sold(self) -> float:
        return self.mu * self.horizon - self.lost

    def cost(self, h: float, c: float, p: float = P_VERLUST) -> float:
        """Kosten je Tag."""
        return (p * self.lost + h * self.hold + c * self.cnt) / self.horizon


def _bauen(S: int, mu: float, theta: float, k: int | None, forced: bool):
    """Übergangsmatrix M (Spalte = Start, Zeile = Ziel) auf (X, z) und Vektoren je Startzustand.

    Rückgabe: M, V mit den Zeilen lost, hold, cnt, false, xpos, leer, xs, lossday."""
    kz = k if k else 1
    n = (S + 1) * kz
    M = np.zeros((n, n))
    V = np.zeros((8, n))
    pmf_all = poisson_pmf(mu)
    sf = poisson_sf(mu)                              # sf[j] = P(D >= j)
    rows = binomial_rows(S, theta)
    BP = np.zeros((S + 1, S + 1))                    # BP[L, sh] = P(Schwund sh | L Stücke)
    for L in range(S + 1):
        BP[L, : L + 1] = rows[L]
    for X in range(S + 1):
        P = S - X
        pmf = np.zeros(P + 1)
        if P > 0:
            pmf[:P] = pmf_all[:P]
            pmf[P] = sf[P]                           # y = P heißt: Nachfrage >= P
        else:
            pmf[0] = 1.0                             # kein Bestand: y = 0 mit Sicherheit
        e_min = math.fsum(sf[1 : P + 1])             # E[min(D, P)] = sum_{j=1..P} P(D >= j)
        yv = np.arange(P + 1)
        W = pmf[:, None] * BP[P - yv, :]             # (y, sh)
        w_all = W.sum(axis=0)
        w_y0 = W[0]
        w_pos = w_all - w_y0
        hold = float((pmf * (P - yv)).sum() * (1.0 - theta))
        for z in range(kz):
            col = X * kz + z
            V[0, col] = mu - e_min
            V[1, col] = hold
            V[4, col] = 1.0 if X > 0 else 0.0
            V[5, col] = 1.0 if (S > 0 and X == S) else 0.0
            V[6, col] = X
            V[7, col] = sf[P + 1]                    # P(D > P)
            if not k:
                if forced:
                    M[0, col] += pmf.sum()
                    V[2, col] = pmf.sum()
                    V[3, col] = w_all[0] if X == 0 else 0.0
                else:
                    M[X : X + P + 1, col] += w_all[: P + 1]
                continue
            if forced:
                raise ValueError("Zählabstand T und Nullverkaufsregel k werden nicht gemischt")
            M[X * kz : (X + P + 1) * kz : kz, col] += w_pos[: P + 1]
            if z + 1 >= k:
                M[0, col] += w_y0.sum()
                V[2, col] = w_y0.sum()
                V[3, col] = w_y0[0] if X == 0 else 0.0
            else:
                M[(X + np.arange(P + 1)) * kz + z + 1, col] += w_y0[: P + 1]
    return M, V


@lru_cache(maxsize=8192)
def auswerten(S: int, mu: float, theta: float, T: int | None = None, k: int | None = None, horizon: int = H) -> Ergebnis:
    """Exakte Kennzahlen einer Regel. T = Zählabstand in Tagen (None oder >= horizon: nur die Jahresinventur), k = Nullverkaufsregel (oder None).

    Zählung des Zählabstands: am Ende der Tage T, 2T, ... unter dem Horizont; am Ende des Horizonts gibt es genau eine Zählung (Jahresinventur)."""
    if S < 1:
        raise ValueError("S muss >= 1 sein")
    if T is not None and T < horizon and k:
        raise ValueError("Zählabstand T und Nullverkaufsregel k werden nicht gemischt")
    Mn, Vn = _bauen(S, mu, theta, k, False)
    forced = None
    if T is not None and T < horizon:
        forced = _bauen(S, mu, theta, None, True)
    kz = k if k else 1
    n = (S + 1) * kz
    u = np.zeros(n)
    u[0] = 1.0
    acc = np.zeros(8)
    for t in range(1, horizon + 1):
        if forced is not None and t % T == 0 and t < horizon:
            M, V = forced
        else:
            M, V = Mn, Vn
        if t == horizon:
            v = V @ u
            acc[[0, 1, 4, 5, 6, 7]] += v[[0, 1, 4, 5, 6, 7]]       # am letzten Tag zählt nur die Jahresinventur
        else:
            acc += V @ u
            u = M @ u
    return Ergebnis(S, mu, theta, T, k, horizon, lost=acc[0], hold=acc[1], cnt=acc[2] + 1.0, cnt_rule=acc[2], false_rule=acc[3],
                    days_x=acc[4], days_leer=acc[5], x_sum=acc[6], days_loss=acc[7])


# ---------------------------------------------------------------- Regelsuche

@dataclass(frozen=True)
class Tafel:
    """Alle Ergebnisse einer Einstellung (mu, theta): je Regel und S die Summen aus `auswerten`."""

    mu: float
    theta: float
    blind: tuple[Ergebnis, ...]                          # S = 1 .. smax_blind
    inventur: dict                                       # T -> Ergebnisse für S = 1 .. smax_regel
    null: dict                                           # k -> Ergebnisse für S = 1 .. smax_regel
    orakel: tuple[Ergebnis, ...]                         # täglich zählen (Zählung kostenlos), S = 1 .. smax_regel


def smax_regel(mu: float) -> int:
    """Obergrenze der S-Suche für Inventur, Nullverkauf und Orakel."""
    return int(math.ceil(4 * mu + 12))


@lru_cache(maxsize=64)
def tafel(mu: float, theta: float, smax_blind: int = 60, smax: int | None = None) -> Tafel:
    """Rechnet alle Regeln für S = 1.. (exakt). Rechenzeit einige Sekunden; das Ergebnis hängt nicht von p, h, c ab."""
    smax = smax_regel(mu) if smax is None else smax
    blind = tuple(auswerten(S, mu, theta) for S in range(1, smax_blind + 1))
    inv = {T: tuple(auswerten(S, mu, theta, T=T) for S in range(1, smax + 1)) for T in TS}
    null = {kk: tuple(auswerten(S, mu, theta, k=kk) for S in range(1, smax + 1)) for kk in KS}
    orakel = tuple(auswerten(S, mu, theta, T=1) for S in range(1, smax + 1))
    return Tafel(mu, theta, blind, inv, null, orakel)


def bestes(ergebnisse, h: float, c: float, platz: int | None = None, p: float = P_VERLUST):
    """Billigstes Ergebnis über S (kleinstes S bei Gleichstand); platz = größtes erlaubtes S. Rückgabe: (Ergebnis, am_rand)."""
    kand = [e for e in ergebnisse if platz is None or e.S <= platz]
    if not kand:
        raise ValueError("kein S unter dem Regalplatz")
    best = None
    for e in kand:
        if best is None or e.cost(h, c, p) < best.cost(h, c, p) - 1e-12:
            best = e
    return best, best.S >= kand[-1].S


def beste_inventur(t: Tafel, h: float, c: float, platz: int | None = None):
    """Beste Inventur über T in TS und S: (Ergebnis, am_rand_S)."""
    best = None
    for T in TS:
        e, rand = bestes(t.inventur[T], h, c, platz)
        if best is None or e.cost(h, c) < best[0].cost(h, c) - 1e-12:
            best = (e, rand)
    return best


def beste_nullverkaufsregel(t: Tafel, h: float, c: float, platz: int | None = None):
    best = None
    for kk in KS:
        e, rand = bestes(t.null[kk], h, c, platz)
        if best is None or e.cost(h, c) < best[0].cost(h, c) - 1e-12:
            best = (e, rand)
    return best


def orakel_kosten(e: Ergebnis, h: float) -> float:
    """Kosten je Tag des Orakels (Zählung täglich und kostenlos)."""
    return e.cost(h, 0.0)


def bestes_orakel(t: Tafel, h: float, platz: int | None = None):
    return bestes(t.orakel, h, 0.0, platz)


def umkehrpunkt_zaehlpreis(t: Tafel, h: float, platz: int | None = None, c_max: float = 1000.0):
    """Zählpreis c, ab dem die blinde Regel billiger ist als die beste Inventur (Bisektion; None, wenn nie oder schon bei c = 0).

    Beide Seiten sind Kosten je Tag der jeweils besten Einstellung bei diesem c; die Inventur ist bei c = 0 billiger, wenn sie überhaupt
    etwas rettet."""
    def diff(c: float) -> float:
        return beste_inventur(t, h, c, platz)[0].cost(h, c) - bestes(t.blind, h, c, platz)[0].cost(h, c)

    if diff(0.0) >= 0.0 or diff(c_max) < 0.0:
        return None
    lo, hi = 0.0, c_max
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if diff(mid) < 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)
