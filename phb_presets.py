"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button.

Die Ansicht (Reiter) steht nicht in SETTING_SPECS: Sie gehört zu keinem Szenario, ein Preset ändert sie nicht. Sie wird nur in der Adresszeile
mitgeführt (`ansicht`)."""

import random
from dataclasses import dataclass

import streamlit as st

import phb_constants as C

ANSICHT_KEY = "phb_ansicht"


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    stellen: int | None = None      # Rasterweite des Reglers: Werte aus der Adresszeile werden darauf gerundet


SETTING_SPECS = {
    "mu_slider": SettingSpec("mu", float, C.DEFAULT_MU, C.MU_MIN, C.MU_MAX, 1),
    "theta_slider": SettingSpec("theta", float, C.DEFAULT_THETA, C.THETA_MIN, C.THETA_MAX, 3),
    "s_slider": SettingSpec("s", int, C.DEFAULT_S, C.S_MIN, C.S_MAX),
    "t_slider": SettingSpec("t", int, C.DEFAULT_T, C.T_MIN, C.T_MAX),
    "k_slider": SettingSpec("k", int, C.DEFAULT_K, C.K_MIN, C.K_MAX),
    "c_input": SettingSpec("c", float, C.DEFAULT_C, C.C_MIN, C.C_MAX, 1),
    "h_input": SettingSpec("h", float, C.DEFAULT_H, C.H_MIN, C.H_MAX, 3),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {"mu": "mu_slider", "theta": "theta_slider", "s": "s_slider", "t": "t_slider", "k": "k_slider", "c": "c_input", "h": "h_input", "seed": "seed_input"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default
    if ANSICHT_KEY not in st.session_state:
        st.session_state[ANSICHT_KEY] = C.ANSICHTEN[0]


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def aus_adresse(spec: SettingSpec, text):
    """Wert eines Adressparameters auf die Reglergrenzen und die Rasterweite begrenzt; None, wenn er unbrauchbar ist."""
    try:
        wert = spec.caster(text)
    except (ValueError, TypeError):
        return None
    if wert != wert:                                   # "nan"
        return None
    if spec.lo is not None:
        wert = max(spec.lo, wert)
    if spec.hi is not None:
        wert = min(spec.hi, wert)
    if spec.stellen is not None:
        wert = round(wert, spec.stellen)
    return spec.caster(wert)


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            wert = aus_adresse(spec, qp[spec.url_param])
            if wert is not None:
                st.session_state[state_key] = wert
    if qp.get("ansicht") in C.ANSICHTEN:
        st.session_state[ANSICHT_KEY] = qp["ansicht"]
    st.session_state["permalink_loaded"] = True


def sync_query_params():
    """Die Adresszeile spiegelt die Konfiguration: Werte, die vom Standard abweichen, die Ansicht und der Zufalls-Seed."""
    try:
        neu = {}
        for state_key, spec in SETTING_SPECS.items():
            wert = st.session_state[state_key]
            if wert != spec.default or state_key == "seed_input":
                neu[spec.url_param] = str(wert)
        neu["ansicht"] = st.session_state[ANSICHT_KEY]
        if dict(st.query_params) != neu:
            st.query_params.from_dict(neu)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen Standardwert) mit dem
    Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS, dann hebt auch seine Änderung die Markierung
    auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
