"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

import phb_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360, legend=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.22) if legend else dict(visible=False), showlegend=legend)
    return lock_axes(fig)


def _pct(x) -> str:
    return f"{100 * x:.1f}".replace(".", ",") + " %"


def build_pfad(verlauf, titel="") -> go.Figure:
    """Regal (wahrer Bestand) und Buchbestand eines Artikels, jeweils zu Beginn des Tages; Zählungen als Marke."""
    tage = [r["t"] for r in verlauf]
    regal = [r["P"] for r in verlauf]
    buch = [r["B"] for r in verlauf]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=tage, y=buch, mode="lines", line=dict(color=C.COLOR_BUCH, width=3, shape="hv"), name="Buchbestand (System)",
                             hovertemplate="Tag %{x}: System %{y}<extra></extra>"))
    fig.add_trace(go.Scatter(x=tage, y=regal, mode="lines", line=dict(color=C.COLOR_REGAL, width=3, shape="hv"), name="Regal (wahr)",
                             fill="tonexty", fillcolor="rgba(192,90,43,0.18)", hovertemplate="Tag %{x}: Regal %{y}<extra></extra>"))
    zaehl = [r["t"] for r in verlauf if r["count"]]
    if zaehl:
        fig.add_trace(go.Scatter(x=zaehl, y=[0] * len(zaehl), mode="markers", marker=dict(symbol="triangle-up", size=11, color=C.COLOR_INVENTUR),
                                 name="Zählung", hovertemplate="Zählung am Ende von Tag %{x}<extra></extra>"))
    fig.update_xaxes(title_text="Tag")
    fig.update_yaxes(title_text="Stück im Regal bzw. im System", rangemode="tozero", dtick=1)
    return _base(fig)


def build_verlust_s(d: dict, s_marke: int | None = None) -> go.Figure:
    """Entgangene Nachfrage über den Auffüllstand S: blinde Regel, Inventur (eingestellt) und Orakel."""
    fig = go.Figure()
    for key, name, farbe in (("blind", "Nur Jahresinventur", C.COLOR_BLIND), ("inventur", "Inventur im eingestellten Abstand", C.COLOR_INVENTUR),
                             ("orakel", "Orakel (täglich zählen)", C.COLOR_ORAKEL)):
        fig.add_trace(go.Scatter(x=d["S"], y=[100 * v for v in d[key]], mode="lines+markers", name=name, line=dict(color=farbe, width=3),
                                 hovertemplate="S = %{x}: %{y:.1f} %<extra>" + name + "</extra>"))
    if s_marke is not None:
        fig.add_vline(x=s_marke, line_dash="dot", line_color="rgba(128,128,128,0.8)")
    fig.update_xaxes(title_text="Auffüllstand S")
    fig.update_yaxes(title_text="Entgangene Nachfrage (%)", rangemode="tozero")
    return _base(fig)


def build_regeln(zeilen) -> go.Figure:
    """Entgangene Nachfrage und Kosten je Regel (zwei Felder)."""
    farben = {"orakel": C.COLOR_ORAKEL, "blind": C.COLOR_BLIND, "blind_best": C.COLOR_BLIND, "inventur": C.COLOR_INVENTUR, "inventur_best": C.COLOR_INVENTUR,
              "null": C.COLOR_NULL, "null_best": C.COLOR_NULL}
    namen = [x.name for x in zeilen]
    fig = go.Figure(go.Bar(x=[100 * x.e.lost_frac for x in zeilen], y=namen, orientation="h", marker_color=[farben[x.art] for x in zeilen],
                           text=[_pct(x.e.lost_frac) for x in zeilen], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:.1f} %<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title_text="Entgangene Nachfrage (% der Nachfrage)", rangemode="tozero")
    fig.update_layout(margin=dict(l=10, r=70, t=10, b=10))
    return _base(fig, height=40 * len(zeilen) + 90, legend=False)


def build_kosten_c(d: dict, c_umkehr: float | None, c: float) -> go.Figure:
    """Kosten je Tag über den Zählpreis (logarithmische Achse): je Regel das beste S."""
    fig = go.Figure()
    for key, name, farbe in (("blind", "Nur Jahresinventur", C.COLOR_BLIND), ("inventur", "Inventur (bestes T und S)", C.COLOR_INVENTUR),
                             ("null", "k Tage ohne Verkauf (bestes k und S)", C.COLOR_NULL)):
        fig.add_trace(go.Scatter(x=d["c"], y=d[key], mode="lines", name=name, line=dict(color=farbe, width=3),
                                 hovertemplate="Zählpreis %{x:.2f}: %{y:.4f}<extra>" + name + "</extra>"))
    fig.add_hline(y=d["orakel"], line_dash="dash", line_color=C.COLOR_ORAKEL, annotation_text="Orakel", annotation_position="bottom right")
    fig.add_vline(x=c, line_dash="dot", line_color="rgba(128,128,128,0.9)", annotation_text="eingestellt", annotation_position="top left")
    if c_umkehr is not None:
        fig.add_vline(x=c_umkehr, line_dash="dashdot", line_color=C.COLOR_BLIND, annotation_text="Umkehrpunkt", annotation_position="top right")
    fig.update_xaxes(title_text="Zählpreis (entgangene Verkäufe je Zählung)", type="log")
    fig.update_yaxes(title_text="Kosten je Tag", rangemode="tozero")
    return _base(fig)


def build_karte(raster: dict, mu: float, theta: float) -> go.Figure:
    """Die 120 Zufallsinstanzen: billigste einfache Regel nach μ und Schwundrate; Kreuz = eingestellte Zelle."""
    fig = go.Figure()
    for art, name, farbe in (("blind", "Nur Jahresinventur", C.COLOR_BLIND), ("inventur", "Inventur in festem Abstand", C.COLOR_INVENTUR),
                             ("null", "k Tage ohne Verkauf", C.COLOR_NULL)):
        pts = []
        for z_ in raster["zeilen"]:
            best = "blind"
            for a in ("inventur", "null"):
                if z_[a]["cost"] < z_[best]["cost"] - 1e-12:
                    best = a
            if best == art:
                pts.append(z_)
        fig.add_trace(go.Scatter(x=[p["mu"] for p in pts], y=[100 * p["theta"] for p in pts], mode="markers", name=f"{name} ({len(pts)})",
                                 marker=dict(color=farbe, size=9, line=dict(width=1, color="white")),
                                 hovertemplate="μ = %{x:.2f}, Schwund %{y:.2f} %<extra>" + name + "</extra>"))
    fig.add_trace(go.Scatter(x=[mu], y=[100 * theta], mode="markers", name="eingestellt", marker=dict(symbol="x", size=14, color="black", line=dict(width=3)),
                             hovertemplate="eingestellt: μ = %{x:.2f}, Schwund %{y:.2f} %<extra></extra>"))
    fig.update_xaxes(title_text="μ (Verkäufe je Tag)", type="log")
    fig.update_yaxes(title_text="Schwund je Stück und Tag (%)", type="log")
    return _base(fig, height=400)


def build_kosten_regel(tabelle_t: list, tabelle_k: list) -> go.Figure:
    """Kosten je Tag der Inventur über den Abstand T und der Nullverkaufsregel über k (jeweils bestes S)."""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[f"alle {t} Tage" for t, _ in tabelle_t], y=[k for _, k in tabelle_t], name="Inventur", marker_color=C.COLOR_INVENTUR,
                         hovertemplate="%{x}: %{y:.4f}<extra>Inventur</extra>"))
    fig.add_trace(go.Bar(x=[f"k = {k}" for k, _ in tabelle_k], y=[v for _, v in tabelle_k], name="k Tage ohne Verkauf", marker_color=C.COLOR_NULL,
                         hovertemplate="%{x}: %{y:.4f}<extra>Nullverkauf</extra>"))
    fig.update_yaxes(title_text="Kosten je Tag (bestes S)", rangemode="tozero")
    return _base(fig)


def build_bayes_vergleich(row: dict) -> go.Figure:
    """Kosten je Tag: Orakel, Bayes-Filter, beste Inventur, beste Nullverkaufsregel, nur Jahresinventur (eine gefrorene Zelle)."""
    namen = ["Orakel", "Bayes-Filter", "Inventur", "k Tage ohne Verkauf", "Nur Jahresinventur"]
    werte = [row["orakel"], row["bayes"], row["inventur"], row["null"], row["blind"]]
    farben = [C.COLOR_ORAKEL, C.COLOR_BAYES, C.COLOR_INVENTUR, C.COLOR_NULL, C.COLOR_BLIND]
    fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=farben, text=[f"{v:.4f}".replace(".", ",") for v in werte], textposition="outside", cliponaxis=False,
                           error_y=dict(type="data", array=[0, 2 * row["se"], 0, 0, 0], visible=True), hovertemplate="%{x}: %{y:.4f}<extra></extra>"))
    fig.update_yaxes(title_text="Kosten je Tag", rangemode="tozero")
    return _base(fig, legend=False)


def build_ueberzeugung(verlauf) -> go.Figure:
    """Überzeugung des Filters über den wahren Bestand (Farbe) mit dem wahren Bestand und dem Buchbestand."""
    z = np.array([r["bel"] for r in verlauf]).T
    tage = [r["t"] for r in verlauf]
    hoehe = int(max(max(r["P"] for r in verlauf), max(r["B"] for r in verlauf))) + 2
    z = z[: hoehe + 1]
    fig = go.Figure()
    fig.add_trace(go.Heatmap(z=z, x=tage, y=list(range(z.shape[0])), colorscale="Greens", zmin=0, zmax=1, name="Überzeugung",
                             colorbar=dict(title=dict(text="Wahrscheinlichkeit", side="top"), tickvals=[0, 0.5, 1], orientation="h", y=-0.35, len=0.5, thickness=10),
                             hovertemplate="Tag %{x}, %{y} Stück: %{z:.2f}<extra>Überzeugung</extra>"))
    fig.add_trace(go.Scatter(x=tage, y=[r["B"] for r in verlauf], mode="lines", line=dict(color=C.COLOR_BUCH, width=3, shape="hv"), name="Buchbestand",
                             hovertemplate="Tag %{x}: Buch %{y}<extra></extra>"))
    fig.add_trace(go.Scatter(x=tage, y=[r["P"] for r in verlauf], mode="lines", line=dict(color="black", width=3, shape="hv", dash="dot"), name="Regal (wahr)",
                             hovertemplate="Tag %{x}: Regal %{y}<extra></extra>"))
    fig.update_xaxes(title_text="Tag")
    fig.update_yaxes(title_text="Stück", dtick=1)
    return _base(fig, height=380)


def build_falsch(u: dict, zelle: int) -> go.Figure:
    """Kosten des Filters mit falscher Annahme gegen den mit richtiger, für eine Zelle."""
    e = u["zeilen"][zelle]
    namen = [f"θ × {f}".replace(".", ",") for f in e["theta_hat"]] + [f"μ × {f}".replace(".", ",") for f in e["mu_hat"]]
    rel = [100 * v["rel"] for v in e["theta_hat"].values()] + [100 * v["rel"] for v in e["mu_hat"].values()]
    farben = [C.COLOR_BAYES] * len(e["theta_hat"]) + [C.COLOR_INVENTUR] * len(e["mu_hat"])
    fig = go.Figure(go.Bar(x=namen, y=rel, marker_color=farben, text=[f"{v:+.0f} %".replace(".", ",") for v in rel], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}: %{y:+.1f} %<extra></extra>"))
    fig.add_hline(y=100 * (e["inventur"] / e["richtig"] - 1), line_dash="dash", line_color=C.COLOR_INVENTUR, annotation_text="beste Inventur",
                  annotation_position="top left")
    fig.update_yaxes(title_text="Kosten gegen den Filter mit richtiger Annahme (%)")
    fig.update_xaxes(title_text="falsch angenommen")
    return _base(fig, legend=False)


def build_kappung(zeile_: dict) -> go.Figure:
    """Kosten des Filters über X mit Deckel gegen den Filter über P (eine Zelle)."""
    namen = [f"Deckel {x}" for x in zeile_["x"]] + ["ohne Deckel"]
    werte = [v["cost"] for v in zeile_["x"].values()] + [zeile_["p"]]
    farben = [C.COLOR_BLIND] * len(zeile_["x"]) + [C.COLOR_BAYES]
    fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=farben, text=[f"{v:.4f}".replace(".", ",") for v in werte], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}: %{y:.4f}<extra></extra>"))
    fig.update_yaxes(title_text="Kosten je Tag", rangemode="tozero")
    return _base(fig, legend=False)
