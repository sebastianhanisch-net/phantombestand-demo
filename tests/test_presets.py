"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Adresszeile; und was die Presets behaupten (an der exakten Kette geprüft)."""


import phb_constants as C
import phb_evaluation as ev
import phb_model as M
import phb_presets as P

NAME_STANDARD = "Standard (μ 1, Schwund 2 %)"


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS) - {"seed"}, name        # der Zufalls-Seed gehört zu keinem Szenario
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds():
    for name, preset in C.PRESETS.items():
        for key, wert in preset.items():
            lo, hi = P.bounds(P.PRESET_KEYS[key])
            assert lo <= wert <= hi, (name, key)


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS[NAME_STANDARD]) == ev.Settings()
    assert next(iter(C.PRESETS)) == NAME_STANDARD


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_adresse_wird_begrenzt_gerundet_und_unbrauchbares_verworfen():
    spec = P.SETTING_SPECS
    assert P.aus_adresse(spec["mu_slider"], "9") == C.MU_MAX
    assert P.aus_adresse(spec["mu_slider"], "0.04") == C.MU_MIN
    assert P.aus_adresse(spec["mu_slider"], "1.234") == 1.2
    assert P.aus_adresse(spec["theta_slider"], "0.0234") == 0.023
    assert P.aus_adresse(spec["s_slider"], "100") == C.S_MAX
    assert P.aus_adresse(spec["t_slider"], "3") == 3 and isinstance(P.aus_adresse(spec["t_slider"], "3"), int)
    assert P.aus_adresse(spec["seed_input"], "-4") == 0
    assert P.aus_adresse(spec["c_input"], "nan") is None
    assert P.aus_adresse(spec["k_slider"], "abc") is None
    assert P.aus_adresse(spec["k_slider"], "") is None


def test_defaults_der_regler_liegen_in_den_grenzen():
    for key, sp in P.SETTING_SPECS.items():
        assert sp.lo <= sp.default <= sp.hi, key
        assert isinstance(sp.default, sp.caster), key


# ---------------------------------------------------------------- was die Presets behaupten

def test_auffuellstand_der_presets_ist_der_des_orakels():
    """Hilfetext der Konstanten: S ist der Auffüllstand ohne Phantombestand, also das S, das das Orakel wählt."""
    for name, p in C.PRESETS.items():
        t = M.tafel(p["mu"], p["theta"])
        o, _ = M.bestes_orakel(t, p["h"])
        assert o.S == p["s"], (name, o.S)


def _regeln(name):
    p = C.PRESETS[name]
    return ev.regeln(ev.Settings(**p))


def test_preset_kleiner_schwund_ist_ein_gegenfall():
    zl = _regeln("Kleiner Schwund (μ 1, 0,1 %, Gegenfall)")
    o, b = ev.zeile(zl, "orakel"), ev.zeile(zl, "blind_best")
    assert b.e.lost_frac < 0.10
    assert b.kosten / o.kosten < 1.5          # der falsche Bestand schadet wenig


def test_preset_teurer_zaehlpreis_ist_ein_gegenfall():
    zl = _regeln("Zählung ist teuer (Zählpreis 100, Gegenfall)")
    assert ev.zeile(zl, "blind_best").kosten < ev.zeile(zl, "inventur_best").kosten
    assert ev.billigste_einfache_regel(zl) in ("blind_best", "null_best")


def test_preset_selten_verkauft_die_nullverkaufsregel_schlaegt_die_inventur():
    zl = _regeln("Selten verkauft (μ 0,5, Schwund 1 %)")
    assert ev.zeile(zl, "null_best").kosten < ev.zeile(zl, "inventur_best").kosten


def test_preset_schnelldreher_nullverkaufsregel_loest_kaum_aus():
    zl = _regeln("Schnelldreher (μ 2, Schwund 2 %)")
    assert ev.zeile(zl, "inventur_best").kosten < ev.zeile(zl, "null_best").kosten
    assert ev.zeile(zl, "null").e.cnt_rule < 10          # k = 2 bei μ = 2: wenige Zählungen im Jahr


def test_preset_starker_schwund_verliert_ohne_zaehlung_mehr_als_standard():
    stark = ev.zeile(_regeln("Starker Schwund (μ 1, Schwund 5 %)"), "blind_best").e.lost_frac
    standard = ev.zeile(_regeln(NAME_STANDARD), "blind_best").e.lost_frac
    assert stark > standard
