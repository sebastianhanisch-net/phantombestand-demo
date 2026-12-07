"""Simulation über viele Artikel: einfache Regeln und der Bayes-Filter (Schätzung des wahren Bestands aus den Verkäufen).

Modell wie `phb_model.py`. Die Simulation rechnet B und P ausdrücklich (nicht nur X), weil der Bayes-Filter nach der Schätzung auffüllt und
dann B != S gilt.

**Filter über den wahren Bestand P** (`politik="bayes"`, Standard): Die Überzeugung b[p] ist die Wahrscheinlichkeit, dass p Stücke im Regal
liegen. Tagesablauf: (1) Verkauf y = min(D, P) wird beobachtet: Likelihood y < p: P(D = y); y = p: P(D >= p); y > p: 0. (2) Die
Überzeugung verschiebt sich um y nach unten. (3) Schwund: Binomial(p, theta_hat). (4) Auffüllen: bestelle max(0, S - round(E[P])); die
Überzeugung verschiebt sich um die Bestellmenge nach oben. Der Filter kennt mu_hat und theta_hat (bekannt oder falsch angenommen) und den
Buchbestand B; er braucht keine Obergrenze für den Fehlbestand.

**Filter über den Fehlbestand X = B - P mit Kappung** (`politik="bayes_x"`, `xmax`): rechnet dasselbe über X und fasst alle X >= xmax zu einem
Zustand zusammen. Mit xmax = 14 ist das der Fehler der Planung (der Filter überschätzt den Bestand und bestellt zu wenig); mit großem xmax
stimmt er mit dem Filter über P überein. Er dient als Lehrbeispiel und als zweiter Rechenweg im Orakel-Test.

Alle Zufallszahlen kommen aus `phb_zufall.Strom` (SplitMix64): je Tag erst N Nachfragen, dann N Schwundwürfe; so teilen alle Regeln dieselben
Zufallszahlen (gemeinsamer Zufall senkt das Rauschen von Unterschieden)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from phb_model import H
from phb_tafeln import binomial_rows, poisson_pmf, poisson_sf
from phb_zufall import Strom, strom_seed

ZWECK_ABSTIMMEN, ZWECK_MESSEN, ZWECK_LIVE = 1, 2, 3
N_ABSTIMMEN, N_MESSEN = 1500, 3000


@dataclass(frozen=True)
class Lauf:
    """Je Artikel die Summen über den Horizont (Arrays der Länge N) und Diagnosen."""

    S: int
    mu: float
    theta: float
    politik: str
    lost: np.ndarray
    hold: np.ndarray
    cnt: np.ndarray            # einschließlich Jahresinventur
    cnt_rule: np.ndarray
    days_x: np.ndarray         # Tage mit Phantombestand (B > P am Tagesanfang)
    days_leer: np.ndarray      # Tage mit leerem Regal (P = 0 am Tagesanfang)
    max_p: int                 # größter wahrer Bestand im Lauf
    clip_masse: float          # Überzeugung, die über den Rand der Tafel hinaus verschoben wurde (soll 0 sein)
    null_lik: int              # Beobachtungen, die die Überzeugung ausschloss (soll 0 sein)
    verlauf: list | None = None   # Tageszeilen des ersten Artikels (nur mit spur=True)

    @property
    def n(self) -> int:
        return self.lost.size

    def kosten_je_artikel(self, h: float, c: float, p: float = 1.0, horizon: int = H) -> np.ndarray:
        return (p * self.lost + h * self.hold + c * self.cnt) / horizon

    def kosten(self, h: float, c: float, p: float = 1.0, horizon: int = H) -> tuple[float, float]:
        """Mittel und Standardfehler der Kosten je Tag."""
        k = self.kosten_je_artikel(h, c, p, horizon)
        return float(k.mean()), float(k.std(ddof=1) / np.sqrt(k.size))

    def verlust(self, horizon: int = H) -> tuple[float, float]:
        v = self.lost / (self.mu * horizon)
        return float(v.mean()), float(v.std(ddof=1) / np.sqrt(v.size))

    def zaehlungen(self) -> float:
        return float(self.cnt.mean())


def _lik_tabelle(mu_hat: float, m: int) -> np.ndarray:
    """lik[y, p] = P(Verkauf y | wahrer Bestand p) für y, p = 0..m-1."""
    pmf = poisson_pmf(mu_hat)
    sf = poisson_sf(mu_hat)
    lik = np.zeros((m, m))
    for p in range(m):
        lik[:p, p] = pmf[:p]
        lik[p, p] = sf[p]
    return lik


def _schwund_matrix(theta_hat: float, m: int) -> np.ndarray:
    """R[p, p - s] = P(Schwund s | p Stücke)."""
    rows = binomial_rows(m - 1, theta_hat)
    R = np.zeros((m, m))
    for p in range(m):
        R[p, p::-1] = rows[p]          # R[p, p - s] für s = 0..p
    return R


def simulate(S: int, mu: float, theta: float, N: int, strom: Strom, politik: str = "blind", T: int | None = None, k: int | None = None,
             tau: float | None = None, mu_hat: float | None = None, theta_hat: float | None = None, xmax: int = 14,
             horizon: int = H, m_p: int | None = None, spur: bool = False) -> Lauf:
    """Simuliert N Artikel. politik: 'blind' (nur Jahresinventur), 'periodisch' (T), 'null' (k), 'bayes' (Filter über P), 'bayes_x' (Filter über X, xmax).

    tau: Zählung, sobald der geschätzte Fehlbestand E[X] = B - E[P] mindestens tau beträgt (nur Bayes). mu_hat, theta_hat: Annahmen des Filters."""
    if politik not in ("blind", "periodisch", "null", "bayes", "bayes_x"):
        raise ValueError(politik)
    mh = mu if mu_hat is None else mu_hat
    th = theta if theta_hat is None else theta_hat
    P = np.full(N, S, dtype=np.int64)
    B = P.copy()
    z = np.zeros(N, dtype=np.int64)
    lost = np.zeros(N)
    hold = np.zeros(N)
    cnt = np.zeros(N)
    days_x = np.zeros(N)
    days_leer = np.zeros(N)
    max_p = S
    clip = 0.0
    null_lik = 0
    verlauf = [] if spur else None
    if politik == "bayes":
        M = (3 * S + 6) if m_p is None else m_p
        ps = np.arange(M, dtype=np.float64)
        pi = np.arange(M)
        LIK = _lik_tabelle(mh, M)
        R = _schwund_matrix(th, M)
        bel = np.zeros((N, M))
        bel[:, S] = 1.0
    elif politik == "bayes_x":
        K = xmax + 1
        xs = np.arange(K)
        bel = np.zeros((N, K))
        bel[:, 0] = 1.0
        pmf_h = poisson_pmf(mh)
        sf_h = poisson_sf(mh)
        nb = 3 * S + 6 + K
        BT = np.zeros((nb + 1, nb + 1))
        for n_, row in enumerate(binomial_rows(nb, th)):
            BT[n_, : n_ + 1] = row
        dwidth = nb + 1
    for t in range(1, horizon + 1):
        D = strom.poisson(mu, N)
        y = np.minimum(D, P)
        sh = strom.binomial(P - y, theta)
        days_x += B > P
        days_leer += P == 0
        lost += D - y
        P1 = P - y - sh
        hold += P1
        B1 = B - y
        if spur:
            zeile = dict(t=t, P=int(P[0]), B=int(B[0]), D=int(D[0]), y=int(y[0]), sh=int(sh[0]), count=False, order=0)
            if politik == "bayes":
                zeile["bel"] = bel[0].copy()          # Überzeugung zu Beginn des Tages
            verlauf.append(zeile)
        if t == horizon:
            break
        count = np.zeros(N, dtype=bool)
        if politik == "periodisch" and T is not None and T < horizon and t % T == 0:
            count[:] = True
        if politik == "null":
            z = np.where(y == 0, z + 1, 0)
            count = z >= k
            z = np.where(count, 0, z)
        if politik == "bayes":
            post = bel * LIK[np.minimum(y, M - 1)]
            sm = post.sum(axis=1, keepdims=True)
            schlecht = sm[:, 0] <= 0.0
            null_lik += int(schlecht.sum())
            post = np.where(schlecht[:, None], bel, post / np.where(sm <= 0.0, 1.0, sm))
            ymax = int(y.max())
            pad = np.concatenate([post, np.zeros((N, ymax + 1))], axis=1)
            nach = np.take_along_axis(pad, pi[None, :] + y[:, None], axis=1)        # Verschiebung um y nach unten
            bel = nach @ R                                                           # Schwund
            if tau is not None:
                count = (B1 - bel @ ps) >= tau
        elif politik == "bayes_x":
            Ph = B[:, None] - xs[None, :]                                           # wahrer Bestand je Hypothese X = x
            ok = Ph >= 0
            Phc = np.clip(Ph, 0, nb)
            yy = y[:, None]
            lik = np.where(ok & (yy < Ph), pmf_h[np.minimum(yy, len(pmf_h) - 1)],
                           np.where(ok & (yy == Ph), sf_h[Phc], 0.0))
            post = bel * lik
            sm = post.sum(axis=1, keepdims=True)
            schlecht = sm[:, 0] <= 0.0
            null_lik += int(schlecht.sum())
            post = np.where(schlecht[:, None], bel, post / np.where(sm <= 0.0, 1.0, sm))
            rest = np.clip(Ph - yy, 0, nb)
            neu = np.zeros_like(post)
            for x in range(K):
                w = post[:, x : x + 1] * BT[rest[:, x]]                              # (N, dwidth): Wahrscheinlichkeit von Schwund d
                hi = min(K - x, dwidth)
                neu[:, x : x + hi] += w[:, :hi]
                if hi < dwidth:
                    neu[:, K - 1] += w[:, hi:].sum(axis=1)                           # Rest bei xmax zusammengefasst
            bel = neu
            if tau is not None:
                count = (bel @ xs) >= tau
        cnt += count
        if count.any():
            B1 = np.where(count, P1, B1)
            if politik == "bayes":
                bel[count] = 0.0
                bel[count, np.minimum(P1[count], M - 1)] = 1.0
            elif politik == "bayes_x":
                bel[count] = 0.0
                bel[count, 0] = 1.0
        if politik == "bayes":
            ep = bel @ ps
            q = np.maximum(0, S - np.floor(ep + 0.5).astype(np.int64))
            ordr = q
            # Überzeugung um die Bestellmenge nach oben verschieben
            qmax = int(q.max())
            if qmax > 0:
                pad = np.concatenate([np.zeros((N, qmax)), bel], axis=1)
                bel = np.take_along_axis(pad, pi[None, :] + qmax - q[:, None], axis=1)
                # Masse, die über den Rand M-1 hinausgeschoben wurde, fehlt: Betrag festhalten
                clip = max(clip, float(np.max(1.0 - bel.sum(axis=1))))
        elif politik == "bayes_x":
            ep_x = bel @ xs
            ordr = np.maximum(0, S - np.maximum(B1 - np.floor(ep_x + 0.5).astype(np.int64), 0))
        else:
            ordr = np.maximum(0, S - B1)
        P = P1 + ordr
        B = B1 + ordr
        if spur:
            verlauf[-1]['count'] = bool(count[0])
            verlauf[-1]['order'] = int(ordr[0])
        max_p = max(max_p, int(P.max()))
    cnt_rule = cnt.copy()
    cnt = cnt + 1.0
    return Lauf(S, mu, theta, politik, lost, hold, cnt, cnt_rule, days_x, days_leer, max_p, clip, null_lik, verlauf)


def abstimmen_und_messen(sgrid, mu: float, theta: float, h: float, c: float, seed: int, politik: str = "bayes", n_abstimmen: int = N_ABSTIMMEN,
                         n_messen: int = N_MESSEN, **kw):
    """Wählt S auf einem Zufallsstrom (n_abstimmen Artikel) und misst auf einem anderen (n_messen Artikel); kw: Optionen von `simulate`.

    Rückgabe: (Lauf der Messung, Kurve [(S, Kosten der Abstimmung)])."""
    kurve = []
    best = None
    for S in sgrid:
        lauf = simulate(S, mu, theta, n_abstimmen, Strom(strom_seed(seed, ZWECK_ABSTIMMEN)), politik, **kw)
        kosten = lauf.kosten(h, c)[0]
        kurve.append((S, kosten))
        if best is None or kosten < best[1] - 1e-12:
            best = (S, kosten)
    messung = simulate(best[0], mu, theta, n_messen, Strom(strom_seed(seed, ZWECK_MESSEN)), politik, **kw)
    return messung, kurve


def nachtraeglich(prior_p, y: int, mu_hat: float) -> np.ndarray:
    """Überzeugung über den wahren Bestand P nach der Beobachtung eines Verkaufs y (nur die Likelihood, ohne Schwund): prior_p[p] für p = 0..len-1.

    Likelihood: y < p: P(D = y); y = p: P(D >= p); y > p: 0. Ein Verkauf unterhalb des Bestands gibt für alle p > y dieselbe Zahl, also keinen Hinweis."""
    prior = np.asarray(prior_p, dtype=float)
    lik = _lik_tabelle(mu_hat, len(prior))[min(int(y), len(prior) - 1)]
    post = prior * lik
    return post / post.sum()
