"""Plotly-Abbildungen (alle Achsen fest, `fixedrange`, damit Touch-Scrollen nicht am Diagramm hängen bleibt)."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

import srt_constants as C


def _fixed(fig: go.Figure, height: int = 360, legend_bottom: bool = True) -> go.Figure:
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), bargap=0.25)
    if legend_bottom:
        fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.2, x=0))
    return fig


def _de(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def fig_facings(labels: list[str], plans: dict[str, np.ndarray], colors: dict[str, str], delisted_in: str | None = None, title: str = "") -> go.Figure:
    """Facings je Artikel für mehrere Pläne nebeneinander. Artikel, die der Plan `delisted_in` auslistet (0 Facings), sind beschriftet."""
    fig = go.Figure()
    for name, al in plans.items():
        fig.add_trace(go.Bar(x=labels, y=[int(a) for a in al], name=name, marker_color=colors.get(name, C.COLOR_RULE),
                             hovertemplate="%{x}: %{y} Facings<extra>" + name + "</extra>"))
    fig.update_layout(barmode="group", title=title, yaxis_title="Facings")
    if delisted_in is not None:
        for lab, a in zip(labels, plans[delisted_in]):
            if int(a) == 0:
                fig.add_annotation(x=lab, y=0, text="ausgelistet", showarrow=False, yshift=14, font=dict(size=10), textangle=-90)
    return _fixed(fig, 380)


def fig_loss_bars(items: list[tuple[str, float, str]], title: str = "", xlabel: str = "Verlust in % des exakten Optimums") -> go.Figure:
    """Waagerechte Balken: (Beschriftung, Verlust in Prozent, Farbe)."""
    labels = [i[0] for i in items][::-1]
    vals = [i[1] for i in items][::-1]
    cols = [i[2] for i in items][::-1]
    fig = go.Figure(go.Bar(x=vals, y=labels, orientation="h", marker_color=cols, text=[_de(v) + " %" for v in vals], textposition="outside",
                           hovertemplate="%{y}: %{x:.2f} %<extra></extra>", cliponaxis=False))
    fig.update_layout(title=title, xaxis_title=xlabel)
    fig.update_xaxes(range=[0, max(max(vals) * 1.25, 1.0)])
    return _fixed(fig, 60 + 38 * len(items), legend_bottom=False)


def fig_rules_by_beta(rows: dict[str, dict]) -> go.Figure:
    """E1: mittlerer Verlust der vier Faustregeln je β-Bereich (Familie A): Standard- und abgestimmte Fassung nebeneinander."""
    betas = [k for k in ("klein", "mittel", "gross") if rows.get(k)]
    labels = [C.F_BETA_LABEL[k].replace(" (", "<br>(") for k in betas]
    spec = (("ratio_std", "Marge je Fläche, Standard", C.COLOR_SEP), ("ratio_abg", "Marge je Fläche, abgestimmt", "#f0a1ac"),
            ("prop_std", "proportional, Standard", C.COLOR_RULE), ("prop_abg", "proportional, abgestimmt", "#a9c4e0"))
    fig = go.Figure()
    for key, name, col in spec:
        vals = [rows[k]["regeln"][key]["mean"] for k in betas]
        fig.add_trace(go.Bar(x=labels, y=vals, name=name, marker_color=col, text=[_de(v) for v in vals], textposition="outside",
                             hovertemplate="%{x}: %{y:.2f} %<extra>" + name + "</extra>"))
    fig.update_layout(barmode="group", yaxis_title="mittlerer Verlust in % des Optimums", title="Verlust der Faustregeln je Krümmung (Familie A)")
    return _fixed(fig, 400)


def fig_series(x: list, y: list[float], xlabel: str, marker: float | None, title: str, xticks: list | None = None, ticktext: list | None = None) -> go.Figure:
    """Gefrorene Reihe (Verlust gegen eine Einstellung) mit senkrechter Marke bei der gewählten Einstellung."""
    fig = go.Figure(go.Scatter(x=x, y=y, mode="lines+markers", line=dict(color=C.COLOR_SEP), name="Verlust des Plans, der Ausweichkäufe übersieht",
                               hovertemplate="%{x}: %{y:.2f} %<extra></extra>"))
    if marker is not None:
        fig.add_vline(x=marker, line=dict(color="#555", dash="dash"))
        fig.add_annotation(x=marker, y=1, yref="paper", text="gewählte Einstellung", showarrow=False, yanchor="bottom", font=dict(size=10))
    fig.update_layout(title=title, xaxis_title=xlabel, yaxis_title="Verlust in % des Optimums")
    if xticks is not None:
        fig.update_xaxes(tickmode="array", tickvals=xticks, ticktext=ticktext)
    fig.update_yaxes(rangemode="tozero")
    return _fixed(fig, 330, legend_bottom=False)


def fig_errors(items: list[tuple[str, float, float]], title: str) -> go.Figure:
    """E5: mittlerer Verlust je falscher Annahme (Beschriftung, Mittel, größter Fall); der größte Fall als Marke."""
    labels = [i[0] for i in items][::-1]
    means = [i[1] for i in items][::-1]
    maxes = [i[2] for i in items][::-1]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=means, y=labels, orientation="h", marker_color=C.COLOR_RULE, name="Mittel",
                         text=[_de(v, 2) + " %" for v in means], textposition="outside", cliponaxis=False,
                         hovertemplate="%{y}: Mittel %{x:.2f} %<extra></extra>"))
    fig.add_trace(go.Scatter(x=maxes, y=labels, mode="markers", marker=dict(symbol="diamond", color=C.COLOR_SEP, size=9), name="größter Fall",
                             hovertemplate="%{y}: größter Fall %{x:.1f} %<extra></extra>"))
    fig.update_layout(title=title, xaxis_title="Verlust in % des wahren Optimums")
    fig.update_xaxes(range=[0, max(max(maxes), 1.0) * 1.2])
    return _fixed(fig, 70 + 34 * len(items))
