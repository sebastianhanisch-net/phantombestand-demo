"""Gefrorene Messungen: Zufallsraster der einfachen Regeln (exakt) und Bayes-Zellen (Simulation).

Erzeugt von `tools/phb_make_tabellen.py` (`--check` rechnet nach und vergleicht). Die App liest nur die JSON-Dateien. Alle Zahlen sind
Modellannahmen: erfundene Raten und Kosten (p = 1, h = 0,05, Zählpreis c = 1 für die Tabellen)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import phb_constants as C
import phb_model as M
from phb_bayes import abstimmen_und_messen
from phb_rng import SplitMix64

HIER = Path(__file__).resolve().parent
DATEI_RASTER = HIER / "phb_tab_regeln.json"
DATEI_BAYES = HIER / "phb_tab_bayes.json"
H_TABELLE, C_TABELLE = 0.05, 1.0


# ---------------------------------------------------------------- Zufallsraster (exakt)

def raster_instanzen(n: int = C.N_RASTER, seed: int = C.SEED_RASTER) -> list[tuple[float, float]]:
    """n Paare (mu, theta): mu log-gleichverteilt in [0,3 ; 3,0], theta log-gleichverteilt in [0,003 ; 0,06], gerundet auf 3 bzw. 5 Stellen."""
    rng = SplitMix64(seed)
    out = []
    for _ in range(n):
        u1, u2 = rng.random(), rng.random()
        mu = math.exp(math.log(0.3) + u1 * (math.log(3.0) - math.log(0.3)))
        th = math.exp(math.log(0.003) + u2 * (math.log(0.06) - math.log(0.003)))
        out.append((round(mu, 3), round(th, 5)))
    return out


def _kurz(e: M.Ergebnis, h: float, c: float, rand: bool | None = None) -> dict:
    d = {"S": e.S, "cost": e.cost(h, c), "lost_frac": e.lost_frac, "cnt": e.cnt}
    if e.T is not None:
        d["T"] = e.T
    if e.k is not None:
        d["k"] = e.k
        d["false_share"] = e.false_rule / e.cnt_rule if e.cnt_rule > 1e-12 else 0.0
    if rand is not None:
        d["rand"] = bool(rand)
    return d


def instanz_rechnen(mu: float, theta: float, h: float = H_TABELLE, c: float = C_TABELLE) -> dict:
    """Beste Regel je Art für eine Instanz (exakt): Orakel, blind, beste Inventur, beste Nullverkaufsregel."""
    t = M.tafel(mu, theta)
    orakel, _ = M.bestes_orakel(t, h)
    blind, rb = M.bestes(t.blind, h, c)
    inv, ri = M.beste_inventur(t, h, c)
    nul, rn = M.beste_nullverkaufsregel(t, h, c)
    return {"mu": mu, "theta": theta, "orakel": _kurz(orakel, h, 0.0), "blind": _kurz(blind, h, c, rb), "inventur": _kurz(inv, h, c, ri),
            "null": _kurz(nul, h, c, rn)}


def raster_rechnen(instanzen=None, h: float = H_TABELLE, c: float = C_TABELLE) -> dict:
    instanzen = raster_instanzen() if instanzen is None else instanzen
    return {"seed": C.SEED_RASTER, "h": h, "c": c, "horizont": C.HORIZONT, "zeilen": [instanz_rechnen(mu, th, h, c) for mu, th in instanzen]}


# ---------------------------------------------------------------- Bayes-Zellen (Simulation)

def sgrid_bayes(mu: float) -> list[int]:
    return list(range(1, int(3 * mu + 7)))


def bayes_zelle(mu: float, theta: float, h: float = H_TABELLE, c: float = C_TABELLE, seed: int = C.SEED_BAYES, **kw) -> dict:
    """Bayes-Filter über P: S auf einem Zufallsstrom (1500 Artikel) abgestimmt, auf einem anderen (3000 Artikel) gemessen. kw: Annahmen des Filters usw."""
    lauf, kurve = abstimmen_und_messen(sgrid_bayes(mu), mu, theta, h, c, seed, **kw)
    km, ks = lauf.kosten(h, c)
    vm, vs = lauf.verlust()
    return {"mu": mu, "theta": theta, "S": lauf.S, "cost": km, "se": ks, "lost_frac": vm, "lost_se": vs, "cnt": lauf.zaehlungen(),
            "rand": lauf.S >= sgrid_bayes(mu)[-1], "max_p": lauf.max_p, "clip": lauf.clip_masse, "null_lik": lauf.null_lik,
            "kurve": [[s, k] for s, k in kurve]}


def bayes_zellen(seed: int = C.SEED_BAYES) -> list[dict]:
    return [bayes_zelle(mu, th, seed=seed) for mu in C.ZELLEN_MU for th in C.ZELLEN_THETA]


def falsche_annahmen() -> list[dict]:
    """Je Zelle: Filter mit richtiger Annahme, mit theta_hat = Faktor * theta und mit mu_hat = Faktor * mu (S je Variante neu abgestimmt)."""
    out = []
    for mu, th in C.FALSCH_ZELLEN:
        zeile = {"mu": mu, "theta": th, "richtig": bayes_zelle(mu, th), "theta_hat": {}, "mu_hat": {}}
        for f in C.FALSCH_FAKTOREN_THETA:
            zeile["theta_hat"][str(f)] = bayes_zelle(mu, th, theta_hat=th * f)
        for f in C.FALSCH_FAKTOREN_MU:
            zeile["mu_hat"][str(f)] = bayes_zelle(mu, th, mu_hat=mu * f)
        out.append(zeile)
    return out


def hybrid() -> list[dict]:
    """Zählung bei Verdacht: Filter zählt, sobald der geschätzte Fehlbestand E[X] mindestens tau erreicht (tau und S auf dem Abstimmungsstrom, gemessen auf dem anderen)."""
    out = []
    for mu, th in C.HYBRID_ZELLEN:
        zeile = {"mu": mu, "theta": th, "ohne": bayes_zelle(mu, th), "tau": {}}
        for tau in C.HYBRID_TAUS:
            zeile["tau"][str(tau)] = bayes_zelle(mu, th, tau=tau)
        out.append(zeile)
    return out


def kappung() -> list[dict]:
    """Filter über X mit Kappung bei xmax gegen den Filter über P (Lehrbeispiel: ein Deckel macht den Filter schlechter)."""
    out = []
    for mu, th in C.KAPPUNG_ZELLEN:
        zeile = {"mu": mu, "theta": th, "p_filter": bayes_zelle(mu, th), "x_filter": {}}
        for xm in C.KAPPUNG_XMAX:
            zeile["x_filter"][str(xm)] = bayes_zelle(mu, th, politik="bayes_x", xmax=xm)
        out.append(zeile)
    return out


def bayes_alles() -> dict:
    return {"seed": C.SEED_BAYES, "h": H_TABELLE, "c": C_TABELLE, "n_abstimmen": 1500, "n_messen": 3000, "zellen": bayes_zellen(),
            "falsch": falsche_annahmen(), "hybrid": hybrid(), "kappung": kappung(), "seed2": C.SEED_BAYES_2, "zellen_seed2": bayes_zellen(C.SEED_BAYES_2)}


# ---------------------------------------------------------------- Ein-/Ausgabe

def schreiben(pfad: Path, daten: dict) -> None:
    pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def laden_raster() -> dict:
    return json.loads(DATEI_RASTER.read_text(encoding="utf-8"))


def laden_bayes() -> dict:
    return json.loads(DATEI_BAYES.read_text(encoding="utf-8"))


def bayes_zelle_finden(daten: dict, mu: float, theta: float) -> dict | None:
    for z in daten["zellen"]:
        if abs(z["mu"] - mu) < 1e-9 and abs(z["theta"] - theta) < 1e-12:
            return z
    return None
