"""Tres vistas de análisis. La presentación consume las mismas cifras que la defensa."""
from __future__ import annotations

from html import escape
from math import isfinite
from typing import TYPE_CHECKING, TypeAlias
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import bi_charts as charts
from bi_metrics import DashboardData, Kpi, PERIOD_NAMES, PROFILE_NAMES, build_dashboard_data, filter_points, number
from config import CONFIG, GATEWAYS, PROFILES
from ui_runtime import remember_view
from report import cluster_characterization, morris_metrics
from ui_theme import (AMBER, BLUE, CLUSTER_COLORS, GATEWAY_COLORS, SUBTLE, card_head, chart_style, insight,
                      kpi_grid, plot, section, swatch)

if TYPE_CHECKING:
    from pipeline import StreamingExperiment
    from review import ReviewedRun

Run: TypeAlias = "StreamingExperiment | ReviewedRun"
TABS = ["Fallos y Morris", "Mapa UMAP y grupos", "Antes y después"]
LABELS = {"pasarela": "Pasarela", "mitad": "Periodo", "minutos": "Resúmenes", "cluster": "Grupo",
          "eventos": "Resúmenes", "accesos_medios": "Correctos/min", "fallos_medios": "Fallos/min",
          "cuentas_medias": "Cuentas/min", "ips_medias": "IP/min", "interpretacion": "Predominio observado"}


def _data(exp: Run) -> DashboardData:
    # Los filtros no vuelven a leer los CSV ni a recalcular agregados completos.
    # Un nuevo lote, una nueva simulación o una recarga de revisión invalidan la copia.
    token = (id(exp), str(exp.output_dir), exp.event_count)
    cached = st.session_state.get("dashboard_snapshot")
    if cached is None or cached[0] != token:
        cached = (token, build_dashboard_data(exp.from_csv(), exp.snapshot()))
        st.session_state.dashboard_snapshot = cached
    return cached[1]


def _table(frame: pd.DataFrame, *, decimals: int = 2, key: str | None = None) -> None:
    """Formato español con valores numéricos preservados para ordenar/exportar."""
    data = frame.rename(columns=LABELS).copy()
    if "Periodo" in data:
        data["Periodo"] = data.Periodo.replace(PERIOD_NAMES)
    numeric = data.select_dtypes(include="number").columns
    formats = {col: (lambda x, d=0 if col in ("Grupo", "Resúmenes", "Registro", "Valor c") else decimals: number(x, d)) for col in numeric}
    st.dataframe(data.style.format(formats), hide_index=True, width="stretch", key=key)


def render_overview(data: DashboardData) -> None:
    if data.comparison_ready:
        accounts = data.change("Cobalto", "cuentas_medias")
        failures = data.change("Cobalto", "fallos_medios")
        did = data.accounts_did
        cards = [
            Kpi("Cuentas en Cobalto", number(accounts.after, 2), "Media/min",
                f"Media 2.ª mitad · antes: {number(accounts.before, 2)} cuentas distintas/min",
                "Media de cuentas distintas afectadas por minuto en la segunda mitad; variación frente a la primera.",
                f"{number(accounts.percentage, 1, signed=True)} %", _trend(accounts.difference), "alert", BLUE),
            Kpi("Fallos en Cobalto", number(failures.after, 2), "Media/min",
                f"Media 2.ª mitad · antes: {number(failures.before, 2)} intentos fallidos/min",
                "Media de intentos fallidos por minuto. Cada periodo contiene 1.500 resúmenes de Cobalto.",
                f"{number(failures.percentage, 2, signed=True)} %", _trend(failures.difference), "neutral", BLUE),
            Kpi("Cambio frente a Ámbar", number(did, 3, signed=True), "Definitivo",
                "Comparación definitiva · diferencia en diferencias de cuentas/min",
                "Cambio de cuentas en Cobalto menos el cambio de cuentas en Ámbar, que conserva su distribución.",
                accent="#0F172A"),
            Kpi("Eventos analizados", number(len(data.points)), "Acumulado",
                "Acumulado · 3.000 resúmenes por pasarela · 3 grupos",
                "Cada evento es un resumen por minuto y pasarela; hay dos resúmenes por minuto simulado.", accent="#64748B"),
        ]
        insight("Comparación final: alcance sobre las cuentas y volumen de fallos",
                f"Cobalto cambia {number(accounts.difference, 3, signed=True)} cuentas/min "
                f"({number(accounts.percentage, 2, signed=True)} %), frente a {number(failures.difference, 3, signed=True)} fallos/min. "
                "Comparar volumen y alcance permite interpretar el comportamiento.", lead=True)
    else:
        # Medias de lo ya recibido: provisionales y sin comparar mitades incompletas.
        observed = data.raw.groupby("pasarela").agg(cuentas=("cuentas", "mean"), resumenes=("id", "size"))
        cards = [
            Kpi("Cuentas en Ámbar", number(observed.loc["Ámbar", "cuentas"], 2), "Provisional",
                f"Media provisional · {number(observed.loc['Ámbar', 'resumenes'])} resúmenes · referencia",
                "Cuentas distintas afectadas por minuto, promediadas sobre los resúmenes ya recibidos de Ámbar.", accent=AMBER),
            Kpi("Cuentas en Cobalto", number(observed.loc["Cobalto", "cuentas"], 2), "Provisional",
                f"Media provisional · {number(observed.loc['Cobalto', 'resumenes'])} resúmenes · bajo observación",
                "Cuentas distintas afectadas por minuto, promediadas sobre los resúmenes ya recibidos de Cobalto.", accent=BLUE),
            Kpi("Intentos fallidos", number(data.raw.fallos.sum()), "Acumulado", "Acumulado exacto · suma de ambos CSV",
                "Total de intentos fallidos recibidos, no número de resúmenes.", accent="#0F172A"),
            Kpi("Puntos proyectados", number(data.points.cluster.notna().sum()), "Acumulado",
                "Acumulado · UMAP 2D con el ajuste inicial", "300 eventos iniciales y transformación posterior sin reentrenar.",
                accent="#64748B"),
        ]
        insight("Resultados provisionales", "La comparación antes/después aparece al completar los 6.000 eventos "
                "(1.500 resúmenes por pasarela y mitad). Mientras tanto, las medias usan solo lo ya recibido.", lead=True)
    kpi_grid(cards)


def _trend(value: float) -> str:
    return "up" if value > 0 else "down" if value < 0 else "flat"


def render_morris(exp: Run, data: DashboardData) -> None:
    section("¿Cuántos intentos fallidos se han recibido?",
            "El CSV da el total exacto. Morris lo aproxima con ocho registros por pasarela; cada resumen puede contener muchos fallos.")
    errors = {}
    for gateway, column in zip(GATEWAYS, st.columns(2), strict=True):
        exact = int(data.raw.loc[data.raw.pasarela == gateway, "fallos"].sum())
        m = morris_metrics(exact, exp.morris.estimate(gateway))
        errors[gateway] = m
        with column, st.container(border=True, key=f"card_morris_{gateway}"):
            card_head(gateway, "Referencia estable" if gateway == "Ámbar" else "Pasarela bajo observación")
            kpi_grid([
                Kpi("Fallos exactos", number(exact), "Acumulado", "Suma del CSV de esta pasarela, en intentos.",
                    "Suma de fallos del CSV de esta pasarela, en intentos.", accent=GATEWAY_COLORS[gateway]),
                Kpi("Estimación Morris", number(m["estimacion_morris"]), "Acumulado",
                    f"Error absoluto: {number(m['error_absoluto'])} intentos · relativo: {number(m['error_relativo_porcentaje'], 2)} %",
                    "Media de ocho estimaciones 2^c−1; diferencia con signo = estimación menos exacto.",
                    f"{number(m['diferencia_con_signo'], signed=True)} vs. CSV", _trend(m["diferencia_con_signo"]), "neutral",
                    GATEWAY_COLORS[gateway]),
            ], columns=2)
    left, right = st.columns([1.55, 1])
    history = pd.DataFrame(exp.history)
    with left, st.container(border=True, key="card_volume"):
        card_head("Volumen acumulado", "Línea continua: CSV exacto · punteada: estimación Morris",
                  "Cada punto es el total acumulado tras un lote. Morris solo guarda ocho exponentes por pasarela.")
        plot(charts.morris_evolution(history), "morris_chart")
        insight("Lectura rápida", "Morris sigue la forma de la curva exacta con muy poca memoria: "
                + "; ".join(f"{g} {number(m['diferencia_con_signo'], signed=True)} intentos" for g, m in errors.items())
                + " frente al CSV en este evento.")
    with right, st.container(border=True, key="card_precision"):
        card_head("Precisión de la estimación", "Error absoluto respecto al CSV, en porcentaje",
                  "Menor porcentaje significa menor error. El error de Morris es aleatorio: puede crecer o reducirse con nuevos lotes.")
        plot(charts.morris_error(history), "morris_error_chart")
        worst = max(errors, key=lambda g: errors[g]["error_relativo_porcentaje"])
        insight("Lectura rápida", f"Mayor error actual: {worst}, {number(errors[worst]['error_relativo_porcentaje'], 2)} %. "
                "Con ocho registros la varianza baja, pero no desaparece.")
    panel = st.expander("Cómo funciona Morris · inspeccionar los ocho registros", key="registers_open", on_change="rerun")
    if panel.open:
        with panel:
            st.write("Cada intento fallido produce un sorteo independiente por registro. Si **u < 2⁻ᶜ**, "
                     "el registro aumenta. La media de **ocho estimaciones 2ᶜ − 1** reduce la varianza, pero no elimina el error aleatorio.")
            rows = [{"Pasarela": g, "Registro": i+1, "Valor c": c, "Estimación individual": 2**c-1}
                    for g in GATEWAYS for i, c in enumerate(exp.morris.counters[g].registers)]
            registers = pd.DataFrame(rows)
            a, b = st.columns([1, 1.3])
            with a:
                _table(registers, decimals=0)
            with b:
                fig = px.bar(registers, x="Registro", y="Estimación individual", color="Pasarela", barmode="group", color_discrete_map=GATEWAY_COLORS)
                fig.update_traces(marker={"cornerradius": 3, "line": {"color": "white", "width": 1}})
                plot(chart_style(fig, height=360), "registers_chart")


def _reset_filters() -> None:
    st.session_state.gateway_filter = "Ambas"
    st.session_state.period_filter = "Completo"
    st.session_state.group_filter = [0, 1, 2]
    st.session_state.resetting_map_filters = True
    st.session_state.source_filter = "Todos"


def render_map(exp: Run, data: DashboardData) -> None:
    section("¿Qué patrones de actividad aparecen?",
            "Cada punto es un resumen. El color identifica su grupo K-means; las cruces C0, C1 y C2 son los centroides fijos.")
    with st.container(border=True, key="card_filters"):
        a, b, c, d = st.columns([1, 1, 1.3, .7], vertical_alignment="bottom")
        gateway = a.selectbox("Pasarela", ["Ambas", *GATEWAYS], key="gateway_filter", persist_state="session", on_change="rerun")
        period = b.selectbox("Periodo", ["Completo", "Primera mitad", "Segunda mitad"], key="period_filter", persist_state="session", on_change="rerun")
        # El valor inicial explícito también se conserva al remontar el widget
        # tras cambiar de modo. En el callback la selección ya viene del estado.
        resetting = st.session_state.pop("resetting_map_filters", False)
        groups = c.multiselect("Grupos K-means", [0, 1, 2], default=None if resetting else [0, 1, 2], key="group_filter", persist_state="session", on_change="rerun")
        d.button("Restablecer", key="reset_filters", on_click=_reset_filters, width="stretch", help="Mostrar ambas pasarelas, todo el periodo y los tres grupos.")
        selected = filter_points(data.points, gateway, period, groups)
        source = st.selectbox("Origen de la proyección", ["Todos", "Ajuste inicial (1–300)", "Transformados (301–6000)"],
                              key="source_filter", persist_state="session", on_change="rerun",
                              help="Filtra los puntos visibles; no cambia los modelos ni sus coordenadas.")
        if source != "Todos":
            selected = selected[selected.id.le(300) if source.startswith("Ajuste") else selected.id.gt(300)]
        trained = int(selected.id.le(300).sum())
        st.caption(f"{number(len(selected))} puntos seleccionados de {number(len(data.points))} · "
                   f"{number(trained)} de ajuste inicial · {number(len(selected)-trained)} transformados después")
    main, aside = st.columns([2.1, 1])
    with main, st.container(border=True, key="card_map"):
        card_head("Mapa UMAP 2D", "Resúmenes coloreados por grupo K-means; la forma repite el grupo para no depender del color",
                  "UMAP se ajustó con los ID 1–300 y proyecta el resto con transform. Las distancias en el plano no tienen unidades.")
        figure = charts.umap_map(selected, data.points, exp.centroids, groups)
        figure.update_layout(uirevision=f"{exp.output_dir}:umap")
        with st.expander("Encuadre persistente del mapa"):
            st.caption("El zoom de arrastre puede restablecerse al filtrar. Fija aquí los límites para conservar la misma zona durante la sesión.")
            fixed = st.checkbox("Fijar límites de los ejes", key="fixed_map_bounds", persist_state="session")
            limits = []
            for axis, label in (("xaxis", "UMAP 1"), ("yaxis", "UMAP 2")):
                low, high = figure.layout[axis].range
                left, right = st.columns(2)
                minimum = left.number_input(f"{label} · mínimo", value=float(low), key=f"map_{axis}_min", persist_state="session")
                maximum = right.number_input(f"{label} · máximo", value=float(high), key=f"map_{axis}_max", persist_state="session")
                limits.append((axis, minimum, maximum))
            valid = all(isfinite(lo) and isfinite(hi) and lo < hi for _, lo, hi in limits)
            if fixed and valid:
                for axis, minimum, maximum in limits:
                    figure.update_layout(**{axis: {"range": [minimum, maximum], "autorange": False}})
            elif fixed:
                st.warning("Cada mínimo debe ser menor que su máximo y ambos deben ser finitos. Se muestra el plano completo.")
        plot(figure, "umap_chart")
        st.caption("UMAP 1 y 2 no tienen unidades físicas. Los límites del plano se conservan al filtrar; los modelos no se vuelven a entrenar.")
    with aside, st.container(border=True, key="card_selection"):
        card_head("Lectura de la selección", "Medias por grupo de los puntos visibles",
                  "Se calcula después de agrupar: el perfil simulado no entra en UMAP ni en K-means.")
        if selected.empty:
            st.info("No hay eventos en la selección actual. Amplía los filtros o pulsa Restablecer.")
            chars, cross = pd.DataFrame(), pd.DataFrame()
        else:
            chars, cross = cluster_characterization(selected)
            for row in chars.itertuples():
                majority = cross.loc[row.cluster].idxmax()
                st.markdown(f'<div class="cd-group" style="--c:{CLUSTER_COLORS[str(row.cluster)]}">'
                            f'<div class="cd-group-name">{swatch(CLUSTER_COLORS[str(row.cluster)], f"Grupo {row.cluster}")} · {number(row.eventos)} resúmenes</div>'
                            f'<div class="cd-group-value">{number(row.cuentas_medias, 2)}<small>cuentas/min</small></div>'
                            f'<div class="cd-group-body">{number(row.fallos_medios, 2)} fallos/min · {number(row.ips_medias, 2)} IP/min<br>'
                            f'{escape(PROFILE_NAMES[majority])}: {number(float(cross.loc[row.cluster].max()), 1)} % del grupo</div></div>', unsafe_allow_html=True)
            st.caption("Descripción calculada después de agrupar. Los ID de grupo no tienen un significado prefijado.")
    a, b = st.columns(2)
    with a, st.container(border=True, key="card_profiles"):
        card_head("¿Coinciden grupos y perfiles?", "Selección actual · porcentaje de cada perfil dentro de su grupo",
                  "El perfil simulado solo se usa para auditar los grupos después de formarlos.")
        if not cross.empty:
            plot(charts.profile_heatmap(cross), "profile_heatmap")
            best = cross.max(axis=1)
            insight("Lectura rápida", " · ".join(f"Grupo {int(g)}: {PROFILE_NAMES[cross.loc[g].idxmax()]} {number(float(best[g]), 1)} %"
                                                 for g in cross.index))
        else:
            st.info("Selecciona puntos para contrastar los perfiles.")
    with b, st.container(border=True, key="card_distribution"):
        card_head("Distribución de los grupos", "Todos los eventos recibidos · 1.ª y 2.ª mitad por pasarela",
                  "Cada barra suma 100 %. Con la ejecución completa, cada barra resume 1.500 resúmenes.")
        plot(charts.group_distribution(data.periods), "map_group_distribution")
        shift = _largest_shift(data)
        if shift:
            insight("Lectura rápida", shift)
        if not data.comparison_ready:
            st.caption("Frecuencias provisionales: los periodos todavía no están completos.")
    with st.expander("Medias por grupo y protocolo de entrenamiento"):
        if not chars.empty:
            _table(chars.drop(columns="interpretacion"), decimals=3)
        st.write("**4 medidas → StandardScaler → UMAP 2D → K-means (k=3).** Los ID 1–300 "
                 "(150 por pasarela) ajustan los tres modelos una sola vez. Los siguientes usan transform y predict. "
                 "ID, instante, pasarela y perfil quedan fuera del vector de aprendizaje.")
    st.caption("El perfil simulado sirve solo para auditoría posterior. Un grupo describe patrones de acceso; por sí solo no demuestra un ataque real.")


def _largest_shift(data: DashboardData) -> str:
    """Mayor cambio de frecuencia de un grupo en Cobalto entre mitades (solo con periodos completos)."""
    if not data.comparison_ready:
        return ""
    cobalt = data.periods[data.periods.pasarela == "Cobalto"].set_index("mitad")
    if len(cobalt) != 2:
        return ""
    first, second = cobalt.iloc[0], cobalt.iloc[1]
    group = max(range(3), key=lambda g: abs(second[f"porcentaje_grupo_{g}"] - first[f"porcentaje_grupo_{g}"]))
    return (f"En Cobalto, el Grupo {group} pasa de {number(first[f'porcentaje_grupo_{group}'], 2)} % "
            f"a {number(second[f'porcentaje_grupo_{group}'], 2)} % de los resúmenes entre la primera y la segunda mitad.")


def render_detection(exp: Run, data: DashboardData) -> None:
    panel = st.expander("Detección de cambios de comportamiento · análisis exploratorio", key="detection_open", on_change="rerun")
    if panel.open:
        with panel:
            detector, cfg = exp.detector, exp.detector.config
            found = detector.first_detection
            st.caption(f"Media móvil de {cfg.window} resúmenes por pasarela · referencia: primeros {cfg.baseline_events} observados · evaluación cada {cfg.stride} minutos")
            if found:
                when = pd.Timestamp(found["instante"]).strftime("%d/%m/%Y %H:%M")
                st.warning(f"Cambio observado · Primera alerta en el ID {number(found['id'])} · {when}. "
                           "Indica un cambio de comportamiento que conviene investigar, no un incidente confirmado.")
                a, b, c = st.columns(3)
                a.metric("Cobalto en la detección", number(found["cuentas_Cobalto"], 2), help="Cuentas distintas/min en la ventana de detección.")
                b.metric("Aumento sobre referencia", number(found["aumento_cobalto"], 2, signed=True))
                c.metric("Aumento frente a Ámbar", number(found["diferencia_control"], 2, signed=True))
            elif len(detector.baseline) < 2:
                st.info("Construyendo la referencia con datos ya observados.")
            else:
                st.info("Sin cambio persistente detectado con este criterio. Esto no demuestra un comportamiento normal.")
            history = pd.DataFrame(detector.history)
            # Solo referencia visual del diseño del simulador: el detector no recibe este dato.
            change_id = CONFIG.change_event + 1
            known = data.raw.loc[data.raw.id.eq(change_id), "instante"]
            known_at = str(known.iloc[0]) if not known.empty else None
            if not history.empty:
                for column, metric, unit in zip(st.columns(2), ("cuentas", "fallos"), ("Cuentas distintas/min", "Fallos/min"), strict=True):
                    with column:
                        fig = go.Figure()
                        for gateway in GATEWAYS:
                            fig.add_trace(go.Scatter(x=history.instante, y=history[f"{metric}_{gateway}"], name=gateway,
                                                     line={"color": GATEWAY_COLORS[gateway], "width": 2}))
                            if metric == "cuentas" and gateway in detector.baseline:
                                part = history[history.minuto >= cfg.baseline_events]
                                fig.add_trace(go.Scatter(x=part.instante, y=[detector.baseline[gateway]]*len(part),
                                                         name=f"Referencia {gateway}", line={"color": GATEWAY_COLORS[gateway], "dash": "dot", "width": 1.5}))
                        marks = []
                        if known_at:
                            marks.append((known_at, f"Cambio programado · ID {number(change_id)}", SUBTLE, "dot", 1.0))
                        if found:
                            marks.append((found["instante"], f"Primera alerta · ID {number(found['id'])}", "#B91C1C", "dash", .86))
                        for x, label, color, dash, height in marks:
                            fig.add_shape(type="line", x0=x, x1=x, y0=0, y1=1, yref="paper", line={"color": color, "dash": dash, "width": 2})
                            fig.add_annotation(x=x, y=height, yref="paper", text=label, showarrow=False, xanchor="left", xshift=4,
                                               font={"color": color, "size": 12}, bgcolor="rgba(255,255,255,.94)",
                                               bordercolor=color, borderwidth=1, borderpad=3)
                        chart_style(fig, height=320)
                        fig.update_layout(yaxis_title=unit, hovermode="x unified")
                        fig.update_xaxes(type="date", tickformat="%d/%m\n%H:%M", nticks=4)
                        plot(fig, f"change_{metric}")
            if known_at:
                st.caption(f"Línea gris punteada: cambio programado en el simulador a partir del ID {number(change_id)}, "
                           "dibujado solo como referencia. Línea roja discontinua: primera alerta del detector, que no conoce ese ID.")
            st.caption(f"Criterio: aumento Cobalto ≥ max({number(cfg.min_increase, 1)} cuentas/min, "
                       f"{number(100*cfg.relative_increase)} % de su referencia), y aumento diferencial frente a Ámbar "
                       f"≥ {number(cfg.min_control_gap, 1)} cuentas/min durante {cfg.persistence} ventanas consecutivas. "
                       "No utiliza datos futuros ni conoce el evento del cambio. Las ventanas se solapan; esta heurística no prueba un incidente.")


def render_spread_check(data: DashboardData) -> None:
    """Contrasta el grupo que más fallos repartidos contiene con el perfil sorteado.

    El grupo se identifica después de agrupar, a partir de la composición observada;
    el perfil nunca entra en el vector de UMAP/K-means.
    """
    composition = data.correspondence.get("fallos_repartidos")
    if composition is None or composition.empty:
        return
    group = int(composition.idxmax())
    table = data.periods[["pasarela", "mitad"]].copy()
    table["Grupo detectado (%)"] = data.periods[f"porcentaje_grupo_{group}"]
    table["Perfil fallos repartidos (%)"] = data.periods["porcentaje_fallos_repartidos"]
    table["Diferencia (p. p.)"] = table["Grupo detectado (%)"] - table["Perfil fallos repartidos (%)"]
    st.markdown(f"**Contraste: Grupo {group} frente al perfil «Fallos repartidos»**")
    st.caption(f"El Grupo {group} es el de mayor proporción de resúmenes con perfil «Fallos repartidos» "
               f"({number(float(composition.max()), 1)} % del grupo). Diferencia en puntos porcentuales.")
    _table(table)


def render_comparison(exp: Run, data: DashboardData) -> None:
    section("¿Cambió el volumen o cambió el alcance?",
            "Primera mitad: ID 1–3.000 · segunda mitad: ID 3.001–6.000 · 1.500 resúmenes en cada barra")
    if not data.comparison_ready:
        st.info("La comparación final estará disponible al completar 6.000 eventos: requiere exactamente 1.500 resúmenes por pasarela y mitad.")
        render_detection(exp, data)
        return
    for column, metric, title, caption, unit in zip(st.columns(2), ("cuentas_medias", "fallos_medios"),
            ("El alcance sobre las cuentas", "El volumen de intentos fallidos"),
            ("Cuentas distintas afectadas por minuto", "Mismo rango de fallos en los dos perfiles de muchos fallos"),
            ("Cuentas/min", "Fallos/min"), strict=True):
        with column, st.container(border=True, key=f"card_comparison_{metric}"):
            card_head(title, caption, "Media por minuto de 1.500 resúmenes en cada barra. Ámbar actúa como referencia sin cambio programado.")
            plot(charts.before_after(data.periods, metric, unit), f"before_after_{metric}")
            cobalt, amber = data.change("Cobalto", metric), data.change("Ámbar", metric)
            insight("Lectura rápida", f"Cobalto {number(cobalt.difference, 3, signed=True)} {unit.lower()} "
                    f"({number(cobalt.percentage, 2, signed=True)} %); Ámbar {number(amber.difference, 3, signed=True)} "
                    f"({number(amber.percentage, 2, signed=True)} %).",
                    tone="#B91C1C" if metric == "cuentas_medias" else BLUE)
    with st.container(border=True, key="card_evidence"):
        card_head("De los patrones a la evidencia",
                  "Frecuencia de cada grupo K-means · porcentajes calculados sobre 1.500 resúmenes por barra",
                  "Los perfiles simulados se comparan con los grupos solo después de agrupar.")
        plot(charts.group_distribution(data.periods), "before_after_distribution")
        insight("Lectura rápida", _largest_shift(data))
        x, y = st.columns(2)
        for column, columns, title in ((x, [f"porcentaje_grupo_{i}" for i in range(3)], "Grupos detectados (%)"),
                                      (y, [f"porcentaje_{p}" for p in PROFILES], "Perfiles simulados (%)")):
            with column:
                st.markdown(f"**{title}**")
                names = {f"porcentaje_grupo_{i}": f"Grupo {i}" for i in range(3)} | {f"porcentaje_{p}": PROFILE_NAMES[p] for p in PROFILES}
                _table(data.periods[["pasarela", "mitad", *columns]].rename(columns=names))
        render_spread_check(data)
    c, a = data.change("Cobalto", "cuentas_medias"), data.change("Ámbar", "cuentas_medias")
    f, af = data.change("Cobalto", "fallos_medios"), data.change("Ámbar", "fallos_medios")
    left, right = st.columns([1, 1.7])
    with left:
        kpi_grid([Kpi("Diferencia en diferencias · cuentas/min", number(data.accounts_did, 3, signed=True), "Definitivo",
                      f"Cambio Cobalto: {number(c.difference, 3, signed=True)} · Cambio Ámbar: {number(a.difference, 3, signed=True)}",
                      "(Cobalto después − antes) − (Ámbar después − antes). Comparación descriptiva del experimento.",
                      accent="#0F172A")], columns=1)
    with right, st.container(border=True, key="card_conclusion"):
        card_head("Conclusión para la defensa")
        st.write(f"**Cobalto pasa de {number(c.before, 3)} a {number(c.after, 3)} cuentas/min** "
                 f"({number(c.percentage, 2, signed=True)} %). Ámbar pasa de {number(a.before, 3)} a {number(a.after, 3)}.")
        st.write(f"Los fallos cambian {number(f.difference, 3, signed=True)}/min en Cobalto y "
                 f"{number(af.difference, 3, signed=True)}/min en Ámbar. El diseño mantiene la esperanza de fallos "
                 "en 32,8/min; observar solo ese volumen no identifica el cambio de alcance.")
        st.caption("Cuentas distintas por minuto ≠ cuentas únicas de toda la simulación: una misma cuenta puede repetirse en varios minutos. "
                   "Los resultados describen datos sintéticos; confirmar un incidente exigiría investigar los eventos originales.")
    panel = st.expander("Detalle numérico · medias, variaciones e IP de origen", key="details_open", on_change="rerun")
    if panel.open:
        with panel:
            _table(data.periods[["pasarela", "mitad", "minutos", "fallos_medios", "cuentas_medias", "ips_medias"]], decimals=3)
            changes = data.changes.copy()
            changes["metrica"] = changes.metrica.map(LABELS)
            _table(changes.rename(columns={"metrica": "Medida por minuto", "antes": "Antes", "despues": "Después", "diferencia": "Cambio absoluto", "variacion_porcentaje": "Variación (%)"}), decimals=3)
            plot(charts.before_after(data.periods, "ips_medias", "IP distintas/min"), "before_after_ips_medias")
    render_detection(exp, data)


@st.cache_data(show_spinner=False, max_entries=30)
def _download_bytes(path: str, modified_ns: int, size: int) -> bytes:
    """Archivos finales inmutables; ruta, tamaño y modificación invalidan la caché."""
    return Path(path).read_bytes()


def defense_guide_rows(exp: Run, data: DashboardData) -> list[dict[str, str]]:
    """Cinco criterios del enunciado con cifras de esta ejecución; no asigna nota."""
    ml_ready = exp.ml_real and len(data.points) >= 300
    finished = exp.is_finished
    pending = "Disponible al completar 6.000 eventos"
    per_gateway = data.raw.groupby("pasarela")
    rows_by_gateway = per_gateway.size()
    morris = []
    for gateway in GATEWAYS:
        exact = int(per_gateway.fallos.sum().get(gateway, 0))
        m = morris_metrics(exact, exp.morris.estimate(gateway))
        morris.append(f"{gateway}: {number(m['estimacion_morris'])} frente a {number(exact)} exactos "
                      f"({number(m['diferencia_con_signo'], signed=True)}; {number(m['error_relativo_porcentaje'], 2)} %)")
    if ml_ready:
        fitted = int(data.points.id.le(300).sum())
        umap_figure = f"{number(fitted)} de ajuste + {number(len(data.points) - fitted)} transformados sin reentrenar"
        majority = data.correspondence.idxmax(axis=1)
        kmeans_figure = " · ".join(f"G{int(g)}: {PROFILE_NAMES[majority[g]]} {number(float(data.correspondence.loc[g].max()), 1)} %"
                                   for g in data.correspondence.index)
    else:
        umap_figure = kmeans_figure = "Modelo real pendiente de validación"
    if data.comparison_ready:
        c, a = data.change("Cobalto", "cuentas_medias"), data.change("Ámbar", "cuentas_medias")
        defense_figure = (f"Cobalto {number(c.before, 2)} → {number(c.after, 2)} cuentas/min; "
                          f"Ámbar {number(a.difference, 3, signed=True)}; DiD {number(data.accounts_did, 3, signed=True)}")
    else:
        defense_figure = "Comparación final pendiente (requiere 1.500 resúmenes por pasarela y mitad)"
    return [
        {"Criterio (máx. 2 puntos)": "Generación y almacenamiento",
         "Requisito": "6.000 eventos consecutivos; 3.000 filas por CSV; escritura incremental",
         "Evidencia en la ejecución": f"{number(len(data.raw))} filas recibidas en dos CSV",
         "Cifra calculada": " · ".join(f"{g}: {number(int(rows_by_gateway.get(g, 0)))} filas" for g in GATEWAYS),
         "Vista de comprobación": "Barra de progreso", "Descarga asociada": "CSV Ámbar · CSV Cobalto" if finished else pending},
        {"Criterio (máx. 2 puntos)": "Morris y contraste exacto",
         "Requisito": "8 registros por pasarela; RNG separado; media de 2^c − 1 frente a la suma del CSV",
         "Evidencia en la ejecución": "Estimación acumulada, diferencia con signo y error relativo",
         "Cifra calculada": " · ".join(morris),
         "Vista de comprobación": "Fallos y Morris", "Descarga asociada": "Resumen JSON · Informe PDF" if finished else pending},
        {"Criterio (máx. 2 puntos)": "UMAP: proyección de nuevos eventos",
         "Requisito": "Escalador y UMAP 2D ajustados con los ID 1–300; transformación posterior",
         "Evidencia en la ejecución": "Cuatro medidas por resumen; ID, pasarela y perfil fuera del vector",
         "Cifra calculada": umap_figure,
         "Vista de comprobación": "Mapa UMAP y grupos", "Descarga asociada": "Proyecciones CSV" if finished else pending},
        {"Criterio (máx. 2 puntos)": "K-means e interpretación",
         "Requisito": "3 centroides fijos; medias de fallos, cuentas e IP/min; contraste con perfiles",
         "Evidencia en la ejecución": "Perfil mayoritario de cada grupo (auditoría posterior)",
         "Cifra calculada": kmeans_figure,
         "Vista de comprobación": "Mapa UMAP y grupos", "Descarga asociada": "Proyecciones CSV · Resumen JSON" if finished else pending},
        {"Criterio (máx. 2 puntos)": "Dashboard y defensa con cifras",
         "Requisito": "Tres vistas; 4 bloques de 1.500 resúmenes; respuesta cuantificada",
         "Evidencia en la ejecución": "Cuentas y fallos por minuto antes/después; frente a Ámbar",
         "Cifra calculada": defense_figure,
         "Vista de comprobación": "Antes y después", "Descarga asociada": "Informe PDF" if finished else pending},
    ]


def key_questions(data: DashboardData) -> list[tuple[str, str]]:
    """Preguntas de la defensa; las respuestas sobre el cambio salen de las cifras de esta ejecución."""
    pending = "Pendiente: requiere los 6.000 eventos (1.500 resúmenes por pasarela y mitad)."
    rows = [("¿Por qué Morris y no solo el recuento?",
             "Para estimar el volumen con ocho exponentes por pasarela y medir su error frente a la suma exacta del CSV."),
            ("¿Hay fuga de información en el modelo?",
             "El escalador, UMAP y K-means se ajustan con los ID 1–300; los eventos posteriores solo se transforman.")]
    if data.comparison_ready:
        c, f = data.change("Cobalto", "cuentas_medias"), data.change("Cobalto", "fallos_medios")
        rows += [("¿Qué cambia en Cobalto?",
                  f"Cuentas/min: {number(c.before, 2)} → {number(c.after, 2)} ({number(c.percentage, 2, signed=True)} %); "
                  f"fallos/min: {number(f.difference, 3, signed=True)}."),
                 ("¿Para qué sirve Ámbar?",
                  f"Es la referencia: descontando su cambio, la diferencia en diferencias es {number(data.accounts_did, 3, signed=True)} cuentas/min.")]
    else:
        rows += [("¿Qué cambia en Cobalto?", pending), ("¿Para qué sirve Ámbar?", pending)]
    return rows


def render_evidence(exp: Run, data: DashboardData) -> None:
    with st.expander("Guía de defensa · los cinco criterios del enunciado"):
        st.caption("Cifras calculadas en esta ejecución. Cada criterio vale como máximo 2 puntos; esta guía no asigna una calificación.")
        # Tabla HTML con ajuste de línea: las cinco columnas quedan visibles sin desplazarse.
        rows = defense_guide_rows(exp, data)
        head = "".join(f"<th scope='col'>{escape(column)}</th>" for column in rows[0])
        body = "".join("<tr>" + "".join(f"<th scope='row'>{escape(v)}</th>" if i == 0 else f"<td>{escape(v)}</td>"
                                        for i, v in enumerate(row.values())) + "</tr>" for row in rows)
        st.markdown(f'<div class="guide-wrap"><table class="guide"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>',
                    unsafe_allow_html=True)
        st.markdown("**Preguntas clave**")
        st.markdown('<div class="cd-qa">' + "".join(f"<div><b>{escape(q)}</b><span>{escape(a)}</span></div>" for q, a in key_questions(data))
                    + "</div>", unsafe_allow_html=True)
    if exp.is_finished:
        with st.container(border=True, key="card_downloads"):
            card_head("Evidencia descargable", "Ejecución completa: 6.000 eventos, proyección y resultados exportados.",
                      "Archivos sellados de la carpeta de la ejecución; se descargan sin volver a calcular nada.")
            files = [("CSV Ámbar", exp.paths.data / "ambar.csv", "text/csv"),
                     ("CSV Cobalto", exp.paths.data / "cobalto.csv", "text/csv"),
                     ("Resumen JSON", exp.paths.results / "resumen_defensa.json", "application/json"),
                     ("Informe PDF", exp.paths.results / "Informe_Defensa_Tecnica.pdf", "application/pdf"),
                     ("Proyecciones CSV", exp.paths.results / "eventos_proyectados.csv", "text/csv")]
            with st.container(horizontal=True, gap="small", key="downloads_row"):
                for label, path, mime in files:
                    st.download_button(label, _download_bytes(str(path.resolve()), path.stat().st_mtime_ns, path.stat().st_size),
                                       file_name=path.name, mime=mime, width="stretch", on_click="ignore", icon=":material/download:")


def header_detail(exp: Run) -> str:
    """Texto de la cabecera: último ID e instante simulado del último punto proyectado."""
    n = exp.event_count
    if n < 300:
        return "Primera proyección en el evento 300"
    instant = pd.Timestamp(_data(exp).points.iloc[-1].instante).strftime("%d/%m/%Y %H:%M")
    return f"Último ID: {n} · Instante simulado: {instant}"


def render_dashboard(exp: Run) -> None:
    n = exp.event_count
    if n < 300:
        st.info("Primera visualización en el evento 300; después, actualizaciones en 400, 500, …, 6000.")
        return
    data = _data(exp)
    render_overview(data)
    means = data.raw.groupby("pasarela")[["cuentas", "fallos"]].mean()
    st.caption("Medias de todos los minutos observados · " + " · ".join(
        f"{gateway}: {number(means.loc[gateway, 'cuentas'], 2)} cuentas/min y {number(means.loc[gateway, 'fallos'], 2)} fallos/min"
        for gateway in GATEWAYS))
    tabs = st.tabs(TABS, key="dashboard_view", on_change=remember_view)
    for tab, render in zip(tabs, (render_morris, render_map, render_comparison), strict=True):
        if tab.open:
            with tab:
                render(exp, data)
    render_evidence(exp, data)
