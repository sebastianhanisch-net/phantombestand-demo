"""Auswertungsfunktionen und Simulation: Randfälle, Invarianten des Einzelpfads, Eigenschaften der Kennzahlen."""

import numpy as np
import pytest

import phb_bayes as B
import phb_constants as C
import phb_evaluation as ev
import phb_model as M
from phb_zufall import Strom, strom_seed

STD = ev.Settings()


# ---------------------------------------------------------------- Regeln und Kennzahlen

def test_regeln_liefert_sieben_zeilen_in_fester_reihenfolge():
    zl = ev.regeln(STD)
    assert [z.art for z in zl] == ["orakel", "blind", "blind_best", "inventur", "inventur_best", "null", "null_best"]
    assert all(z.kosten > 0 for z in zl)


def test_regalplatz_begrenzt_das_gewaehlte_s_und_das_eingestellte_s():
    zl = ev.regeln(ev.Settings(s=10), platz=4)
    assert all(z.e.S <= 4 for z in zl)
    assert ev.zeile(zl, "blind").e.S == 4                  # das eingestellte S wird auf den Platz begrenzt


def test_abgestimmte_regel_ist_nie_teurer_als_die_eingestellte_fassung():
    for s in (STD, ev.Settings(mu=0.5, theta=0.01), ev.Settings(mu=2.0, theta=0.05, t=14, k=2)):
        zl = ev.regeln(s)
        assert ev.zeile(zl, "blind_best").kosten <= ev.zeile(zl, "blind").kosten + 1e-12
        assert ev.zeile(zl, "inventur_best").kosten <= ev.zeile(zl, "inventur").kosten + 1e-12 or s.t not in M.TS
        assert ev.zeile(zl, "null_best").kosten <= ev.zeile(zl, "null").kosten + 1e-12 or s.k not in M.KS


def test_billigste_einfache_regel_und_gleichstand():
    zl = ev.regeln(STD)
    assert ev.billigste_einfache_regel(zl) == "inventur_best"
    gleich = [ev.Zeile(z.name, z.art, z.e, 0.5, z.rand) if z.art in ("blind_best", "inventur_best", "null_best") else z for z in zl]
    assert ev.billigste_einfache_regel(gleich) == "blind_best"          # Gleichstand: die frühere Regel


def test_fuenf_masse_ordnung_und_bereich():
    for s in (STD, ev.Settings(theta=0.001), ev.Settings(mu=3.0, theta=0.06)):
        zl = ev.regeln(s)
        m = list(ev.fuenf_masse(ev.zeile(zl, "blind_best").e, ev.zeile(zl, "orakel").e).values())
        assert all(-1e-9 <= v <= 1.0 + 1e-9 for v in m)
        leer, units, tage = m[5], m[4], m[3]
        assert leer <= units + 1e-12 <= tage + 1e-12


def test_verlust_ueber_s_blind_faellt_mit_s_und_inventur_liegt_darunter():
    d = ev.verlust_ueber_s(STD)
    assert d["S"][0] == 1 and len(d["S"]) == len(d["blind"]) == len(d["inventur"]) == len(d["orakel"])
    assert all(a >= b - 1e-12 for a, b in zip(d["blind"], d["blind"][1:]))
    assert all(i <= b + 1e-12 for i, b in zip(d["inventur"], d["blind"]))
    assert np.isnan(d["orakel"][-1]) or d["orakel"][-1] <= d["inventur"][-1] + 1e-12


def test_kostenkurve_blind_waechst_mit_dem_zaehlpreis_nur_ueber_die_jahresinventur():
    cs = (0.1, 1.0, 10.0, 100.0, 300.0)
    k = ev.kostenkurve_c(STD, None, cs)
    assert all(a <= b + 1e-12 for a, b in zip(k["blind"], k["blind"][1:]))
    assert all(a <= b + 1e-12 for a, b in zip(k["inventur"], k["inventur"][1:]))
    assert k["blind"][-1] - k["blind"][0] == pytest.approx((300.0 - 0.1) / 364 * 1.0, rel=1e-6)      # nur die eine Jahresinventur ändert sich


def test_regel_ueber_c_gleichstand_blind_vor_inventur_vor_null():
    assert ev.regel_ueber_c(ev.Settings(theta=0.001), None, 0.1) in ("blind", "inventur", "null")
    assert ev.regel_ueber_c(ev.Settings(theta=0.001), None, 1000.0) == "blind"


# ---------------------------------------------------------------- Simulation und Einzelpfad

@pytest.mark.parametrize("politik", ["blind", "periodisch", "null", "bayes"])
def test_einzelpfad_invarianten(politik):
    s = ev.Settings(mu=1.5, theta=0.05, t=7, k=2)
    zeilen = ev.einzelpfad(s, 4, politik, tage=80)
    assert len(zeilen) == 80
    for r in zeilen:
        assert 0 <= r["P"] <= r["B"]                           # Buchbestand nie unter dem Regal (nur negative Fehler)
        assert r["y"] == min(r["D"], r["P"])
        assert 0 <= r["sh"] <= r["P"] - r["y"]
    if politik == "periodisch":
        assert [r["t"] for r in zeilen if r["count"]] == list(range(7, 80, 7))
    if politik == "blind":
        assert not any(r["count"] for r in zeilen)


def test_nullverkaufsregel_zaehlt_nach_k_nulltagen_in_folge():
    zeilen = ev.einzelpfad(ev.Settings(mu=0.5, theta=0.05, k=3), 3, "null", tage=120)
    z = 0
    for r in zeilen[:-1]:
        z = z + 1 if r["y"] == 0 else 0
        assert r["count"] == (z >= 3)
        if r["count"]:
            z = 0


def test_simulation_reproduzierbar_und_seed_abhaengig():
    a = B.simulate(3, 1.0, 0.02, 200, Strom(strom_seed(5, 1)), "blind")
    b = B.simulate(3, 1.0, 0.02, 200, Strom(strom_seed(5, 1)), "blind")
    c = B.simulate(3, 1.0, 0.02, 200, Strom(strom_seed(6, 1)), "blind")
    assert np.array_equal(a.lost, b.lost) and not np.array_equal(a.lost, c.lost)
    assert a.n == 200 and a.cnt.min() == 1.0 and a.cnt_rule.max() == 0.0


def test_unbekannte_politik_wird_abgelehnt():
    with pytest.raises(ValueError):
        B.simulate(3, 1.0, 0.02, 10, Strom(1), "zufall")


def test_gemeinsamer_zufall_gleiche_nachfrage_in_jeder_regel():
    """Je Tag erst N Nachfragen, dann N Schwundwürfe: die Nachfrage jedes Artikels ist in allen Regeln dieselbe Folge, auch wenn die Regeln verschieden handeln."""
    folgen = []
    for politik, kw in (("blind", {}), ("periodisch", {"T": 3}), ("null", {"k": 2}), ("bayes", {})):
        lauf = B.simulate(3, 1.0, 0.05, 20, Strom(strom_seed(8, 1)), politik, horizon=40, spur=True, **kw)
        folgen.append([r["D"] for r in lauf.verlauf])
    assert all(f == folgen[0] for f in folgen)


def test_bayes_live_und_gegenprobe_nennen_ihre_groessen():
    live = ev.bayes_live(STD, 3, n=300)
    assert live["n"] == 300 and live["S"] == 3 and live["se"] > 0 and live["clip"] < 1e-6 and live["cnt"] == pytest.approx(1.0)
    g = ev.gegenprobe(STD, 3, "periodisch", n=3000)
    assert abs(g["z"]) < 4.0 and g["n"] == 3000 and g["exakt"] == pytest.approx(M.auswerten(3, 1.0, 0.02, T=28).cost(0.05, 1.0))


def test_bayes_mit_zaehlung_bei_verdacht_zaehlt_mehr_als_einmal():
    lauf = B.simulate(3, 1.0, 0.05, 300, Strom(strom_seed(9, 1)), "bayes", tau=2.0)
    assert lauf.cnt.mean() > 5.0 and np.all(lauf.cnt >= 1.0)
    assert lauf.cnt_rule.mean() == pytest.approx(lauf.cnt.mean() - 1.0)


def test_filter_mit_falscher_annahme_bleibt_gueltig():
    lauf = B.simulate(3, 1.0, 0.02, 200, Strom(strom_seed(9, 2)), "bayes", theta_hat=0.1, mu_hat=1.5)
    assert np.all(np.isfinite(lauf.lost)) and lauf.clip_masse < 1e-3


def test_konstanten_stimmen_mit_den_tabellen_ueberein():
    assert len(C.ZELLEN_MU) * len(C.ZELLEN_THETA) == 18
    assert len(C.FALSCH_ZELLEN) * (len(C.FALSCH_FAKTOREN_THETA) + len(C.FALSCH_FAKTOREN_MU)) == 24
    assert len(C.HYBRID_ZELLEN) == 7 and C.HORIZONT == M.H == 364
