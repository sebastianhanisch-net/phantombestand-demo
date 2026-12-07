"""Kennzahlen, Vergleiche und Verdikte (reine Funktionen: `verdict_*(...) -> (Art, Text)`).

Alle Zahlen sind Modellannahmen (erfundene Raten und Kosten). Exakte Zahlen kommen aus `phb_model`, Simulationszahlen aus `phb_bayes`,
gefrorene Raster aus `phb_frozen`."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

import phb_constants as C
import phb_model as M
from phb_bayes import simulate
from phb_zufall import Strom, strom_seed


@dataclass(frozen=True)
class Settings:
    mu: float = C.DEFAULT_MU
    theta: float = C.DEFAULT_THETA
    s: int = C.DEFAULT_S
    t: int = C.DEFAULT_T
    k: int = C.DEFAULT_K
    c: float = C.DEFAULT_C
    h: float = C.DEFAULT_H
    seed: int = C.DEFAULT_SEED


def z(x: float, stellen: int = 1) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def prozent(x: float, stellen: int = 1) -> str:
    return z(100.0 * x, stellen)


def vorzeichen(x: float, stellen: int = 1) -> str:
    """Prozentzahl mit Vorzeichen und Dezimalkomma (echtes Minuszeichen); Werte, die auf 0 runden, ohne Vorzeichen."""
    text = f"{abs(100.0 * x):.{stellen}f}".replace(".", ",")
    if float(text.replace(",", ".")) == 0.0:
        return text
    return ("+" if x > 0 else "−") + text


def relativ(a: float, b: float) -> float:
    """(a - b) / b; ohne Bezug (b = 0) gibt es keinen Unterschied zu nennen."""
    return 0.0 if b <= 0 else (a - b) / b


# ---------------------------------------------------------------- Regeln bei den eingestellten Werten (exakt)

@dataclass(frozen=True)
class Zeile:
    name: str
    art: str                     # orakel, blind, blind_best, inventur, inventur_best, null, null_best
    e: M.Ergebnis
    kosten: float                # je Tag
    rand: bool = False           # bestes S am Rand der Suche


def regeln(s: Settings, platz: int | None = None) -> list[Zeile]:
    """Orakel, blinde Regel, Inventur und Nullverkaufsregel: mit dem eingestellten S und abgestimmt (bestes S bzw. bestes T/k und S nach Kosten)."""
    t = M.tafel(s.mu, s.theta)
    obergrenze = len(t.orakel) if platz is None else min(platz, len(t.orakel))
    s_hand = max(1, min(s.s, obergrenze))
    o, _ = M.bestes_orakel(t, s.h, platz)
    zeilen = [Zeile("Orakel (täglich zählen, kostenlos)", "orakel", o, o.cost(s.h, 0.0))]
    blind_hand = t.blind[min(s_hand, len(t.blind)) - 1]
    zeilen.append(Zeile(f"Nur Jahresinventur, S = {s_hand}", "blind", blind_hand, blind_hand.cost(s.h, s.c)))
    b, rb = M.bestes(t.blind, s.h, s.c, platz)
    zeilen.append(Zeile(f"Nur Jahresinventur, abgestimmt (S = {b.S})", "blind_best", b, b.cost(s.h, s.c), rb))
    inv_hand = M.auswerten(s_hand, s.mu, s.theta, T=s.t)
    zeilen.append(Zeile(f"Inventur alle {s.t} Tage, S = {s_hand}", "inventur", inv_hand, inv_hand.cost(s.h, s.c)))
    iv, ri = M.beste_inventur(t, s.h, s.c, platz)
    zeilen.append(Zeile(f"Inventur abgestimmt (alle {iv.T} Tage, S = {iv.S})", "inventur_best", iv, iv.cost(s.h, s.c), ri))
    null_hand = M.auswerten(s_hand, s.mu, s.theta, k=s.k)
    zeilen.append(Zeile(f"{s.k} Tage ohne Verkauf, S = {s_hand}", "null", null_hand, null_hand.cost(s.h, s.c)))
    nu, rn = M.beste_nullverkaufsregel(t, s.h, s.c, platz)
    zeilen.append(Zeile(f"Nullverkauf abgestimmt (k = {nu.k}, S = {nu.S})", "null_best", nu, nu.cost(s.h, s.c), rn))
    return zeilen


def zeile(zeilen: list[Zeile], art: str) -> Zeile:
    return next(x for x in zeilen if x.art == art)


def billigste_einfache_regel(zeilen: list[Zeile]) -> str:
    """Art der billigsten abgestimmten einfachen Regel (blind_best, inventur_best, null_best); bei Gleichstand die frühere in dieser Reihenfolge."""
    kand = [zeile(zeilen, a) for a in ("blind_best", "inventur_best", "null_best")]
    best = kand[0]
    for x in kand[1:]:
        if x.kosten < best.kosten - 1e-12:
            best = x
    return best.art


def fuenf_masse(e: M.Ergebnis, orakel: M.Ergebnis) -> dict:
    """Sechs Maße für „wie schlimm ist der falsche Bestand“ bei derselben Regel (Anteile in 0..1)."""
    return {
        "verlorene Nachfrage (Stück, in % der Nachfrage)": e.lost_frac,
        "Tage mit entgangener Nachfrage": e.loss_days_share,
        "Verkaufsverlust gegen das Orakel (in % der Orakel-Verkäufe)": (orakel.sold - e.sold) / orakel.sold,
        "Tage mit Phantombestand (Buch über Regal)": e.x_share,
        "fehlende Stücke je Buchstück": e.x_units_share,
        "Tage mit leerem Regal bei Buchbestand S": e.leer_share,
    }


def verlust_ueber_s(s: Settings, smax: int = 40) -> dict:
    """Entgangene Nachfrage über S: blinde Regel, Inventur (eingestellt) und Orakel (alle exakt)."""
    t = M.tafel(s.mu, s.theta)
    ss = list(range(1, min(smax, len(t.blind)) + 1))
    blind = [t.blind[i - 1].lost_frac for i in ss]
    orakel = [t.orakel[i - 1].lost_frac if i <= len(t.orakel) else math.nan for i in ss]
    inv = [M.auswerten(i, s.mu, s.theta, T=s.t).lost_frac for i in ss]
    return {"S": ss, "blind": blind, "orakel": orakel, "inventur": inv}


def kostenkurve_c(s: Settings, platz: int | None, cs) -> dict:
    """Kosten je Tag über den Zählpreis c: je Regel das beste S (und beste T bzw. k) bei jedem c; Orakel zählt kostenlos."""
    t = M.tafel(s.mu, s.theta)
    out = {"c": list(cs), "blind": [], "inventur": [], "null": [], "orakel": M.bestes_orakel(t, s.h, platz)[0].cost(s.h, 0.0)}
    for c in cs:
        out["blind"].append(M.bestes(t.blind, s.h, c, platz)[0].cost(s.h, c))
        out["inventur"].append(M.beste_inventur(t, s.h, c, platz)[0].cost(s.h, c))
        out["null"].append(M.beste_nullverkaufsregel(t, s.h, c, platz)[0].cost(s.h, c))
    return out


def regel_ueber_c(s: Settings, platz: int | None, c: float) -> str:
    """Billigste der drei einfachen Regeln bei Zählpreis c: 'blind', 'inventur' oder 'null' (Gleichstand: blind vor Inventur vor Nullverkauf)."""
    t = M.tafel(s.mu, s.theta)
    k = {"blind": M.bestes(t.blind, s.h, c, platz)[0].cost(s.h, c), "inventur": M.beste_inventur(t, s.h, c, platz)[0].cost(s.h, c),
         "null": M.beste_nullverkaufsregel(t, s.h, c, platz)[0].cost(s.h, c)}
    best = "blind"
    for a in ("inventur", "null"):
        if k[a] < k[best] - 1e-12:
            best = a
    return best


# ---------------------------------------------------------------- gefrorenes Zufallsraster (120 Instanzen, exakt)

def raster_statistik(raster: dict) -> dict:
    """Zählungen über alle Instanzen des gefrorenen Rasters (Zählpreis und Lagerkosten stehen in der Datei)."""
    zeilen = raster["zeilen"]
    n = len(zeilen)
    kosten = lambda z_, a: z_[a]["cost"]  # noqa: E731
    sieger = {"blind": 0, "inventur": 0, "null": 0}
    null_gewinnt = []
    for z_ in zeilen:
        best = "blind"
        for a in ("inventur", "null"):
            if kosten(z_, a) < kosten(z_, best) - 1e-12:
                best = a
        sieger[best] += 1
        if kosten(z_, "null") < kosten(z_, "inventur") - 1e-12:
            null_gewinnt.append(z_)
    mu_hoch = [z_ for z_ in zeilen if z_["mu"] >= 0.8]
    mu_sehr_hoch = [z_ for z_ in zeilen if z_["mu"] > 1.6]
    blind_verlust = [z_["blind"]["lost_frac"] for z_ in zeilen]
    verhaeltnis = [min(kosten(z_, a) for a in ("blind", "inventur", "null")) / kosten(z_, "orakel") for z_ in zeilen]
    th_hoch = [z_ for z_ in zeilen if z_["theta"] >= 0.02]
    th_niedrig = [z_ for z_ in zeilen if z_["theta"] < 0.01]
    return {
        "n": n, "sieger": sieger, "null_gewinnt": len(null_gewinnt),
        "mu_max_null": max((z_["mu"] for z_ in null_gewinnt), default=None),
        "n_mu_hoch": len(mu_hoch), "null_mu_hoch": sum(1 for z_ in mu_hoch if z_ in null_gewinnt),
        "n_mu_sehr_hoch": len(mu_sehr_hoch), "null_mu_sehr_hoch": sum(1 for z_ in mu_sehr_hoch if z_ in null_gewinnt),
        "blind_ueber_10": sum(1 for v in blind_verlust if v > 0.10), "blind_ueber_20": sum(1 for v in blind_verlust if v > 0.20),
        "blind_ueber_50": sum(1 for v in blind_verlust if v > 0.50), "blind_min": min(blind_verlust), "blind_max": max(blind_verlust),
        "blind_median": float(np.median(blind_verlust)),
        "orakel_billiger": sum(1 for v in verhaeltnis if v > 1.0 + 1e-12), "verhaeltnis_min": min(verhaeltnis), "verhaeltnis_max": max(verhaeltnis),
        "n_th_hoch": len(th_hoch), "t_kurz_th_hoch": sum(1 for z_ in th_hoch if z_["inventur"]["T"] <= 28),
        "n_th_niedrig": len(th_niedrig), "t_lang_th_niedrig": sum(1 for z_ in th_niedrig if z_["inventur"]["T"] >= 91),
        "blind_am_rand": sum(1 for z_ in zeilen if z_["blind"].get("rand")),
        "h": raster["h"], "c": raster["c"],
    }


# ---------------------------------------------------------------- Bayes-Filter gegen die einfachen Regeln

def vergleich_zelle(zelle: dict, h: float, c: float) -> dict:
    """Bayes (gefrorene Simulation) gegen die exakten einfachen Regeln derselben Zelle."""
    t = M.tafel(zelle["mu"], zelle["theta"])
    orakel, _ = M.bestes_orakel(t, h)
    blind, _ = M.bestes(t.blind, h, c)
    iv, _ = M.beste_inventur(t, h, c)
    nu, _ = M.beste_nullverkaufsregel(t, h, c)
    einfach = {"blind": blind.cost(h, c), "inventur": iv.cost(h, c), "null": nu.cost(h, c)}
    best_name = min(einfach, key=einfach.get)
    return {"bayes": zelle["cost"], "se": zelle["se"], "S": zelle["S"], "lost_frac": zelle["lost_frac"], "cnt": zelle["cnt"],
            "inventur": einfach["inventur"], "inv_T": iv.T, "inv_S": iv.S, "inv_lost": iv.lost_frac, "inv_cnt": iv.cnt,
            "null": einfach["null"], "blind": einfach["blind"], "orakel": orakel.cost(h, 0.0), "orakel_lost": orakel.lost_frac,
            "beste_einfache": best_name, "vs_inventur": relativ(zelle["cost"], einfach["inventur"]), "vs_null": relativ(zelle["cost"], einfach["null"]),
            "vs_beste": relativ(zelle["cost"], einfach[best_name]), "vs_orakel": relativ(zelle["cost"], orakel.cost(h, 0.0)),
            "urteil": urteil_gegen(zelle["cost"], zelle["se"], einfach[best_name])}


def urteil_gegen(kosten: float, se: float, referenz: float) -> str:
    """'billiger', 'teurer' oder 'gleich' (Unterschied höchstens zwei Standardfehler); die Referenz ist exakt."""
    if kosten < referenz - 2.0 * se:
        return "billiger"
    if kosten > referenz + 2.0 * se:
        return "teurer"
    return "gleich"


def bayes_uebersicht(daten: dict) -> dict:
    """Zählungen über alle gefrorenen Zellen: wie oft ist der Filter billiger als die billigste einfache Regel?"""
    h, c = daten["h"], daten["c"]
    zeilen = [vergleich_zelle(zl, h, c) | {"mu": zl["mu"], "theta": zl["theta"]} for zl in daten["zellen"]]
    return {
        "n": len(zeilen), "billiger": sum(1 for r in zeilen if r["urteil"] == "billiger"), "gleich": sum(1 for r in zeilen if r["urteil"] == "gleich"),
        "teurer": sum(1 for r in zeilen if r["urteil"] == "teurer"),
        "vs_inventur_min": min(r["vs_inventur"] for r in zeilen), "vs_inventur_max": max(r["vs_inventur"] for r in zeilen),
        "vs_beste_min": min(r["vs_beste"] for r in zeilen), "vs_beste_max": max(r["vs_beste"] for r in zeilen),
        "vs_orakel_min": min(r["vs_orakel"] for r in zeilen), "vs_orakel_max": max(r["vs_orakel"] for r in zeilen),
        "se_max": max(r["se"] for r in zeilen), "zeilen": zeilen,
    }


def bayes_zweiter_seed(daten: dict) -> dict:
    """Die 18 Zellen mit dem zweiten Zufalls-Seed (Abstimmen und Messen neu): bleibt die Ordnung? Gezählt wird gegen die billigste einfache Regel (exakt)."""
    zweite = bayes_uebersicht({**daten, "zellen": daten["zellen_seed2"]})
    erste = bayes_uebersicht(daten)
    s_gleich = sum(1 for a, b in zip(erste["zeilen"], zweite["zeilen"]) if a["S"] == b["S"])
    abstaende = [abs(a["bayes"] - b["bayes"]) / math.hypot(a["se"], b["se"]) for a, b in zip(erste["zeilen"], zweite["zeilen"])]
    return {"seed": daten["seed2"], "n": zweite["n"], "billiger": zweite["billiger"], "gleich": zweite["gleich"], "teurer": zweite["teurer"], "s_gleich": s_gleich,
            "abstand_max": max(abstaende), "vs_beste_min": zweite["vs_beste_min"], "vs_beste_max": zweite["vs_beste_max"]}


def falsch_uebersicht(daten: dict) -> dict:
    """Kosten des Filters mit falscher Annahme gegen den mit richtiger (gleiche Zelle), und gegen die beste Inventur."""
    h, c = daten["h"], daten["c"]
    zeilen = []
    besser = teurer_als_inventur = 0
    spanne_theta = []
    spanne_mu = []
    for zl in daten["falsch"]:
        t = M.tafel(zl["mu"], zl["theta"])
        iv, _ = M.beste_inventur(t, h, c)
        r = zl["richtig"]
        eintrag = {"mu": zl["mu"], "theta": zl["theta"], "richtig": r["cost"], "inventur": iv.cost(h, c), "theta_hat": {}, "mu_hat": {}}
        for art in ("theta_hat", "mu_hat"):
            for f, v in zl[art].items():
                rel = relativ(v["cost"], r["cost"])
                abstand = math.hypot(v["se"], r["se"])
                eintrag[art][f] = {"cost": v["cost"], "rel": rel, "gegen_inventur": relativ(v["cost"], iv.cost(h, c)), "se": v["se"],
                                   "besser": v["cost"] < r["cost"] - 2.0 * abstand}
                if eintrag[art][f]["besser"]:
                    besser += 1
                if v["cost"] > iv.cost(h, c) + 2.0 * v["se"]:
                    teurer_als_inventur += 1
                (spanne_theta if art == "theta_hat" else spanne_mu).append(rel)
        zeilen.append(eintrag)
    return {"zeilen": zeilen, "n_varianten": sum(len(e["theta_hat"]) + len(e["mu_hat"]) for e in zeilen), "besser": besser,
            "teurer_als_inventur": teurer_als_inventur, "theta_min": min(spanne_theta), "theta_max": max(spanne_theta), "mu_min": min(spanne_mu),
            "mu_max": max(spanne_mu)}


def hybrid_uebersicht(daten: dict) -> dict:
    """Zählung bei Verdacht gegen den Filter ohne Zählung: je Zelle das beste geprüfte τ; billiger/gleich/teurer nur außerhalb von zwei Standardfehlern."""
    zeilen = []
    zaehler = {"billiger": 0, "gleich": 0, "teurer": 0}
    rand = 0
    tau_max = max(C.HYBRID_TAUS)
    for zl in daten["hybrid"]:
        o = zl["ohne"]
        besttau, bestz = None, None
        for tau, v in zl["tau"].items():
            if bestz is None or v["cost"] < bestz["cost"]:
                besttau, bestz = tau, v
        abstand = math.hypot(bestz["se"], o["se"])
        if bestz["cost"] < o["cost"] - 2.0 * abstand:
            urteil = "billiger"
        elif bestz["cost"] > o["cost"] + 2.0 * abstand:
            urteil = "teurer"
        else:
            urteil = "gleich"
        zaehler[urteil] += 1
        rand += float(besttau) >= tau_max
        zeilen.append({"mu": zl["mu"], "theta": zl["theta"], "ohne": o["cost"], "ohne_cnt": o["cnt"], "tau": float(besttau), "mit": bestz["cost"],
                       "mit_cnt": bestz["cnt"], "rel": relativ(bestz["cost"], o["cost"]), "urteil": urteil})
    return {"zeilen": zeilen, "n": len(zeilen), **zaehler, "tau_am_rand": rand, "tau_max": tau_max,
            "rel_min": min(r["rel"] for r in zeilen), "rel_max": max(r["rel"] for r in zeilen)}


def kappung_uebersicht(daten: dict) -> dict:
    zeilen = []
    for zl in daten["kappung"]:
        p = zl["p_filter"]
        zeilen.append({"mu": zl["mu"], "theta": zl["theta"], "p": p["cost"], "p_lost": p["lost_frac"],
                       "x": {int(xm): {"cost": v["cost"], "lost": v["lost_frac"], "S": v["S"], "rel": relativ(v["cost"], p["cost"])} for xm, v in zl["x_filter"].items()}})
    return {"zeilen": zeilen}


# ---------------------------------------------------------------- Live-Simulation des Filters

def bayes_live(s: Settings, S: int, n: int = C.N_LIVE, **kw) -> dict:
    """Bayes-Filter bei Auffüllstand S, n Artikel, Zufalls-Seed der Einstellung (eigener Strom): Kosten, Verlust, Zählungen mit Standardfehlern."""
    lauf = simulate(S, s.mu, s.theta, n, Strom(strom_seed(s.seed, 3)), "bayes", **kw)
    km, ks = lauf.kosten(s.h, s.c)
    vm, vs = lauf.verlust()
    return {"S": S, "cost": km, "se": ks, "lost_frac": vm, "lost_se": vs, "cnt": lauf.zaehlungen(), "n": n, "max_p": lauf.max_p, "clip": lauf.clip_masse}


def einzelpfad(s: Settings, S: int, politik: str, tage: int = C.TAGE_PFAD):
    """Verlauf eines Artikels (Regal P, Buch B, Nachfrage, Verkauf, Schwund, Zählung) über `tage` Tage."""
    lauf = simulate(S, s.mu, s.theta, 1, Strom(strom_seed(s.seed, 4)), politik, T=s.t if politik == "periodisch" else None,
                    k=s.k if politik == "null" else None, horizon=tage, spur=True)
    return lauf.verlauf


def gegenprobe(s: Settings, S: int, politik: str, n: int = C.N_GEGENPROBE) -> dict:
    """Simulation einer einfachen Regel gegen die exakte Kette (gleiche Regel, gleiches S): Mittel, Standardfehler, exakter Wert, z-Wert der Kosten."""
    lauf = simulate(S, s.mu, s.theta, n, Strom(strom_seed(s.seed, 5)), politik, T=s.t if politik == "periodisch" else None,
                    k=s.k if politik == "null" else None)
    ex = M.auswerten(S, s.mu, s.theta, T=s.t if politik == "periodisch" else None, k=s.k if politik == "null" else None)
    km, ks = lauf.kosten(s.h, s.c)
    exakt = ex.cost(s.h, s.c)
    return {"sim": km, "se": ks, "exakt": exakt, "z": (km - exakt) / ks if ks > 0 else 0.0, "verlust_sim": lauf.verlust()[0], "verlust_exakt": ex.lost_frac, "n": n}


# ---------------------------------------------------------------- Verdikte

def verdict_kosten(mu: float, theta: float, s: int, lost_orakel: float, lost_s: float, best_s: int, lost_best: float, aufschlag: float) -> tuple[str, str]:
    """Kernfrage 1: Was kostet der falsche Buchbestand? Anteile in 0..1; aufschlag = Kosten der abgestimmten blinden Regel gegen das Orakel (relativ)."""
    voraus = "Voraussetzungen: erfundene Rate, nur Schwund, Poisson-Nachfrage, Lieferzeit 0."
    if lost_best >= 0.10:
        return "warning", (f"Ohne Zählung zwischen den Jahresinventuren gehen bei μ = {z(mu)} und {prozent(theta)} % Schwund je Stück und Tag "
                           f"**{prozent(lost_s)} %** der Nachfrage verloren (Auffüllstand S = {s}); das Orakel, das täglich kostenlos zählt, verliert {prozent(lost_orakel)} %. "
                           f"Auch mit dem auf die Kosten abgestimmten S = {best_s} bleiben **{prozent(lost_best)} %** verloren (Kosten {prozent(aufschlag, 0)} % über dem Orakel). {voraus}")
    return "info", (f"Hier schadet der falsche Bestand wenig: Mit dem abgestimmten S = {best_s} verliert die Regel ohne Zählung {prozent(lost_best)} % der Nachfrage "
                    f"(Orakel: {prozent(lost_orakel)} %), die Kosten liegen {prozent(aufschlag, 0)} % über denen des Orakels. {voraus}")


def verdict_zaehlpreis(c_umkehr: float | None, c: float, c_max: float = 1000.0) -> tuple[str, str]:
    """Kernfrage 3: Wann lohnt Zählen gar nicht? c_umkehr: Zählpreis, ab dem die blinde Regel billiger ist als die beste Inventur (None: kein Umkehrpunkt)."""
    if c_umkehr is None:
        return "info", (f"Bei diesen Werten gibt es bis zu einem Zählpreis von {z(c_max, 0)} entgangenen Verkäufen keinen Umkehrpunkt: entweder ist die beste Inventur "
                        "immer billiger als die blinde Regel, oder sie ist schon ohne Zählkosten nicht billiger.")
    if c < c_umkehr:
        lage = f"Der eingestellte Zählpreis {z(c)} liegt darunter: Zählen lohnt sich."
    else:
        lage = f"Der eingestellte Zählpreis {z(c)} liegt darüber: die beste Inventur ist hier nicht mehr billiger als die Jahresinventur allein (die Regel „k Tage ohne Verkauf“ kann noch billiger sein, siehe Kurven)."
    return "info", (f"Die beste Inventur ist bis zu einem Zählpreis von etwa **{z(c_umkehr)} entgangenen Verkäufen je Zählung** billiger als die blinde Regel; "
                    f"darüber ist die blinde Regel billiger. {lage}")


def verdict_platz(platz: int, bester_s_ohne_grenze: int, lost_blind: float, lost_inventur: float, lost_orakel: float) -> tuple[str, str]:
    """Regalplatz: wenn S begrenzt ist, kann Überbestellen den Verlust nicht mehr dämpfen."""
    if platz >= bester_s_ohne_grenze:
        return "info", (f"Der Regalplatz von {platz} Stück begrenzt die Regeln hier nicht: Das beste S der blinden Regel ohne Grenze ist {bester_s_ohne_grenze}.")
    return "warning", (f"Ist der Regalplatz auf {platz} Stück begrenzt (die blinde Regel wollte S = {bester_s_ohne_grenze}), verliert die Regel ohne Zählung "
                       f"**{prozent(lost_blind)} %** der Nachfrage, die beste Inventur {prozent(lost_inventur)} %, das Orakel {prozent(lost_orakel)} %. "
                       "Überbestellen kann den Verlust dann nicht mehr dämpfen.")


def verdict_zaehlen(stat: dict, billigste: str, mu: float, regel_k_fehlalarm: float | None, k: int) -> tuple[str, str]:
    """Kernfrage 2: Inventur oder „k Tage ohne Verkauf“? stat aus `raster_statistik`; billigste = billigste einfache Regel in der aktuellen Einstellung."""
    namen = {"blind_best": "die Jahresinventur allein", "inventur_best": "die Inventur in festem Abstand", "null_best": "die Regel „k Tage ohne Verkauf“"}
    n, nm = stat["n"], stat["null_gewinnt"]
    mu_max = "-" if stat["mu_max_null"] is None else z(stat["mu_max_null"], 2)
    satz = (f"Im gefrorenen Zufallsraster ({n} Instanzen, μ 0,3 bis 3, Schwund 0,3 bis 6 % je Stück und Tag, Zählpreis {z(stat['c'], 0)}, Lagerkosten {z(stat['h'], 2)}) ist die Regel "
            f"„k Tage ohne Verkauf“ in **{nm} von {n}** Instanzen billiger als die beste Inventur; das größte μ dieser Instanzen ist {mu_max}. "
            f"Bei μ ≥ 0,8 gewinnt sie in {stat['null_mu_hoch']} von {stat['n_mu_hoch']} Instanzen, bei μ > 1,6 in {stat['null_mu_sehr_hoch']} von {stat['n_mu_sehr_hoch']}. "
            f"In der eingestellten Zelle (μ = {z(mu)}) ist {namen[billigste]} die billigste abgestimmte Regel.")
    if regel_k_fehlalarm is not None:
        satz += f" Bei k = {k} sind {prozent(regel_k_fehlalarm, 0)} % der Zählungen der Regel ohne Befund (nichts fehlte)."
    return "info", satz


def verdict_bayes(mu: float, theta: float, row: dict | None) -> tuple[str, str]:
    """Kernfrage 4: Schätzt der Filter den Bestand aus den Verkäufen? row aus `vergleich_zelle` (gefrorene Zelle) oder None, wenn die Zelle nicht im Raster liegt."""
    voraus = "Voraussetzungen: Der Filter kennt Rate und Nachfrage, die Inventur braucht beides nicht; erfundene Raten, ein Artikel, Lieferzeit 0."
    if row is None:
        return "info", (f"Für μ = {z(mu)} und θ = {prozent(theta)} % liegt keine gefrorene Zelle vor; die Tabelle zeigt die 18 gemessenen Zellen. {voraus}")
    d = prozent(abs(row["vs_beste"]))
    if row["urteil"] == "billiger":
        art, kopf = "success", f"Der Bayes-Filter kostet {z(row['bayes'], 4)} je Tag, die billigste einfache Regel {z(row[row['beste_einfache']], 4)}: **{d} % weniger**"
    elif row["urteil"] == "teurer":
        art, kopf = "warning", f"Der Bayes-Filter kostet {z(row['bayes'], 4)} je Tag, die billigste einfache Regel {z(row[row['beste_einfache']], 4)}: **{d} % mehr**"
    else:
        art, kopf = "info", (f"Der Bayes-Filter kostet {z(row['bayes'], 4)} je Tag, die billigste einfache Regel {z(row[row['beste_einfache']], 4)}: kein Unterschied außerhalb "
                             "der Streuung (zwei Standardfehler)")
    return art, f"{kopf} (Standardfehler {z(row['se'], 4)}; Orakel {z(row['orakel'], 4)}). {voraus}"


def verdict_bayes_gesamt(u: dict) -> tuple[str, str]:
    """Zusammenfassung über alle gefrorenen Zellen."""
    if u["vs_inventur_max"] < 0.0:
        gegen = f"gegen die beste Inventur liegt er {prozent(-u['vs_inventur_max'])} bis {prozent(-u['vs_inventur_min'])} % darunter"
    else:
        gegen = f"gegen die beste Inventur liegt er zwischen {vorzeichen(u['vs_inventur_min'])} % und {vorzeichen(u['vs_inventur_max'])} %"
    return "info", (f"In {u['billiger']} von {u['n']} gemessenen Zellen ist der Filter billiger als die billigste einfache Regel (außerhalb von zwei Standardfehlern), "
                    f"in {u['gleich']} gleich, in {u['teurer']} teurer; {gegen}. "
                    "Der Filter braucht Annahmen über Rate und μ; wie weit sie falsch sein dürfen, zeigt der Abschnitt „Wie falsch darf die Annahme sein?“.")


def verdict_falsch(u: dict) -> tuple[str, str]:
    return "info", (f"Mit falsch angenommener Rate (Faktor 0,25 bis 4) kostet der Filter {vorzeichen(u['theta_min'])} % bis {vorzeichen(u['theta_max'])} % gegenüber der richtigen Annahme, "
                    f"mit falsch angenommenem μ (Faktor 0,7 und 1,4) {vorzeichen(u['mu_min'])} % bis {vorzeichen(u['mu_max'])} %; in {u['besser']} von {u['n_varianten']} Varianten "
                    f"ist er außerhalb der Streuung billiger als mit der richtigen Annahme. Gegen die beste Inventur ist er in {u['teurer_als_inventur']} von {u['n_varianten']} Varianten teurer.")


def verdict_hybrid(u: dict) -> tuple[str, str]:
    return "info", (f"Zählt der Filter zusätzlich, sobald der geschätzte Fehlbestand einen Schwellenwert τ erreicht, ist das in {u['billiger']} von {u['n']} Zellen billiger als der Filter "
                    f"ohne Zählung, in {u['gleich']} gleich, in {u['teurer']} teurer (bestes geprüftes τ, außerhalb von zwei Standardfehlern); der Unterschied liegt zwischen "
                    f"{vorzeichen(u['rel_min'])} % und {vorzeichen(u['rel_max'])} %. In {u['tau_am_rand']} von {u['n']} Zellen war das größte geprüfte τ ({z(u['tau_max'], 0)}) das beste: "
                    "je seltener er zählt, desto besser.")


def verdict_kappung(zeile_: dict, xmax: int) -> tuple[str, str]:
    x = zeile_["x"][xmax]
    return "warning", (f"Fasst der Filter alle Fehlbestände ab {xmax} Stück zusammen, kostet er bei μ = {z(zeile_['mu'])} und θ = {prozent(zeile_['theta'])} % {z(x['cost'], 4)} je Tag "
                       f"statt {z(zeile_['p'], 4)} ohne Deckel ({prozent(x['rel'], 0)} % mehr) und verliert {prozent(x['lost'])} % statt {prozent(zeile_['p_lost'])} % der Nachfrage.")
