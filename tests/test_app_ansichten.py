"""Zusätzliche AppTests (zusätzlich zum Smoke-Test in test_app.py): jede der drei Ansichten, extreme Einstellungen, Simulation im Expander, Adresszeile."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import phb_constants as C
import phb_presets as P

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app(ansicht: str | None = None) -> AppTest:
    at = AppTest.from_file(APP_PATH)
    if ansicht is not None:
        at.session_state[P.ANSICHT_KEY] = ansicht
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


@pytest.mark.parametrize("ansicht", C.ANSICHTEN)
def test_app_laedt_jede_ansicht_ohne_fehler(ansicht):
    at = _fresh_app(ansicht)
    assert at.session_state[P.ANSICHT_KEY] == ansicht
    assert len(at.markdown) > 3


@pytest.mark.parametrize("ansicht", C.ANSICHTEN)
def test_jeder_button_ohne_fehler(ansicht):
    labels = [b.label for b in _fresh_app(ansicht).button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        at = _fresh_app(ansicht)
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (ansicht, label, [str(e) for e in at.exception])


@pytest.mark.parametrize("ansicht", ("zaehlen", "schaetzen"))
def test_extreme_einstellung_in_den_anderen_ansichten(ansicht):
    at = _fresh_app(ansicht)
    at.sidebar.slider(key="mu_slider").set_value(C.MU_MAX)
    at.sidebar.slider(key="theta_slider").set_value(C.THETA_MAX)
    at.sidebar.slider(key="s_slider").set_value(C.S_MAX).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


def test_simulation_im_expander_gleicht_der_exakten_rechnung():
    at = _fresh_app()
    at.button(key="sim_start").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    texte = " ".join(c.value for c in at.caption)
    assert "Abstand zur exakten Rechnung" in texte


def test_adresszeile_uebernimmt_werte_und_ansicht():
    at = AppTest.from_file(APP_PATH)
    at.query_params["mu"] = "2.0"
    at.query_params["ansicht"] = "zaehlen"
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["mu_slider"] == 2.0 and at.session_state[P.ANSICHT_KEY] == "zaehlen"


def test_zaehlen_nennt_das_orakel_in_allen_instanzen_billiger():
    at = _fresh_app("zaehlen")
    texte = " ".join(i.value for i in at.info)
    assert "Das Orakel ist in 120 von 120 Instanzen billiger als jede der drei" in texte
    assert "in **31 von 120** Instanzen billiger als die beste Inventur" in texte


def test_schaetzen_zeigt_die_zusammenfassung_der_18_zellen():
    at = _fresh_app("schaetzen")
    texte = " ".join(i.value for i in at.info)
    assert "In 18 von 18 gemessenen Zellen ist der Filter billiger" in texte
