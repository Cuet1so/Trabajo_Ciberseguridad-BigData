"""Figuras de presentación: solo leen datos ya calculados del experimento."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from bi_metrics import PERIOD_NAMES, PROFILE_NAMES
from config import GATEWAYS
from ui_theme import BG, CLUSTER_COLORS, FONT, FONT_NUM, GATEWAY_COLORS, INK, SURFACE, TEXT, chart_style

# Hitos del flujo: ajuste inicial, mitad del experimento y final.
MILESTONES = (300, 3000, 6000)


def _morris_timeline(fig: go.Figure, history: pd.DataFrame, ticks: int) -> None:
    chart_style(fig, height=350)
    # Marcadores solo en los hitos 300, 3.000 y 6.000 (el primero también cuando aún no hay segmento).
    events = history["eventos"] if "eventos" in history else pd.Series(range(len(history)))
    sizes = [8 if (i == 0 or e in MILESTONES) else 0 for i, e in enumerate(events)]
    fig.update_traces(mode="lines+markers", marker={"size": sizes, "line": {"color": BG, "width": 2}})
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(type="date", tickformat="%d/%m\n%H:%M", nticks=ticks, tickangle=0,
                     unifiedhovertitle_text="<b>%{x|%d/%m/%Y · %H:%M}</b>")
    if len(history) == 1:
        fig.update_xaxes(tickmode="array", tickvals=history.instante)


def morris_evolution(history: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for gateway in GATEWAYS:
        for prefix, title, dash in (("real", "exacto", "solid"), ("morris", "Morris", "dot")):
            fig.add_trace(go.Scatter(x=history.instante, y=history[f"{prefix}_{gateway}"],
                                    name=f"{gateway} {title}", line={"color": GATEWAY_COLORS[gateway], "dash": dash, "width": 2},
                                    hovertemplate="%{fullData.name} · %{y:,.0f} intentos<extra></extra>"))
    _morris_timeline(fig, history, ticks=4)
    fig.update_yaxes(title="Intentos fallidos acumulados", tickformat=",.0f")
    return fig


def morris_error(history: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for gateway in GATEWAYS:
        exact = history[f"real_{gateway}"]
        relative = 100*(history[f"morris_{gateway}"]-exact).abs().div(exact.where(exact.ne(0))).fillna(0)
        fig.add_trace(go.Scatter(x=history.instante, y=relative, name=gateway,
                                line={"color": GATEWAY_COLORS[gateway], "width": 2},
                                hovertemplate="%{fullData.name} · %{y:.2f}\u00a0%<extra></extra>"))
    _morris_timeline(fig, history, ticks=4)
    fig.update_yaxes(title="Error relativo absoluto (%)", rangemode="tozero", ticksuffix="\u00a0%")
    return fig


def umap_map(points: pd.DataFrame, all_points: pd.DataFrame, centers: np.ndarray | None, groups: list[int]) -> go.Figure:
    data = points.copy()
    data["grupo"] = data.cluster.astype(str)
    data["fase"] = np.where(data.id <= 300, "Ajuste inicial", "Transformación posterior")
    data["perfil_visible"] = data.perfil.map(PROFILE_NAMES)
    fig = px.scatter(data, x="umap_x", y="umap_y", color="grupo", symbol="grupo",
                     symbol_map={"0": "circle", "1": "diamond", "2": "square"},
                     color_discrete_map=CLUSTER_COLORS, category_orders={"grupo": ["0", "1", "2"]},
                     custom_data=["id", "instante", "pasarela", "fallos", "cuentas", "ips_origen", "cluster", "fase", "perfil", "perfil_visible"],
                     render_mode="webgl", opacity=.65)
    fig.update_traces(marker={"size": 5, "line": {"width": 0}}, hovertemplate=(
        "<b>%{customdata[2]} · Grupo %{customdata[6]}</b><br>"
        "Instante · %{customdata[1]|%d/%m/%Y %H:%M}<br>"
        "Fallos/min · <b>%{customdata[3]}</b><br>Cuentas/min · <b>%{customdata[4]}</b><br>"
        "IP/min · <b>%{customdata[5]}</b><br>"
        "ID %{customdata[0]} · %{customdata[7]}<br>Perfil simulado · %{customdata[9]}<extra></extra>"))
    for trace in fig.data:
        trace.name = f"Grupo {trace.name}"
    if centers is not None:
        for group in groups:
            xy = centers[group]
            # Marcador en la capa WebGL; la etiqueta se dibuja como anotación con fondo
            # para que siga legible sobre la nube de puntos.
            fig.add_trace(go.Scattergl(x=[xy[0]], y=[xy[1]], name=f"Centroide {group}", mode="markers",
                                      text=[f"C{group}"],
                                      marker={"symbol": "x", "size": 14, "color": INK, "line": {"color": BG, "width": 2}},
                                      showlegend=False, hovertemplate=f"<b>Centroide {group}</b><br>Fijo desde el evento 300<br>UMAP 1: %{{x:.3f}}<br>UMAP 2: %{{y:.3f}}<extra></extra>"))
            fig.add_annotation(x=xy[0], y=xy[1], text=f"<b>C{group}</b>", showarrow=True, arrowhead=0, arrowwidth=1,
                               arrowcolor="rgba(248,250,252,0.7)", ax=22, ay=-22, font={"color": INK, "size": 13, "family": FONT_NUM},
                               bgcolor="rgba(14,21,37,0.92)", bordercolor="rgba(148,163,184,0.5)", borderwidth=1, borderpad=4)
    chart_style(fig, height=440)
    fig.update_layout(xaxis_title="UMAP 1", yaxis_title="UMAP 2", legend={"title": None, "itemsizing": "constant"})
    # El plano mantiene los mismos límites al cambiar los filtros; no se recalcula UMAP.
    for feature, axis in (("umap_x", "xaxis"), ("umap_y", "yaxis")):
        low, high = float(all_points[feature].min()), float(all_points[feature].max())
        if centers is not None:
            values = centers[:, 0 if feature == "umap_x" else 1]
            low, high = min(low, float(values.min())), max(high, float(values.max()))
        pad = max((high-low)*.12, .5)
        fig.update_layout(**{axis: {"range": [low-pad, high+pad]}})
    return fig


def profile_heatmap(cross: pd.DataFrame) -> go.Figure:
    profiles = [PROFILE_NAMES[p] for p in cross.columns]
    fig = go.Figure(go.Heatmap(z=cross.to_numpy(), x=profiles,
                              y=[f"Grupo {int(c)}" for c in cross.index], zmin=0, zmax=100,
                              # Secuencial de un solo tono en modo oscuro: más claro = mayor porcentaje.
                              colorscale=[[0, "#1B2742"], [.5, "#1E4FD0"], [1, "#7DD3FC"]],
                              texttemplate="%{z:.1f}\u00a0%", textfont={"size": 13, "family": FONT_NUM}, showscale=False,
                              xgap=5, ygap=5, hovertemplate="%{y}<br>%{x}: %{z:.2f}\u00a0% del grupo<extra></extra>"))
    chart_style(fig, height=250, legend=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont={"family": FONT, "size": 12})
    fig.update_xaxes(tickmode="array", tickvals=profiles, ticktext=[name.replace(" ", "<br>", 1) for name in profiles],
                     tickangle=0, tickfont={"size": 12})
    return fig


def group_distribution(stats: pd.DataFrame) -> go.Figure:
    labels = [f"{g} · {'1.ª' if p.startswith('Antes') else '2.ª'}" for g, p in zip(stats.pasarela, stats.mitad, strict=True)]
    fig = go.Figure()
    for cluster in range(3):
        values = stats[f"porcentaje_grupo_{cluster}"]
        fig.add_trace(go.Bar(x=values, y=labels, name=f"Grupo {cluster}", orientation="h",
                            marker={"color": CLUSTER_COLORS[str(cluster)], "line": {"color": SURFACE, "width": 2}},
                            texttemplate="%{x:.1f}\u00a0%", textposition="inside",
                            insidetextfont={"color": BG, "size": 12, "family": FONT_NUM},
                            insidetextanchor="middle", customdata=stats.minutos.to_numpy(),
                            hovertemplate="%{y}<br>%{x:.2f}\u00a0% · %{customdata} resúmenes<extra>%{fullData.name}</extra>"))
    chart_style(fig, height=280)
    fig.update_layout(barmode="stack", bargap=.36, uniformtext={"minsize": 10, "mode": "hide"})
    fig.update_xaxes(range=[0, 100], ticksuffix="\u00a0%", showgrid=True, gridcolor="rgba(148,163,184,0.10)", title=None,
                     tickfont={"family": FONT_NUM, "size": 11})
    fig.update_yaxes(autorange="reversed", showgrid=False, title=None, tickfont={"family": FONT, "size": 12})
    return fig


def before_after(stats: pd.DataFrame, metric: str, unit: str) -> go.Figure:
    fig = go.Figure()
    for gateway in GATEWAYS:
        subset = stats[stats.pasarela == gateway]
        fig.add_trace(go.Bar(x=subset.mitad.map(PERIOD_NAMES), y=subset[metric], name=gateway,
                            marker={"color": GATEWAY_COLORS[gateway], "cornerradius": 3},
                            texttemplate="%{y:.2f}", textposition="outside", cliponaxis=False,
                            outsidetextfont={"color": TEXT, "family": FONT_NUM, "size": 12},
                            hovertemplate=f"%{{x}}<br>%{{y:.3f}} {unit}<extra>{gateway}</extra>"))
    chart_style(fig, height=300)
    fig.update_layout(barmode="group", bargap=.38, bargroupgap=.08, yaxis_title=unit)
    fig.update_yaxes(range=[0, max(float(stats[metric].max())*1.24, 1)])
    fig.update_xaxes(tickfont={"family": FONT, "size": 12})
    return fig
