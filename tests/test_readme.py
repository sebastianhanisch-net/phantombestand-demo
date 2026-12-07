"""README: Aufbau, Testverweise, Dateistruktur und derselbe Grenzen-Text wie in der App (zwei Fassungen werden verglichen, nicht von Hand synchron gehalten)."""

import re
from pathlib import Path

import phb_texts as T

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
ABSCHNITTE = ["Warum dieses Problem", "Befunde und Korrekturen", "Modell", "Methodik", "Befunde (gemessen, keine Behauptungen)", "Ehrliche Grenzen", "Verifikation", "Tests",
              "Dateistruktur", "Bewusst nicht umgesetzt", "Quellen", "Lokal ausführen", "Tests ausführen"]


def _glatt(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def test_readme_hat_alle_abschnitte_in_dieser_reihenfolge():
    titel = re.findall(r"^## (.+)$", README, flags=re.M)
    positionen = [titel.index(a) for a in ABSCHNITTE]
    assert positionen == sorted(positionen)


def test_readme_ohne_platzhalter():
    for wort in ("TODO", "__TESTS__", "geplant", "Saatwert", "or True"):
        assert wort not in README, wort


def test_readme_beginnt_mit_titel_und_live_link_und_endet_mit_dem_footer():
    zeilen = README.splitlines()
    assert zeilen[0].startswith("# Phantombestand") and zeilen[2].startswith("**[→ Demo live ausprobieren](https://sebastianhanisch-phantombestand-demo.streamlit.app/)**")
    assert "Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden" in README


def test_grenzen_der_app_stehen_wortgleich_in_der_readme():
    abschnitt = README.split("## Ehrliche Grenzen", 1)[1].split("\n## ", 1)[0]
    glatt = _glatt(abschnitt)
    punkte = [p for p in re.split(r"(?m)^\* ", T.GRENZEN) if p.strip()]
    assert len(punkte) >= 8
    for p in punkte:
        assert _glatt(p) in glatt, p[:60]


def test_jeder_testverweis_der_readme_gibt_es():
    namen = set()
    for datei in (ROOT / "tests").glob("test_*.py"):
        namen |= set(re.findall(r"^def (test_\w+)\(", datei.read_text(encoding="utf-8"), flags=re.M))
    verwiesen = set(re.findall(r"`(?:test_\w+\.py::)?(test_\w+)`", README))
    assert len(verwiesen) >= 25
    assert not verwiesen - namen, sorted(verwiesen - namen)


def test_jede_testdatei_und_jedes_modul_steht_in_der_dateistruktur():
    ignoriert = {".git", "__pycache__", ".ruff_cache", ".pytest_cache", "venv", ".venv"}
    tabelle = README.split("## Dateistruktur", 1)[1].split("\n## ", 1)[0]
    fehlend = []
    for p in sorted(ROOT.iterdir()):
        if p.name in ignoriert:
            continue
        if f"`{p.name}`" not in tabelle and f"`{p.name}/" not in tabelle:
            fehlend.append(p.name)
    assert not fehlend, fehlend
    assert "`.github/workflows/tests.yml`" in tabelle and "`tools/phb_make_tabellen.py`" in tabelle


def test_korrigierte_aussagen_der_aussagenpruefung_stehen_in_readme_und_app():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "verrät nichts über den Bestand" not in README and "sagt nichts über den Bestand" not in T.SCHAETZEN_TEXT
    assert "ändert sich die Verteilung nicht, an Ausverkaufstagen" not in app and "unterscheidet die Bestände über dem Verkauf nicht voneinander" in app
    assert "Fünf Maße" not in app and "Sechs Maße" in app and "(sechs Maße)" in README
    assert "liegt fast immer nahe 100 %" not in app
    assert "Überbestellen kann mehr bringen als gezeigt" in app and "Überbestellen kann mehr bringen als gezeigt" in README
    assert "Ab welchem Zählpreis ist die blinde Regel besser als die beste Inventur?" in README and "Ab welchem Zählpreis lohnt Zählen nicht" not in README


def test_quellen_mit_lesestufe():
    quellen = README.split("## Quellen", 1)[1].split("\n## ", 1)[0]
    assert "Volltext" in quellen and quellen.count("Abstract") >= 3
    assert "39,4 %" in README and "11 Läden" in README
    for verboten in ("65 %", "41 %", "+11 %"):
        assert verboten not in README, verboten


def test_lagerkostenbasis_ist_als_festlegung_der_demo_offen_benannt():
    """Entscheidung 2026-12-07: Basis bleibt (Bestand nach Verkauf und Schwund, vor dem Auffüllen); kein Zahlenwert ändert sich, die Begründung fehlt offen."""
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    glatt = _glatt(README)
    for text in (glatt, _glatt(T.GRENZEN), _glatt(T.KOSTEN_ANNAHME)):
        assert "Festlegung der Demo und nicht weiter begründet" in text
        assert "Umstellung auf den Bestand nach dem Auffüllen würde die Befunde ändern und ist nicht gerechnet" in text
    assert "Festlegung der Demo, nicht weiter begründet" in app and "Festlegung der Demo ohne weitere Begründung" in app


def test_p_ist_nur_recheneinheit_weder_umsatz_noch_marge_noch_euro():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    for name, text in (("README", README), ("app", app), ("phb_texts", T.EINLEITUNG + T.KOSTEN_ANNAHME + T.GRENZEN)):
        assert "Verkaufswert" not in text and "Strafkostensatz" not in text, name
    glatt = _glatt(README)
    assert "p = 1 als reiner Recheneinheit" in glatt and "weder Umsatz noch Marge noch ein Eurobetrag" in glatt
    assert "weder Umsatz noch Marge noch ein Eurobetrag" in T.KOSTEN_ANNAHME and "weder Umsatz noch Marge" in T.EINLEITUNG
    assert "weder Umsatz noch Marge noch ein Eurobetrag" in app and "Recheneinheit, ein entgangener Verkauf, weder Umsatz noch Marge" in app


def test_quellen_mit_titel_fundstelle_und_ehrlicher_lesestufe():
    quellen = _glatt(README.split("## Quellen", 1)[1].split("\n## ", 1)[0])
    grenzen = _glatt(T.GRENZEN)
    zeilen = [
        ("Inventory record inaccuracy in grocery retailing: Impact of promotions and product perishability, and targeted effect of audits", "Journal of Business Logistics 47(3), e70079, 2026, doi 10.1111/jbl.70079", "Volltext der arXiv-Fassung"),
        ("Inventory Record Inaccuracy: An Empirical Analysis", "Management Science 54(4), 2008, S. 627–641, doi 10.1287/mnsc.1070.0789", "Verlagsseite nicht erreichbar, Volltext nicht gelesen"),
        ("Inspection and Replenishment Policies for Systems with Inventory Record Inaccuracy", "9(2), 2007, S. 185–205, doi 10.1287/msom.1060.0136", "Abstract"),
        ("Retail Inventory Management When Records Are Inaccurate", "10(2), 2008, S. 257–277, doi 10.1287/msom.1070.0203", "Volltext nicht gelesen"),
        ("Execution: The Missing Link in Retail Operations", "California Management Review 43(3), 2001, S. 136–152", "nur Sekundärquelle"),
    ]
    for titel, fundstelle, stufe in zeilen:
        assert titel in quellen and fundstelle in quellen and stufe in quellen, titel
    for kurz in ("Journal of Business Logistics 47(3)", "Management Science 54(4):627–641", "Manufacturing & Service Operations Management 9(2):185–205",
                 "Manufacturing & Service Operations Management 10(2):257–277"):
        assert kurz in grenzen and kurz in _glatt(README), kurz       # App-Text und README nennen dieselbe Fundstelle
    assert "Kang/Gershwin 2005" in quellen and "Chen/Mersereau 2015" in quellen and "nicht gelesen" in quellen and "Titel und Fundstelle nicht geprüft" in quellen
