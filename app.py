"""Phantombestand: Das System sagt „da“, das Regal ist leer – interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Eine erfundene Filiale mit einem Artikel: Stücke verschwinden unbemerkt, der Buchbestand zeigt zu viel, und aufgefüllt wird nach dem Buchbestand.
Verglichen werden die Regeln „nur Jahresinventur“, „Inventur alle T Tage“, „k Tage ohne Verkauf“, das Orakel (täglich zählen) und ein Bayes-Filter,
der den wahren Bestand aus den Verkäufen schätzt. Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import phb_bayes as BY
import phb_constants as C
import phb_evaluation as E
import phb_frozen as F
import phb_handbeispiel as HB
import phb_model as M
import phb_presets as P
import phb_texts as T
import phb_visualization as V
from phb_layout import dunkles_design, kopf_css

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Phantombestand – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=32)
def _regeln(settings, platz):
    return E.regeln(settings, platz)


@st.cache_data(show_spinner=False, max_entries=16)
def _verlust_s(settings):
    return E.verlust_ueber_s(settings)


@st.cache_data(show_spinner=False, max_entries=16)
def _kurve_c(settings, platz, cs):
    return E.kostenkurve_c(settings, platz, cs)


@st.cache_data(show_spinner=False, max_entries=32)
def _umkehr(settings, platz):
    return M.umkehrpunkt_zaehlpreis(M.tafel(settings.mu, settings.theta), settings.h, platz)


@st.cache_data(show_spinner=False, max_entries=16)
def _pfad(settings, S, politik):
    return E.einzelpfad(settings, S, politik)


@st.cache_data(show_spinner=False, max_entries=16)
def _bayes_live(settings, S):
    return E.bayes_live(settings, S)


@st.cache_data(show_spinner=False, max_entries=8)
def _gegenprobe(settings, S, politik):
    return E.gegenprobe(settings, S, politik)


@st.cache_resource(show_spinner=False)
def _raster():
    return F.laden_raster()


@st.cache_resource(show_spinner=False)
def _bayes_daten():
    return F.laden_bayes()


def prozent_text(x, stellen=1):
    return E.prozent(x, stellen) + " %"


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in phb_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📦 Phantombestand: Das System sagt „da“, das Regal ist leer")
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/phantombestand-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
In einer erfundenen Filiale liegt ein Artikel im Regal. Das Lagersystem bucht nur die Verkäufe ab. Verschwindet unbemerkt eine Packung, bleibt sie im System stehen und fehlt im Regal: Das System zeigt mehr, als da ist (Phantombestand). Aufgefüllt wird nach dem System, also zu wenig, und Nachfrage geht verloren, bis eine Zählung den Fehler aufdeckt. Die Demo vergleicht, was das kostet und wann sich das Zählen lohnt: nur die Jahresinventur, eine Inventur nach Kalender, eine Zählung nach einigen Tagen ohne Verkauf und ein Schätzverfahren (Bayes-Filter), das den wahren Bestand aus den Verkäufen berechnet. Alle Raten und Kosten sind erfunden; es ist ein Anwendungsbeispiel, keine Beratung.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/phantombestand-erklaert.html)
        """
    )
# erklaerseite:einfach:end

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

P.load_permalink_settings()
P.init_session_state_defaults()

with st.sidebar:
    P.sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Nachfrage und Schwund**")
    mu = st.slider("Verkäufe je Tag μ", *P.bounds("mu_slider"), step=0.1, key="mu_slider",
                   help="Mittlere Nachfrage je Tag (Poisson). Bei μ = 1 wird im Mittel ein Stück je Tag verlangt.")
    theta = st.slider("Schwund je Stück und Tag θ (erfundene Rate)", *P.bounds("theta_slider"), step=0.001, format="%.3f", key="theta_slider",
                      help="Anteil der Stücke im Regal, die je Tag unbemerkt verschwinden. Eine erfundene Rate, kein Wert aus dem Handel.")
    st.markdown("**Regeln**")
    s_wert = st.slider("Auffüllstand S", *P.bounds("s_slider"), key="s_slider",
                       help="Aufgefüllt wird auf S Stück nach dem Buchbestand (beim Filter nach der Schätzung). Vorbelegt mit dem Wert, den das Orakel wählt.")
    t_wert = st.slider("Inventur alle T Tage", *P.bounds("t_slider"), key="t_slider", help="Zählabstand der Inventur in Tagen.")
    k_wert = st.slider("Zählen nach k Tagen ohne Verkauf", *P.bounds("k_slider"), key="k_slider",
                       help="Zählt, sobald an k Tagen in Folge nichts verkauft wurde.")
    st.markdown("**Kosten (Einheit: ein entgangener Verkauf)**")
    c_wert = st.number_input("Zählpreis c", *P.bounds("c_input"), step=0.1, key="c_input", help="Kosten einer Zählung in entgangenen Verkäufen.")
    h_wert = st.number_input("Lagerkosten h je Stück und Tag", *P.bounds("h_input"), step=0.005, format="%.3f", key="h_input",
                             help="Kosten je Stück im Regal und Tag in entgangenen Verkäufen; gerechnet auf den Bestand nach Verkauf und Schwund, vor dem Auffüllen (Festlegung der Demo, nicht weiter begründet).")
    st.markdown("**Zufall**")
    seed = st.number_input("Zufalls-Seed", *P.bounds("seed_input"), key="seed_input", step=1, help="Startwert der Zufallszahlen für die Einzelpfade und die Simulationen.")
    st.button("🎲 Neue Zufallszahlen", width="stretch", on_click=P.randomize_seed)

st.segmented_control("Ansicht", C.ANSICHTEN, key=P.ANSICHT_KEY, format_func=C.ANSICHT_NAMEN.get, label_visibility="collapsed")
ansicht = st.session_state.get(P.ANSICHT_KEY) or C.ANSICHTEN[0]
P.sync_query_params()

settings = E.Settings(float(mu), float(theta), int(s_wert), int(t_wert), int(k_wert), float(c_wert), float(h_wert), int(seed))
z = E.z


def _tab_kosten():
    st.caption("Reiter 1: Wie viel Nachfrage geht verloren, wenn nur nach dem Buchbestand aufgefüllt wird, und wann lohnt das Zählen gar nicht? "
               "Die Regeln stehen im Expander unten; die Rechnung ist exakt, ohne Zufall (nur der Einzelpfad rechts ist eine Ziehung).")
    zeilen = _regeln(settings, None)
    orakel, blind, blind_b, inv_b = (E.zeile(zeilen, a) for a in ("orakel", "blind", "blind_best", "inventur_best"))
    st.markdown("## 🎯 Ergebnis: Was kostet der falsche Bestand?")
    cols = st.columns(4)
    for col, titel, zl in ((cols[0], "Orakel (täglich zählen)", orakel), (cols[1], f"Nur Jahresinventur, S = {blind.e.S}", blind),
                           (cols[2], f"Nur Jahresinventur, abgestimmt (S = {blind_b.e.S})", blind_b), (cols[3], "Beste Inventur, abgestimmt", inv_b)):
        col.metric(titel, f"{prozent_text(zl.e.lost_frac)} entgangen", delta=f"Kosten {z(zl.kosten, 4)} je Tag", delta_color="off")
    st.caption(f"Entgangene Nachfrage in Prozent der gesamten erwarteten Nachfrage μ · {C.HORIZONT} (Stück), darunter die Kosten je Tag (Einheit: ein entgangener Verkauf). Orakel: Zählung kostenlos (auch die Jahresinventur), nur Vergleichsgröße; sein S ist nach Kosten gewählt.")
    kind, text = E.verdict_kosten(settings.mu, settings.theta, blind.e.S, orakel.e.lost_frac, blind.e.lost_frac, blind_b.e.S, blind_b.e.lost_frac,
                                  E.relativ(blind_b.kosten, orakel.kosten))
    getattr(st, kind)(text)
    if blind_b.rand:
        st.warning(f"Das beste S der blinden Regel liegt am Rand der Suche (S = {blind_b.e.S}); die Zahl ist eine obere Schranke für den Verlust, der bei unbegrenztem S bleibt; Überbestellen kann mehr bringen als gezeigt.")

    links, rechts = st.columns(2)
    with links:
        st.markdown("#### Verlust über den Auffüllstand S")
        st.plotly_chart(V.build_verlust_s(_verlust_s(settings), blind.e.S), width="stretch", key="chart_verlust_s")
        st.caption("Überbestellen dämpft den Verlust der blinden Regel, behebt ihn aber nicht; die Inventur im eingestellten Abstand liegt bei jedem S darunter. Linie: eingestelltes S.")
    with rechts:
        st.markdown(f"#### Ein Artikel, {C.TAGE_PFAD} Tage: Regal und System")
        pfad_wahl = st.radio("Regel im Pfad", ("blind", "periodisch"), horizontal=True, key="pfad_wahl",
                             format_func=lambda a: "Nur Jahresinventur" if a == "blind" else f"Inventur alle {settings.t} Tage",
                             help="Beide Regeln sehen dieselben Zufallszahlen (gleiche Nachfrage und gleicher Schwund).")
        st.plotly_chart(V.build_pfad(_pfad(settings, blind.e.S, pfad_wahl)), width="stretch", key="chart_pfad")
        st.caption(f"Eine Ziehung mit Zufalls-Seed {settings.seed} und S = {blind.e.S}: Die Fläche zwischen System und Regal ist der Phantombestand. Dreiecke: Zählung.")

    st.markdown("#### Sechs Maße für „wie schlimm ist der falsche Bestand“ (blinde Regel, abgestimmt)")
    masse = E.fuenf_masse(blind_b.e, orakel.e)
    st.dataframe([{"Maß": k, "Wert": prozent_text(v)} for k, v in masse.items()], hide_index=True, width="stretch")
    st.caption("Das Maß „Tage mit Phantombestand“ (Anteil der Artikel-Tage mit Abweichung) liegt bei der abgestimmten blinden Regel meist bei 90 bis 100 % (in 90 von 120 Rasterinstanzen mindestens 90 %, kleinster Wert 67 %) und trennt dann kaum; die Demo führt die entgangene Nachfrage als Hauptgröße. "
               "Es gilt: leeres Regal bei Buchbestand S ≤ fehlende Stücke je Buchstück ≤ Tage mit Phantombestand. "
               "„Buchstück“: ein Stück des Buchbestands S zu Tagesbeginn; „fehlende Stücke je Buchstück“ ist der mittlere Phantombestand geteilt durch S. „Tage mit entgangener Nachfrage“: Anteil der Tage, an denen die Nachfrage den Regalbestand übersteigt; "
               "„Verkaufsverlust gegen das Orakel“: in Prozent der Orakel-Verkäufe.")

    st.markdown("---")
    st.markdown("## 🛑 Wann lohnt Zählen gar nicht?")
    platz = st.slider("Regalplatz (größtes erlaubtes S)", C.PLATZ_MIN, C.PLATZ_MAX, C.PLATZ_MAX, key="platz_slider",
                      help="Passt nur so viel ins Regal, ist S nach oben begrenzt: Die Suche nach S läuft bei den exakt gerechneten Regeln dieses Reiters nur bis zu diesem Wert (für den Filter gilt die Grenze nicht). Überbestellen kann dann den Verlust nicht mehr dämpfen.")
    platz_arg = None if platz >= C.PLATZ_MAX else int(platz)
    zeilen_p = _regeln(settings, platz_arg)
    o_p, b_p, i_p = E.zeile(zeilen_p, "orakel"), E.zeile(zeilen_p, "blind_best"), E.zeile(zeilen_p, "inventur_best")
    kind, text = E.verdict_platz(int(platz), blind_b.e.S, b_p.e.lost_frac, i_p.e.lost_frac, o_p.e.lost_frac)
    getattr(st, kind)(text)
    cs = tuple(round(10 ** (x / 10), 4) for x in range(-10, 28))     # 0,1 bis rund 500
    kurve = _kurve_c(settings, platz_arg, cs)
    c_umkehr = _umkehr(settings, platz_arg)
    st.plotly_chart(V.build_kosten_c(kurve, c_umkehr, settings.c), width="stretch", key="chart_kosten_c")
    kind, text = E.verdict_zaehlpreis(c_umkehr, settings.c)
    getattr(st, kind)(text)
    st.caption("Je Zählpreis ist bei jeder Regel das beste S (und beim Zählabstand T bzw. k) gewählt. Der Umkehrpunkt ist der Zählpreis, bei dem die blinde Regel die beste Inventur einholt.")


def _tab_zaehlen():
    st.caption("Reiter 2: Inventur in festem Abstand oder „k Tage ohne Verkauf“? Beide Regeln sind hier exakt gerechnet, je in der eingestellten und in der abgestimmten Fassung.")
    zeilen = _regeln(settings, None)
    st.markdown("## 🎯 Ergebnis: Welche Zählregel ist billiger?")
    reihe = []
    for zl in zeilen:
        fa = ""
        if zl.art in ("null", "null_best") and zl.e.cnt_rule > 1e-9:
            fa = prozent_text(zl.e.false_rule / zl.e.cnt_rule, 0)
        reihe.append({"Regel": zl.name, "Entgangene Nachfrage": prozent_text(zl.e.lost_frac), "Zählungen im Jahr": z(zl.e.cnt, 1),
                      "davon ohne Befund": fa or "–", "Kosten je Tag": z(zl.kosten, 4)})
    st.dataframe(reihe, hide_index=True, width="stretch")
    st.caption("Zählungen im Jahr einschließlich der Jahresinventur. „Ohne Befund“: Zählung, obwohl nichts fehlte (Fehlalarm; ohne die Jahresinventur). "
               "Kosten = (entgangene Nachfrage + h · Bestand + c · Zählungen) / 364 Tage.")
    st.plotly_chart(V.build_regeln(zeilen), width="stretch", key="chart_regeln")
    t = M.tafel(settings.mu, settings.theta)
    tab_t = [(T_, M.bestes(t.inventur[T_], settings.h, settings.c)[0].cost(settings.h, settings.c)) for T_ in M.TS]
    tab_k = [(k_, M.bestes(t.null[k_], settings.h, settings.c)[0].cost(settings.h, settings.c)) for k_ in M.KS]
    st.markdown("#### Kosten je Zählabstand T und je Schwelle k (jeweils bestes S)")
    st.plotly_chart(V.build_kosten_regel(tab_t, tab_k), width="stretch", key="chart_kosten_regel")
    billigste = E.billigste_einfache_regel(zeilen)
    nu = E.zeile(zeilen, "null_best")
    fa = nu.e.false_rule / nu.e.cnt_rule if nu.e.cnt_rule > 1e-9 else None
    stat = E.raster_statistik(_raster())
    kind, text = E.verdict_zaehlen(stat, billigste, settings.mu, fa, nu.e.k)
    getattr(st, kind)(text)
    st.markdown("#### Karte: welche einfache Regel ist wo am billigsten? (gefrorene Zufallsinstanzen)")
    st.plotly_chart(V.build_karte(_raster(), settings.mu, settings.theta), width="stretch", key="chart_karte")
    st.caption(f"{stat['n']} Zufallsinstanzen (Zufalls-Seed {C.SEED_RASTER}) mit μ zwischen 0,3 und 3 und Schwund zwischen 0,3 und 6 % je Stück und Tag, exakt gerechnet, Zählpreis {z(stat['c'], 0)} und Lagerkosten {z(stat['h'], 2)}; "
               "die Karte gilt nur für diese beiden Kosten. Kreuz: die eingestellte Zelle. Bei anderen Kosten verschiebt sich die Grenze (Regler ausprobieren).")
    st.info(f"Zählung im Raster: Die Jahresinventur allein ist in {stat['sieger']['blind']} von {stat['n']} Instanzen die billigste der drei einfachen Regeln, die Inventur in festem Abstand in "
            f"{stat['sieger']['inventur']}, „k Tage ohne Verkauf“ in {stat['sieger']['null']}. Das Orakel ist in {stat['orakel_billiger']} von {stat['n']} Instanzen billiger als jede der drei "
            f"(kleinstes Verhältnis der billigsten einfachen Regel zum Orakel: {z(stat['verhaeltnis_min'], 2)}). Bei θ ≥ 2 % ist das beste T höchstens 28 Tage in {stat['t_kurz_th_hoch']} von {stat['n_th_hoch']} Instanzen.")


def _tab_schaetzen():
    daten = _bayes_daten()
    st.caption("Reiter 3: Ein Filter schätzt den wahren Bestand aus den Verkäufen. Ohne Herleitung (siehe `kalman-filter-demo`, `particle-filter-demo`): Hier zählt, was er gegenüber Inventur und Nullverkaufsregel kostet.")
    u = E.bayes_uebersicht(daten)
    st.markdown("## 🎯 Ergebnis: Wann reicht Schätzen?")
    kind, text = E.verdict_bayes_gesamt(u)
    getattr(st, kind)(text)
    zelle = F.bayes_zelle_finden(daten, settings.mu, settings.theta)
    row = None if zelle is None else E.vergleich_zelle(zelle, daten["h"], daten["c"])
    if zelle is not None and (abs(settings.h - daten["h"]) > 1e-9 or abs(settings.c - daten["c"]) > 1e-9):
        row = None
        st.warning(f"Die gefrorenen Zellen gelten für Lagerkosten {z(daten['h'], 2)} und Zählpreis {z(daten['c'], 0)}; die Einstellung weicht ab. Unten rechnet die App den Filter bei Ihrer Einstellung neu.")
    st.markdown("#### Die gefrorenen Zellen (Simulation, Zufalls-Seed 333; S auf einem Zufallsstrom abgestimmt, auf einem anderen gemessen)")
    zeilen_t = []
    for r in u["zeilen"]:
        marke = "▶ " if abs(r["mu"] - settings.mu) < 1e-9 and abs(r["theta"] - settings.theta) < 1e-12 else ""
        zeilen_t.append({"μ": f"{marke}{z(r['mu'])}", "Schwund θ": prozent_text(r["theta"]), "Filter S": r["S"], "Filter: Kosten": z(r["bayes"], 4),
                         "Filter: entgangen": prozent_text(r["lost_frac"]), "Inventur": z(r["inventur"], 4), "k Tage ohne Verkauf": z(r["null"], 4),
                         "Nur Jahresinventur": z(r["blind"], 4), "Orakel": z(r["orakel"], 4), "Filter gegen billigste einfache Regel": f"{r['urteil']}: {E.prozent(r['vs_beste'], 0)} %"})
    st.dataframe(zeilen_t, hide_index=True, width="stretch")
    st.caption("Kosten je Tag. Ein Filter-Urteil „billiger“ oder „teurer“ nur, wenn der Unterschied zwei Standardfehler übersteigt (Standardfehler der Filter-Kosten höchstens "
               f"{z(u['se_max'], 4)}); die einfachen Regeln sind exakt gerechnet. Pfeil: die eingestellte Zelle.")
    s2 = E.bayes_zweiter_seed(daten)
    st.caption(f"Gegenprobe mit einem zweiten Zufalls-Seed ({s2['seed']}; Abstimmen und Messen neu): in {s2['billiger']} von {s2['n']} Zellen wieder billiger als die billigste einfache Regel, "
               f"in {s2['s_gleich']} von {s2['n']} Zellen dasselbe S; größter Abstand der Filter-Kosten zwischen den beiden Seeds {z(s2['abstand_max'], 1)} Standardfehler des Abstands.")

    st.markdown("#### Live: der Filter bei Ihrer Einstellung")
    s_filter = min(settings.s, C.BAYES_S_MAX)
    if settings.s > C.BAYES_S_MAX:
        st.info(f"Der Filter wird live nur bis S = {C.BAYES_S_MAX} gerechnet (Rechenzeit); es gilt S = {s_filter}.")
    with st.spinner(f"Simuliere {C.N_LIVE} Artikel über {C.HORIZONT} Tage …"):
        live = _bayes_live(settings, s_filter)
    zeilen = _regeln(settings, None)
    iv, nu, bl, orakel = (E.zeile(zeilen, a) for a in ("inventur_best", "null_best", "blind_best", "orakel"))
    live_row = {"bayes": live["cost"], "se": live["se"], "orakel": orakel.kosten, "inventur": iv.kosten, "null": nu.kosten, "blind": bl.kosten}
    cols = st.columns(3)
    cols[0].metric(f"Filter, S = {live['S']}", f"{z(live['cost'], 4)} je Tag", delta=f"{prozent_text(live['lost_frac'])} entgangen, {z(live['cnt'], 1)} Zählung", delta_color="off")
    cols[1].metric("Beste Inventur (abgestimmt)", f"{z(iv.kosten, 4)} je Tag", delta=f"{z(E.relativ(live['cost'], iv.kosten) * 100, 1)} % Filter gegen Inventur", delta_color="off")
    cols[2].metric("Orakel", f"{z(orakel.kosten, 4)} je Tag", delta="Vergleichsgröße", delta_color="off")
    st.plotly_chart(V.build_bayes_vergleich(live_row), width="stretch", key="chart_bayes_vergleich")
    st.caption(f"Simulation mit {live['n']} Artikeln, Zufalls-Seed {settings.seed}, S wie eingestellt (nicht abgestimmt; Fehlerbalken: zwei Standardfehler). Standardfehler {z(live['se'], 4)}. "
               "Nur mit abgestimmtem S ist der Vergleich mit den abgestimmten einfachen Regeln fair: die gefrorenen Zellen oben tun das.")
    kind, text = E.verdict_bayes(settings.mu, settings.theta, row)
    getattr(st, kind)(text)
    if live["clip"] > 1e-6:
        st.warning("Der Filter hat Wahrscheinlichkeit über den Rand seiner Tafel hinaus verschoben; die Zahl ist mit Vorsicht zu lesen.")

    st.markdown("#### Was der Filter über den Bestand glaubt")
    pfad = _pfad(settings, s_filter, "bayes")
    st.plotly_chart(V.build_ueberzeugung(pfad), width="stretch", key="chart_ueberzeugung")
    st.caption(f"Ein Artikel, {C.TAGE_PFAD} Tage, S = {s_filter}: Farbe = Wahrscheinlichkeit, dass so viele Stücke im Regal liegen (zu Beginn des Tages). Gestrichelt: der wahre Bestand, orange: der Buchbestand. "
               "Ein Verkauf unterhalb des Bestands unterscheidet die Bestände über dem Verkauf nicht voneinander; verändert werden nur die Gewichte der Bestände bis zum Verkauf (kleinere fallen weg, ein gleich großer wird gestärkt). "
               "Hat die Überzeugung dort keine Masse, bleibt die Verteilung unverändert.")

    st.markdown("---")
    st.markdown("## ⚠️ Wie falsch darf die Annahme sein?")
    zellen_namen = [f"μ = {z(zl['mu'])}, θ = {prozent_text(zl['theta'])}" for zl in daten["falsch"]]
    wahl = st.selectbox("Zelle", range(len(zellen_namen)), format_func=lambda i: zellen_namen[i], key="falsch_zelle",
                        help="Der Filter nimmt eine falsche Schwundrate (Faktor auf θ) oder eine falsche Nachfrage (Faktor auf μ) an; S ist jeweils neu abgestimmt.")
    uf = E.falsch_uebersicht(daten)
    st.plotly_chart(V.build_falsch(uf, int(wahl)), width="stretch", key="chart_falsch")
    st.caption("Balken: Kosten des Filters mit falscher Annahme gegen den Filter mit richtiger Annahme (S je Variante neu abgestimmt, Zufalls-Seed 333). Gestrichelt: die beste Inventur gegen den Filter mit richtiger Annahme.")
    kind, text = E.verdict_falsch(uf)
    getattr(st, kind)(text)

    st.markdown("---")
    st.markdown("## 🔍 Hilft Zählen bei Verdacht?")
    uh = E.hybrid_uebersicht(daten)
    st.dataframe([{"μ": z(r["mu"]), "θ": prozent_text(r["theta"]), "Filter allein": z(r["ohne"], 4), "mit Zählung bei Verdacht (bestes τ)": f"{z(r['mit'], 4)} (τ = {z(r['tau'], 0)})",
                   "Zählungen: allein → mit": f"{z(r['ohne_cnt'], 1)} → {z(r['mit_cnt'], 1)}", "Unterschied": f"{E.prozent(r['rel'], 1)} %"} for r in uh["zeilen"]], hide_index=True, width="stretch")
    kind, text = E.verdict_hybrid(uh)
    getattr(st, kind)(text)
    st.caption(f"Der Filter zählt, sobald der geschätzte Fehlbestand E[X] (Buchbestand nach dem Verkauf minus erwarteter wahrer Bestand, in Stück) mindestens τ erreicht (τ aus {', '.join(z(t_, 0) for t_ in C.HYBRID_TAUS)}; das größte geprüfte τ liegt am Rand der geprüften Werte), S je τ neu abgestimmt; Zählpreis {z(daten['c'], 0)}. Bei hohem Zählpreis ist „nie zählen“ erst recht richtig; bei sehr niedrigem ist das nicht gemessen.")

    st.markdown("---")
    st.markdown("## 🧯 Lehrbeispiel: Warum ein Deckel den Filter bricht")
    uk = E.kappung_uebersicht(daten)
    wahl_k = st.selectbox("Zelle", range(len(uk["zeilen"])), format_func=lambda i: f"μ = {z(uk['zeilen'][i]['mu'])}, θ = {prozent_text(uk['zeilen'][i]['theta'])}", key="kappung_zelle",
                          help="Ein Filter über den Fehlbestand X, der alle X ab einem Deckel zusammenfasst, gegen den Filter über den wahren Bestand.")
    zl_k = uk["zeilen"][int(wahl_k)]
    st.plotly_chart(V.build_kappung(zl_k), width="stretch", key="chart_kappung")
    kind, text = E.verdict_kappung(zl_k, C.KAPPUNG_XMAX[0])
    getattr(st, kind)(text)
    st.caption("Ein Rechenfehler der Planung dieser Demo: Der erste Filter fasste den Fehlbestand ab 14 Stück zusammen. Ohne Zählung wächst der Fehlbestand weit darüber, der Filter überschätzt den Bestand "
               "und füllt zu wenig auf. Die Zahlen in diesem Reiter stammen vom Filter über den wahren Bestand, nicht von dem mit Deckel.")


{"kosten": _tab_kosten, "zaehlen": _tab_zaehlen, "schaetzen": _tab_schaetzen}[ansicht]()

st.markdown("---")

# --- Expander ------------------------------------------------------------------------------------------------------------------------------

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_regeln, tab_exakt, tab_schaetzen, tab_sim, tab_hand = st.tabs(["Zählregeln", "🧮 Exakt", "Schätzen", "Simulation", "Handbeispiel"])
    with tab_regeln:
        st.markdown(T.REGELN_TABELLE)
        st.caption(T.KOSTEN_ANNAHME)
    with tab_exakt:
        st.markdown(T.EXAKT_TEXT)
        t_ = M.tafel(settings.mu, settings.theta)
        e_ = t_.blind[min(settings.s, len(t_.blind)) - 1]
        st.caption(f"Beispiel bei Ihrer Einstellung (nur Jahresinventur, S = {e_.S}): entgangene Nachfrage {prozent_text(e_.lost_frac)}, "
                   f"Tage mit Phantombestand {prozent_text(e_.x_share)}, Zählungen im Jahr {z(e_.cnt, 0)}.")
    with tab_schaetzen:
        st.markdown(T.SCHAETZEN_TEXT)
        st.markdown("**Handbeispiel des Filters:** Buchbestand 2, das Regal hält 1 oder 2 Stück (gleich wahrscheinlich), μ = 1. Was der Filter nach einem Verkauf glaubt:")
        reihe = []
        for y in (0, 1, 2):
            nach = BY.nachtraeglich([0.0, 0.5, 0.5], y, 1.0)
            reihe.append({"Beobachteter Verkauf": y, "Wahrscheinlichkeit: 1 Stück im Regal": z(nach[1], 3), "Wahrscheinlichkeit: 2 Stück im Regal": z(nach[2], 3)})
        st.dataframe(reihe, hide_index=True, width="stretch")
        st.caption("Nullverkauf: kein Hinweis (beide Bestände sind größer als 0, 1/2 zu 1/2). Verkauf 1: Phantombestand mit Wahrscheinlichkeit 1 − 1/e ≈ 0,632. Verkauf 2: Der Bestand war 2.")
    with tab_sim:
        st.markdown("Die exakte Kette gegen eine Simulation derselben Regel: Die Simulation zieht Nachfrage und Schwund mit SplitMix64 und rechnet Regal und Buchbestand ausdrücklich.")
        regel_sim = st.radio("Regel", ("blind", "periodisch", "null"), horizontal=True, key="sim_regel",
                             format_func=lambda a: {"blind": "Nur Jahresinventur", "periodisch": f"Inventur alle {settings.t} Tage", "null": f"{settings.k} Tage ohne Verkauf"}[a])
        if st.button(f"Simuliere {C.N_GEGENPROBE} Artikel", key="sim_start"):
            st.session_state["sim_fertig"] = (settings, regel_sim)
        if st.session_state.get("sim_fertig") == (settings, regel_sim):
            with st.spinner("Simuliere …"):
                g = _gegenprobe(settings, settings.s, regel_sim)
            st.metric("Kosten je Tag, Simulation", z(g["sim"], 4), delta=f"{z(g['sim'] - g['exakt'], 4)} gegen exakt {z(g['exakt'], 4)}", delta_color="off")
            st.caption(f"Standardfehler {z(g['se'], 4)}; Abstand zur exakten Rechnung {z(g['z'], 2)} Standardfehler (S = {settings.s}, {g['n']} Artikel, Zufalls-Seed {settings.seed}). "
                       f"Entgangene Nachfrage: Simulation {prozent_text(g['verlust_sim'])}, exakt {prozent_text(g['verlust_exakt'])}. Bei richtigen Rechnungen liegt der Abstand meist unter 2 Standardfehlern.")
    with tab_hand:
        st.markdown("**Drei Tage, ganze Zahlen von Hand.** S = 3. Nachfrage 1, 3, 2; am Tag 1 verschwindet ein Stück. Reihenfolge je Tag: Verkauf, Schwund, (Zählung), Auffüllen auf S nach dem Buchbestand.")
        b_ = HB.beispiel()
        for titel, key, zaehl in (("Ohne Zählung", "ohne", 0), ("Mit Zählung nach Tag 1 (Zählpreis 1)", "mit", 1)):
            v = b_[key]
            st.markdown(f"*{titel}* (Verlust {v['verloren']} Stück, verkauft {v['verkauft']}, Bestand nach Schwund über die Tage {v['halten']}, Kosten {z(HB.kosten(v, zaehl, 1.0), 2)}):")
            st.dataframe([{"Tag": r[0], "Nachfrage": r[1], "Verkauf": r[2], "Regal nach Auffüllen": r[3], "Buch nach Auffüllen": r[4], "Phantombestand": r[5]} for r in v["zeilen"]],
                         hide_index=True, width="stretch")
        st.caption("Gegenfall: Die Zählung rettet ein Stück Nachfrage (Wert 1), kostet aber 1: hier ist sie teurer (Kosten 1,10 gegen 1,05). Bei einem Zählpreis von 0,5 wäre sie billiger (0,60 gegen 1,05).")

with st.expander("🚧 Was die Demo nicht zeigt"):
    st.markdown(T.GRENZEN)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/phantombestand-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Nachfragerate $\mu$, die Schwundrate $\theta$, der Auffüllstand $S$, der Zählabstand $T$ bzw. die Schwelle $k$, die Kosten $h$ (Lager) und $c$ (Zählung) und der Horizont $H$ = 364 Tage. Gesucht sind die Kosten je Tag einer Regel und der Anteil der entgangenen Nachfrage.

| Symbol | Bedeutung |
|---|---|
| $D_t$ | Nachfrage am Tag $t$, Poisson mit Mittel $\mu$ |
| $P_t$, $B_t$ | wahrer Bestand im Regal bzw. Buchbestand zu Beginn des Tages $t$ |
| $X_t = B_t - P_t$ | Phantombestand: fehlende Stücke |
| $y_t$ | Verkauf am Tag $t$ |
| $A_t$ | Schwund am Tag $t$ (Stücke) |
| $P_t'$, $B_t'$ | wahrer Bestand und Buchbestand nach Verkauf und Schwund, vor dem Auffüllen (nach einer Zählung ist $B_t' = P_t'$) |
| $q_t$ | Auffüllmenge am Tag $t$ |
| $S$ | Auffüllstand (Auffüllen nach Buchbestand bzw. nach der Schätzung) |
| $\theta$, $h$, $c$ | Schwundrate je Stück und Tag, Lagerkosten je Stück und Tag, Zählpreis |
| $p$ | in der Kostenformel die Recheneinheit ($p = 1$: ein entgangener Verkauf; weder Umsatz noch Marge noch ein Eurobetrag), in der Filterformel ein möglicher Regalbestand |
| $b(p)$ | Überzeugung des Filters: Wahrscheinlichkeit, dass der Regalbestand $p$ ist |
| $\ell(y \mid p)$ | Wahrscheinlichkeit, bei Bestand $p$ den Verkauf $y$ zu sehen |
| $Z$ | Zahl der Zählungen im Jahr (einschließlich der Jahresinventur) |
| $H$ | Horizont, 364 Tage |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/phantombestand-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown("**Tagesablauf** (Verkauf, Schwund, Zählung, Auffüllen):")
    st.markdown("$$D_t \\sim \\mathrm{Poisson}(\\mu), \\qquad y_t = \\min(D_t,\\, P_t)$$")
    st.markdown("$$A_t \\mid y_t \\sim \\mathrm{Binomial}(P_t - y_t,\\ \\theta), \\qquad P_t' = P_t - y_t - A_t, \\qquad B_t' = B_t - y_t$$")
    st.markdown("$$\\text{Zählung am Ende von Tag } t:\\quad B_t' := P_t'$$")
    st.markdown("$$q_t = \\max(0,\\ S - B_t'), \\qquad P_{t+1} = P_t' + q_t, \\qquad B_{t+1} = B_t' + q_t$$")
    st.markdown("Bei Auffüllen nach dem Buchbestand ist $B_t = S$ zu jedem Tagesanfang und $X_t = S - P_t$; ohne Zählung gilt $X_{t+1} = X_t + A_t$, mit Zählung $X_{t+1} = 0$. Anfangszustand: $P_1 = B_1 = S$, $X_1 = 0$.")
    st.markdown("**Kosten je Tag** (mit $p = 1$ als Recheneinheit, ein entgangener Verkauf, weder Umsatz noch Marge; $K$ ist eine Zufallsgröße, die Zahlen der Demo sind ihr Erwartungswert bzw. das Mittel über simulierte Artikel; die Lagerkosten gelten für $P_t'$, den Bestand nach Verkauf und Schwund vor dem Auffüllen, eine Festlegung der Demo ohne weitere Begründung):")
    st.markdown("$$K = \\frac{1}{H}\\Big(p \\sum_{t=1}^{H} (D_t - y_t) \\;+\\; h \\sum_{t=1}^{H} P_t' \\;+\\; c\\, Z\\Big), \\qquad H = 364$$")
    st.markdown("**Filter:** Überzeugung $b(p)$ über den wahren Bestand, nach einem beobachteten Verkauf $y$:")
    st.markdown("$$b'(p) \\;\\propto\\; b(p)\\, \\ell(y \\mid p), \\qquad \\ell(y \\mid p) = \\begin{cases} \\Pr(D = y) & y < p \\\\ \\Pr(D \\ge p) & y = p \\\\ 0 & y > p \\end{cases}$$")
    st.markdown("Danach Verschiebung um $y$, Binomial-Schwund mit $\\theta$, und Auffüllen mit $q_t = \\max(0,\\ S - \\mathrm{round}(\\mathrm{E}[P]))$.")
    st.caption(T.FORMEL_HINWEIS)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [Handel und Filiale](https://sebastianhanisch.net/handel-filiale-optimierung.html)."
)
