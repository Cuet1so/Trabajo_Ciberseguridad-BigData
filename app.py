"""Aplicación local. Arranque: python -m streamlit run app.py [-- --review .]."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import monotonic
from uuid import uuid4

import streamlit as st

from dashboard import header_detail, render_dashboard
from ui_theme import app_header, apply_theme, sidebar_brand
from ui_runtime import UI_LOCK, serialized_ui_operation
from bi_metrics import number
from detection import DetectionConfig
from pipeline import StreamingExperiment
from playback import PlaybackClock
from review import ReviewedRun
from run_catalog import completed_runs

parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--review", type=Path)
args, _ = parser.parse_known_args()

st.set_page_config(page_title="CYBER DATA · Ciberseguridad y Big Data", page_icon=":material/shield:", layout="wide")
apply_theme()
if "clock" not in st.session_state:
    st.session_state.clock = PlaybackClock()
clock: PlaybackClock = st.session_state.clock
st.session_state.setdefault("review_path", str(args.review or Path(".")))


from home import open_reference, render_home

# Estado sin iniciar: vista previa de la arquitectura en lugar de un panel vacío.
PIPELINE_STAGES = (
    ("#38BDF8", "Simulador", "semilla 42", "Un resumen por minuto y pasarela, desde el ID 1."),
    ("#94A3B8", "CSV incremental", "2 × 3.000", "ambar.csv y cobalto.csv crecen con cada lote recibido."),
    ("#CBD5E1", "Morris", "8 registros", "Por pasarela, con un generador aleatorio independiente."),
    ("#2DD4BF", "Escalador + UMAP 2D", "300 → 5.700", "Ajuste único con los ID 1–300; el resto solo se transforma."),
    ("#A78BFA", "K-means", "k = 3", "Centroides fijos; comparación en bloques de 1.500 resúmenes."),
)
PIPELINE_PREVIEW = (
    '<section class="cd-arch" aria-label="Arquitectura del flujo"><h2>Así fluye cada evento hasta el panel</h2>'
    '<p>Al iniciar, el simulador genera los 300 primeros resúmenes y ajusta una sola vez el escalador, UMAP y K-means; '
    'entonces aparecen las tres vistas. Después, cada actualización procesa un lote de 100 eventos.</p><ol class="cd-flow">'
    + "".join(f'<li style="--c:{color}"><div class="st"><i></i><b>{title}</b></div><code>{figure}</code><span>{text}</span></li>'
              for color, title, figure, text in PIPELINE_STAGES)
    + "</ol></section>")
PIPELINE_QUESTIONS = (
    '<div class="cd-qa"><div><b>¿Cuántos fallos?</b><span>Contrasta el recuento exacto de los CSV con los ocho registros Morris.</span></div>'
    '<div><b>¿Qué patrones?</b><span>Explora los puntos UMAP y caracteriza los tres grupos K-means.</span></div>'
    '<div><b>¿Qué ha cambiado?</b><span>Compara cuentas, fallos e IP entre periodos y pasarelas.</span></div></div>')
st.session_state.setdefault("navigation", "Simulación" if args.review or "experiment" in st.session_state else "Inicio")
home_tab, simulation_tab = st.tabs(["Inicio", "Simulación"], key="navigation", on_change="rerun")
if home_tab.open:
    clock.pause()
    with home_tab:
        render_home()
    st.stop()

# Al volver de Inicio, el estado de las pestañas internas sigue disponible.
st.session_state.setdefault("dashboard_view", st.session_state.get("last_dashboard_view", "Fallos y Morris"))

with simulation_tab:

    @serialized_ui_operation
    def start() -> None:
        old = st.session_state.get("experiment")
        root = Path(st.session_state.get("runs_directory", "ejecuciones")) / uuid4().hex[:12]
        cfg = DetectionConfig(min_increase=float(st.session_state.get("threshold", 3)),
                              relative_increase=float(st.session_state.get("relative_threshold", 50))/100,
                              min_control_gap=float(st.session_state.get("control_threshold", 3)),
                              persistence=int(st.session_state.get("persistence", 3)))
        try:
            new = StreamingExperiment(root, detection_config=cfg)
        except (OSError, ValueError, RuntimeError) as exc:
            st.session_state.start_error = str(exc)
            clock.pause()
            return
        if old is not None:
            old.close()
        st.session_state.experiment = new
        st.session_state.pop("start_error", None)
        st.session_state.pop("processing_error", None)
        st.session_state.first_batch_requested = True
        clock.resume(monotonic(), immediate=True)
        st.session_state.confirm_reset = False


    def toggle_playback() -> None:
        # Sentencia if, no expresión: la «magia» de Streamlit escribiría su resultado (None) en el panel.
        if clock.playing:
            clock.pause()
        else:
            clock.resume(monotonic())


    def step_batch() -> None:
        # Como retrollamada, el lote se procesa antes del script: la cabecera ya muestra el nuevo evento.
        run = st.session_state.get("experiment")
        try:
            with UI_LOCK:
                run.step()
        except Exception as exc:
            st.session_state.step_error = str(exc)


    with st.sidebar:
        sidebar_brand()
        st.subheader("Fuente de datos")
        mode = st.radio("Modo", ["Simulación", "Revisión"], index=1 if args.review else 0, key="mode", horizontal=True, persist_state="session", on_change="rerun")
        if st.session_state.get("previous_mode", mode) != mode:
            clock.pause()
        st.session_state.previous_mode = mode
        if mode == "Simulación":
            exp = st.session_state.get("experiment")
            frozen = exp is not None and not exp.is_finished
            st.caption("Genera y procesa desde el evento 1. Cada inicio conserva las ejecuciones anteriores. "
                       "Los controles de reproducción están sobre el panel.")
            with st.expander("Configurar la próxima simulación"):
                st.text_input("Carpeta de ejecuciones", "ejecuciones", key="runs_directory", disabled=frozen)
                st.caption("Detector exploratorio: umbrales configurables antes del inicio.")
                st.number_input("Aumento mínimo (cuentas/min)", 0.1, 30.0, 3.0, .1, key="threshold", disabled=frozen)
                st.number_input("Aumento relativo mínimo (%)", 1.0, 500.0, 50.0, 5.0, key="relative_threshold", disabled=frozen)
                st.number_input("Diferencia mínima frente a Ámbar", .1, 30.0, 3.0, .1, key="control_threshold", disabled=frozen)
                st.number_input("Ventanas consecutivas", 1, 20, 3, key="persistence", disabled=frozen)
            if exp is not None:
                with st.expander("Reiniciar simulación"):
                    st.checkbox("Confirmo reiniciar esta simulación", key="confirm_reset", on_change="rerun")
                    st.button("Reiniciar", disabled=not st.session_state.confirm_reset, key="reset", on_click=start)
                    st.caption("Comienza otra ejecución y conserva los archivos recibidos.")
                st.caption(f"Ejecución local: {exp.output_dir}")
        else:
            clock.pause()
            st.caption("Explora una ejecución terminada con sus datos y resultados verificados.")
            available = completed_runs()
            if available:
                chosen = st.selectbox("Ejecuciones completas", available,
                                      format_func=lambda path: "Referencia incluida" if path == "." else path,
                                      key="review_choice", persist_state="session")
                if st.button("Abrir seleccionada", key="open_selected", type="primary", width="stretch"):
                    st.session_state.review_path = chosen
                    st.session_state.review_requested = True
            with st.expander("Abrir otra carpeta"):
                st.text_input("Carpeta de la ejecución terminada", key="review_path", persist_state="session")
                load = st.button("Cargar ejecución", key="load_review", width="stretch")
            requested = st.session_state.pop("review_requested", False)
            if load or requested or (args.review and "reviewed" not in st.session_state and "review_error" not in st.session_state):
                try:
                    with st.spinner("Verificando integridad, CSV y resultados…"):
                        st.session_state.reviewed = ReviewedRun(Path(st.session_state.review_path))
                    st.session_state.pop("review_error", None)
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    st.session_state.pop("reviewed", None)
                    st.session_state.review_error = str(exc)
            st.caption("La revisión no genera eventos ni vuelve a entrenar los modelos.")
        st.divider()
        st.subheader("Protocolo del experimento")
        st.caption("6.000 resúmenes · 2 pasarelas\n\n300 eventos de ajuste · 5.700 de transformación\n\nMorris: 8 registros · K-means: 3 grupos")
        with st.expander("Semillas y reproducibilidad"):
            st.caption("Simulador, UMAP y K-means: 42. Morris: 420042, independiente del simulador. Ajuste inicial: ID 1–300, con 150 resúmenes por pasarela.")
        st.caption("Simulación académica. Los patrones y las alertas requieren contexto adicional para investigar un incidente real.")


    def show_header(status: str, tone: str, run=None, line: str = "") -> None:
        events = 0 if run is None else run.event_count
        detail = header_detail(run) if run is not None else "Sin eventos recibidos"
        app_header(status=status, tone=tone, events=events, total=6000, detail=detail,
                   meta=f"minuto simulado {number(events//2)}", note=line)

    @serialized_ui_operation
    def render_header() -> None:
        """Estado de la sesión en la cabecera; se dibuja siempre en la misma posición."""
        if mode == "Revisión":
            run = st.session_state.get("reviewed")
            if run is None:
                show_header("Revisión sin cargar", "paused")
                return
            source = "Ejecución de referencia incluida" if Path(run.output_dir).resolve() == Path(".").resolve() else str(run.output_dir)
            show_header("Integridad verificada", "review", run, f"Revisión · {source}")
            return
        run = st.session_state.get("experiment")
        if run is None:
            show_header("Sin iniciar", "paused", None, "Estado: sin iniciar · pulsa Iniciar simulación para generar el evento 1.")
        elif run.failed:
            show_header("Error de procesamiento", "error", run)
        else:
            if run.is_finished:
                badge, tone = "Finalizada", "done"
                status = "Finalizada · 6.000 eventos procesados; resultados exportados y sellados en la carpeta de la ejecución."
            elif clock.playing:
                badge, tone = "En marcha", "live"
                status = (f"En marcha · siguiente lote cada {number(clock.interval, 1)} s. "
                          "Navegar o filtrar no genera eventos.")
            else:
                badge, tone = "En pausa", "paused"
                status = f"En pausa en el evento {number(run.event_count)} · pulsa Reanudar o Siguiente lote para continuar."
            show_header(badge, tone, run, f"Estado: {status}")

    # La cabecera no usa st.empty(): cada rerun actualiza sus valores en el mismo elemento,
    # sin vaciarla mientras el lote en curso termina.
    if st.session_state.get("speed", clock.interval) != clock.interval:
        clock.set_interval(st.session_state.speed, monotonic())
    render_header()

    if mode == "Simulación":
        with st.container(border=True, key="card_controls"):
            exp = st.session_state.get("experiment")
            primary, secondary, speed, note = st.columns([1, 1, 1.7, 1.6], vertical_alignment="center")
            if exp is None:
                primary.button("Iniciar simulación", on_click=start, key="start", type="primary", width="stretch")
            else:
                primary.button("Pausar" if clock.playing else "Reanudar", disabled=exp.is_finished or exp.failed, key="play",
                               type="primary", width="stretch", on_click=toggle_playback)
                secondary.button("Siguiente lote", disabled=clock.playing or exp.is_finished or exp.failed, key="step",
                                 width="stretch", on_click=step_batch)
                if "step_error" in st.session_state:
                    st.error(f"Error al procesar: {st.session_state.pop('step_error')}")
            interval = speed.select_slider("Segundos entre actualizaciones", options=[.1, .3, .6, 1.0, 2.0, 5.0], value=.6, key="speed", persist_state="session", on_change="rerun",
                                         format_func=lambda seconds: f"{number(seconds, 1)} s")
            if interval != clock.interval:
                clock.set_interval(interval, monotonic())
            note.caption("Primera proyección en el evento 300. Después, un lote de 100 eventos por actualización.")

    def install_playback_timer() -> None:
        # El fragmento solo procesa. Las pestañas viven en el árbol principal:
        # evita rutas delta inválidas al sustituir su contenido dinámicamente.
        first_render = True

        @st.fragment(run_every=clock.interval if clock.playing else None)
        @serialized_ui_operation
        def timer() -> None:
            nonlocal first_render
            requested = st.session_state.pop("first_batch_requested", False)
            if first_render:
                first_render = False
                if not requested:
                    return  # Montar/navegar/filtrar nunca consume el reloj.
            run = st.session_state.get("experiment")
            if run is None or run.failed or run.is_finished or not clock.playing:
                return
            if monotonic() < clock.next_due:
                return
            message = ("Procesando los primeros 300 eventos y ajustando UMAP y K-means; la primera ejecución puede compilar Numba…"
                       if run.event_count == 0 else "Transformando y clasificando el siguiente lote de 100 eventos…")
            try:
                with st.spinner(message):
                    processed = clock.tick(run, monotonic())
                if processed:
                    clock.next_due = monotonic() + clock.interval
                    st.rerun()
            except Exception as exc:
                clock.pause()
                st.session_state.processing_error = str(exc)
                st.rerun()

        timer()

    current_run = st.session_state.get("experiment")
    # Una ejecución terminada o fallida no necesita temporizador: sin el fragmento, ninguna
    # recarga periódica pendiente puede retirar del navegador las pestañas del último rerun.
    if mode == "Simulación" and not (current_run is not None and (current_run.is_finished or current_run.failed)):
        # Contenedor propio: el fragmento no dibuja nada en el rerun completo, y sin él compartiría
        # posición con las pestañas del panel; al terminar cada lote, Streamlit vaciaría ese hueco.
        with st.container(key="playback_timer"):
            install_playback_timer()

    @serialized_ui_operation
    def live() -> None:
        if mode == "Revisión":
            if "review_error" in st.session_state:
                st.error(f"No se puede revisar: {st.session_state.review_error}. Selecciona una ejecución completa o corrige la ruta y pulsa Cargar ejecución.")
            run = st.session_state.get("reviewed")
            if run is None:
                st.info("Carga una ejecución terminada desde la barra lateral. La ejecución de referencia está en la carpeta «.».")
                return
        else:
            if "start_error" in st.session_state:
                st.error(st.session_state.start_error)
            run = st.session_state.get("experiment")
            if run is None:
                st.markdown(PIPELINE_PREVIEW, unsafe_allow_html=True)
                # «Iniciar simulación» está en la barra de control, justo encima de esta vista previa.
                with st.container(horizontal=True, vertical_alignment="center", key="empty_actions"):
                    st.button("Abrir la ejecución de referencia", key="empty_review", on_click=open_reference)
                    st.caption("O pulsa Iniciar simulación en la barra de control para generar el evento 1.")
                st.markdown(PIPELINE_QUESTIONS, unsafe_allow_html=True)
                return
            if run.failed:
                clock.pause()
                st.error("Ejecución incompleta por un error de procesamiento. Los archivos recibidos se conservan; "
                         "utiliza el reinicio confirmado para comenzar otra ejecución.")
                st.caption(f"{number(run.event_count)} eventos recibidos antes del error")
                return
            if "processing_error" in st.session_state:
                st.error(f"La ejecución se ha detenido: {st.session_state.processing_error}")
        render_dashboard(run)


    live()
