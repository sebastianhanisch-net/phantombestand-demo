"""Erzeugt und prüft die gefrorenen Messdateien `phb_tab_regeln.json` (exakt) und `phb_tab_bayes.json` (Simulation).

    python tools/phb_make_tabellen.py regeln           # Zufallsraster neu rechnen und schreiben (rund eine Minute)
    python tools/phb_make_tabellen.py bayes            # Bayes-Zellen, falsche Annahmen, Zählung bei Verdacht, Kappung (einige Minuten)
    python tools/phb_make_tabellen.py bayes2           # nur die 18 Zellen mit dem zweiten Zufalls-Seed (444) rechnen und in die Bayes-Datei eintragen
    python tools/phb_make_tabellen.py --check regeln   # nachrechnen und mit der Datei vergleichen (kein Schreiben)
    python tools/phb_make_tabellen.py --check bayes    # alle Bayes-Zellen nachrechnen (Kappung nur xmax = 14)

Einstellung wie überall: OMP_NUM_THREADS=1, ein Rechenkern."""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import phb_constants as C  # noqa: E402
import phb_frozen as F  # noqa: E402


def _vergleich(a, b, pfad="", tol=1e-9, bad=None):
    """Rekursiver Vergleich zweier JSON-Bäume; Zahlen mit relativer Toleranz."""
    bad = [] if bad is None else bad
    if isinstance(a, dict):
        for k in a:
            if k not in b:
                bad.append(f"{pfad}/{k} fehlt")
            else:
                _vergleich(a[k], b[k], f"{pfad}/{k}", tol, bad)
    elif isinstance(a, list):
        if len(a) != len(b):
            bad.append(f"{pfad}: Länge {len(a)} gegen {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                _vergleich(x, y, f"{pfad}[{i}]", tol, bad)
    elif isinstance(a, bool) or isinstance(a, str) or a is None:
        if a != b:
            bad.append(f"{pfad}: {a!r} gegen {b!r}")
    else:
        if abs(a - b) > tol * max(1.0, abs(a), abs(b)):
            bad.append(f"{pfad}: {a} gegen {b}")
    return bad


def main(argv):
    check = "--check" in argv
    ziele = [a for a in argv if not a.startswith("--")]
    if not ziele:
        print(__doc__)
        return 2
    t0 = time.time()
    for ziel in ziele:
        if ziel == "regeln":
            neu = F.raster_rechnen()
            if check:
                bad = _vergleich(F.laden_raster(), neu)
                print(f"regeln: {len(bad)} Abweichungen", *bad[:10], sep="\n  ")
                return 1 if bad else 0
            F.schreiben(F.DATEI_RASTER, neu)
            print(f"regeln geschrieben: {len(neu['zeilen'])} Instanzen [{time.time() - t0:.0f} s]")
        elif ziel == "bayes":
            if check:
                alt = F.laden_bayes()
                bad = _vergleich(alt["zellen"], F.bayes_zellen(), "zellen", tol=1e-9)
                print(f"bayes (Zellen): {len(bad)} Abweichungen", *bad[:10], sep="\n  ")
                return 1 if bad else 0
            neu = F.bayes_alles()
            F.schreiben(F.DATEI_BAYES, neu)
            print(f"bayes geschrieben: {len(neu['zellen'])} Zellen [{time.time() - t0:.0f} s]")
        elif ziel == "bayes2":
            daten = F.laden_bayes()
            daten["seed2"] = C.SEED_BAYES_2
            daten["zellen_seed2"] = F.bayes_zellen(C.SEED_BAYES_2)
            F.schreiben(F.DATEI_BAYES, daten)
            print(f"bayes2 geschrieben: {len(daten['zellen_seed2'])} Zellen [{time.time() - t0:.0f} s]")
        else:
            print(f"unbekanntes Ziel {ziel!r}; Konstanten siehe {C.__name__}")
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
