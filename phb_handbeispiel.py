"""Das Handbeispiel (drei Tage, ganze Zahlen): Regal, Buchbestand und Phantombestand mit und ohne Zählung.

Reine Ganzzahlrechnung ohne Zufall und ohne die exakte Kette: Nachfrage und Schwund sind vorgegeben. Die App zeigt die Tabelle, die Tests prüfen jede Zeile von Hand."""

from __future__ import annotations

S_BEISPIEL = 3
NACHFRAGE_BEISPIEL = (1, 3, 2)
SCHWUND_BEISPIEL = (1, 0, 0)       # am Tag 1 verschwindet ein Stück
P_VERLUST, H_LAGER = 1.0, 0.05


def verlauf(S: int, nachfragen, schwund, zaehl_tage) -> dict:
    """Je Tag: Verkauf, Schwund (unbemerkt), Zählung (Buch := Regal) am Ende der Tage in `zaehl_tage`, danach Auffüllen auf S nach Buchbestand.

    Zeilen: (Tag, Nachfrage, Verkauf, Regal nach dem Auffüllen, Buch nach dem Auffüllen, Phantombestand)."""
    regal, buch = S, S
    verkauft = verloren = bestand_nach_schwund = 0
    zeilen = []
    for t, (d, sh) in enumerate(zip(nachfragen, schwund), start=1):
        y = min(d, regal)
        verkauft += y
        verloren += d - y
        regal -= y
        buch -= y
        regal -= sh
        bestand_nach_schwund += regal
        if t in zaehl_tage:
            buch = regal
        bestellt = max(S - buch, 0)
        regal += bestellt
        buch += bestellt
        zeilen.append((t, d, y, regal, buch, buch - regal))
    return {"verkauft": verkauft, "verloren": verloren, "halten": bestand_nach_schwund, "zeilen": zeilen}


def kosten(v: dict, zaehlungen: int, c: float, p: float = P_VERLUST, h: float = H_LAGER) -> float:
    """Kosten über die drei Tage (ohne Jahresinventur): p · verloren + h · Bestand nach Schwund + c · Zählungen."""
    return p * v["verloren"] + h * v["halten"] + c * zaehlungen


def beispiel() -> dict:
    return {
        "ohne": verlauf(S_BEISPIEL, NACHFRAGE_BEISPIEL, SCHWUND_BEISPIEL, set()),
        "mit": verlauf(S_BEISPIEL, NACHFRAGE_BEISPIEL, SCHWUND_BEISPIEL, {1}),
    }
