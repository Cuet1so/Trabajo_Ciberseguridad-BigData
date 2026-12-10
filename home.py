"""Página de bienvenida: contexto del experimento, sin generar datos."""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

import streamlit as st

from bi_metrics import number

REFERENCE_SUMMARY = Path("resultados/resumen_defensa.json")

HOME_CSS = """<style>
[data-testid="stMain"] .stVerticalBlock.st-key-card_home_hero{padding:clamp(18px,3vw,36px) clamp(18px,3vw,40px) clamp(20px,3vw,40px);
background:radial-gradient(720px 340px at 0% 0%,rgba(59,130,246,.16),transparent 66%),
radial-gradient(520px 280px at 100% 100%,rgba(245,158,11,.07),transparent 70%),var(--surface)}
.hm-topbar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding-bottom:16px;border-bottom:1px solid var(--line)}
.hm-brand{display:flex;align-items:center;gap:10px}
.hm-brand .cd-emblem{width:34px;height:34px}
.hm-brand b{font-size:.95rem;font-weight:750;letter-spacing:.04em;color:var(--ink)}
.hm-brand span{font-size:.84rem;color:var(--muted)}
.hm-badge{display:inline-flex;align-items:center;gap:8px;border:1px solid rgba(56,189,248,.3);background:rgba(56,189,248,.07);border-radius:999px;
padding:5px 12px;font-size:.8rem;color:var(--slate-300);white-space:nowrap}
.hm-badge i{width:7px;height:7px;border-radius:50%;background:var(--sky-400);box-shadow:0 1px 6px rgba(56,189,248,.6)}
.hm-badge b{font:600 .8rem var(--font-num);font-variant-numeric:tabular-nums;color:var(--ink)}
.hm-hero h1{font-size:clamp(2.1rem,4vw,3.4rem)!important;line-height:1.04!important;letter-spacing:-.035em;color:var(--ink)!important;
margin:8px 0 18px!important;padding:0!important;max-width:16ch;text-wrap:balance}
.hm-hero h1 span{display:block}
.hm-hero h1 .a{font-weight:500;color:var(--slate-300)}
.hm-hero h1 .b{font-weight:800}
.hm-lead{font-size:1.02rem!important;line-height:1.6;color:var(--muted)!important;max-width:54ch;margin:0!important}
.hm-brief{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1fr) minmax(0,.9fr) minmax(0,1.5fr);gap:14px 26px;
margin:8px 0 0;padding-top:18px;border-top:1px solid var(--line)}
.hm-brief div{min-width:0}
.hm-brief dt{display:flex;align-items:center;gap:8px;font-size:.84rem;font-weight:700;color:var(--sky-300);margin-bottom:5px}
.hm-brief dt::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--sky-400);flex:none}
.hm-brief dd{margin:0;font-size:.86rem;line-height:1.55;color:var(--slate-300);text-wrap:pretty}
.st-key-card_home_hero .st-key-home_actions{gap:10px;margin-top:10px}
.st-key-home_actions button{min-height:46px;padding:0 20px}
.hm-figure{margin:0;background:linear-gradient(180deg,rgba(10,16,29,.9),rgba(10,16,29,.6));border:1px solid var(--line);border-radius:var(--radius);padding:16px 16px 12px}
.hm-net{display:grid;gap:12px}
.hm-day{background:rgba(148,163,184,.035);border:1px solid rgba(148,163,184,.14);border-radius:10px;padding:12px 14px 6px}
.hm-day-head{display:flex;justify-content:space-between;align-items:baseline;gap:8px 12px;flex-wrap:wrap}
.hm-day-head b{font-size:.875rem;font-weight:700;color:var(--ink)}
.hm-day-head span{font:500 .8rem/1.3 var(--font-num);color:var(--muted);white-space:nowrap}
.hm-day-head em{font-style:normal;font-weight:650;color:var(--sky-300)}
.hm-figure svg{width:100%;height:auto;display:block}
.hm-legend{list-style:none;margin:12px 0 0;padding:0 2px;display:flex;flex-wrap:wrap;gap:6px 18px;font-size:.8rem;color:var(--muted)}
[data-testid="stMarkdownContainer"] .hm-legend li{display:inline-flex;align-items:center;gap:7px;margin:0;padding:0;font-size:.8rem;line-height:1.4;color:var(--muted)}
.hm-legend i{flex:none;display:inline-block}
.hm-legend .sq{width:8px;height:8px;border-radius:2px;background:#64748B}
.hm-legend .dot{width:9px;height:9px;border-radius:50%;background:#3B82F6;box-shadow:0 0 0 1px #7DD3FC}
.hm-legend .ln{width:22px;height:2px;border-radius:1px;background:rgba(56,189,248,.8)}
.hm-figure figcaption{font-size:.82rem;color:var(--muted);margin-top:8px;line-height:1.45}
.hm-bento{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));grid-template-areas:"s s m r" "u k k r";gap:14px}
.hm-tile{position:relative;display:flex;flex-direction:column;gap:6px;min-width:0;background:var(--surface);border:1px solid var(--line);
border-radius:var(--radius);padding:18px 20px;transition:border-color .2s var(--ease)}
.hm-tile:hover{border-color:var(--line-strong)}
.hm-tile.s{grid-area:s}.hm-tile.m{grid-area:m}.hm-tile.u{grid-area:u}.hm-tile.k{grid-area:k}
.hm-th{display:flex;align-items:center;gap:9px}
.hm-th i{width:9px;height:9px;border-radius:50%;background:var(--c);flex:none}
.hm-tile h3{font-size:1.05rem!important;font-weight:700!important;margin:0!important;padding:0!important;color:var(--ink)}
.hm-tile p{font-size:.88rem!important;line-height:1.55;color:var(--muted)!important;margin:0!important;max-width:60ch}
.hm-chips{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.hm-chips li{display:inline-flex;align-items:center;gap:8px;margin:0;background:var(--inset);border:1px solid var(--line);border-radius:8px;
padding:6px 10px;font:500 .8rem/1 var(--font-num);color:var(--slate-300)}
.hm-chips i{width:8px;height:8px;border-radius:2px;background:var(--c)}
.hm-chips b{font-weight:600;color:var(--ink);font-variant-numeric:tabular-nums}
.hm-fig{margin-top:auto;padding-top:12px;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.hm-fig b{font:600 1.75rem/1 var(--font-num);font-variant-numeric:tabular-nums;letter-spacing:-.04em;color:var(--ink)}
.hm-fig span{font-size:.82rem;color:var(--muted)}
.hm-ref{grid-area:r;background:radial-gradient(360px 220px at 100% 0%,rgba(56,189,248,.10),transparent 70%),var(--surface-2);border-color:var(--line-strong)}
.hm-ref dl{margin:8px 0 0;display:grid;gap:0}
.hm-ref dl div{display:grid;gap:3px;padding:11px 0;border-top:1px solid var(--line)}
.hm-ref dt{font-size:.8rem;color:var(--muted);line-height:1.35;order:2}
.hm-ref dd{margin:0;font:600 1.35rem/1.1 var(--font-num);font-variant-numeric:tabular-nums;letter-spacing:-.03em;color:var(--ink);order:1}
.hm-ref .hm-verify{display:flex;align-items:center;gap:7px;margin-top:auto;padding-top:10px;font-size:.8rem;color:var(--emerald-300)}
.hm-ref .hm-verify svg{width:14px;height:14px}
.hm-foot{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:24px;border-top:1px solid var(--line);padding-top:20px;margin-top:16px}
.hm-foot h3{font-size:.95rem!important;font-weight:700!important;margin:0 0 8px!important;padding:0!important}
.hm-list{margin:0;padding:0;list-style:none;display:grid;gap:7px}
.hm-list li{display:flex;gap:9px;font-size:.88rem;color:var(--muted);line-height:1.5;margin:0}
.hm-list li::before{content:"";flex:none;width:6px;height:6px;border-radius:50%;background:var(--sky-400);margin-top:.55em}
.hm-note{font-size:.86rem!important;color:var(--muted)!important;line-height:1.6;margin:0!important;max-width:34rem}
@container workspace (max-width:1000px){
  .hm-brief{grid-template-columns:repeat(2,minmax(0,1fr))}
  .hm-bento{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-areas:"s s" "m u" "k k" "r r"}
  .hm-ref dl{grid-template-columns:repeat(2,minmax(0,1fr));column-gap:18px}
}
@container workspace (max-width:600px){
  .hm-bento{grid-template-columns:minmax(0,1fr);grid-template-areas:"s" "m" "u" "k" "r"}
  .hm-foot,.hm-brief{grid-template-columns:minmax(0,1fr)}
  .hm-badge{white-space:normal}
}
</style>"""


def _scope_figure() -> str:
    """Ejemplo del enunciado como red: 40 fallos sobre 2 cuentas frente a 40 fallos sobre 25 cuentas.

    Títulos, cifras y leyenda son HTML (12–14 px en cualquier ancho); el SVG solo dibuja la red.
    """
    panels = []
    for index, (day, accounts) in enumerate((("Día 1", 2), ("Día 2", 25))):
        cells = "".join(f'<rect x="{18 + (i % 10)*11}" y="{40 + (i//10)*11}" width="7" height="7" rx="1.5" fill="#64748B"/>'
                        for i in range(40))
        hub = (150, 61)
        if accounts == 2:
            targets = [(330, 47), (330, 79)]
            nodes = "".join(f'<circle cx="{x}" cy="{y}" r="14" fill="none" stroke="#38BDF8" stroke-opacity=".28"/>'
                            f'<circle cx="{x}" cy="{y}" r="8.5" fill="#3B82F6" stroke="#7DD3FC" stroke-width="1.4"/>' for x, y in targets)
        else:
            targets = [(296 + (i % 5)*20, 39 + (i//5)*11) for i in range(25)]
            nodes = "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="#3B82F6" stroke="#7DD3FC" stroke-width="1"/>' for x, y in targets)
        gradient = f"hm-link-{index}"
        links = "".join(f'<path d="M{hub[0]} {hub[1]} C {hub[0] + 70} {hub[1]}, {x - 70} {y}, {x - 6} {y}" fill="none" '
                        f'stroke="url(#{gradient})" stroke-width="1.1"/>' for x, y in targets)
        defs = (f'<defs><linearGradient id="{gradient}" x1="0" x2="1" y1="0" y2="0">'
                '<stop offset="0" stop-color="#64748B" stop-opacity=".5"/><stop offset="1" stop-color="#38BDF8" stop-opacity=".85"/></linearGradient></defs>')
        panels.append(
            f'<div class="hm-day"><div class="hm-day-head"><b>{day}</b>'
            f'<span>40 fallos → <em>{accounts}</em> cuentas</span></div>'
            f'<svg viewBox="0 30 420 66" aria-hidden="true" focusable="false">{defs}{cells}'
            f'<path d="M128 {hub[1]} H{hub[0]}" stroke="#64748B" stroke-width="1.2"/>'
            f'<circle cx="{hub[0]}" cy="{hub[1]}" r="3.2" fill="#94A3B8"/>{links}{nodes}</svg></div>')
    legend = ('<ul class="hm-legend"><li><i class="sq"></i>intento fallido</li>'
              '<li><i class="dot"></i>cuenta afectada</li><li><i class="ln"></i>conexión</li></ul>')
    return ('<div class="hm-net" role="img" '
            'aria-label="Mismo volumen, distinto alcance: 40 fallos sobre 2 cuentas frente a 40 fallos sobre 25 cuentas">'
            + "".join(panels) + "</div>" + legend)


def reference_preview() -> list[tuple[str, str]]:
    """Cifras clave de la ejecución de referencia, leídas de su resumen; nada se escribe a mano."""
    try:
        summary = json.loads(REFERENCE_SUMMARY.read_text(encoding="utf-8"))
        cobalt = summary["cambios"]["Cobalto"]
        morris = summary["morris"]["Cobalto"]
        did = summary["diferencia_en_diferencias"]["cuentas_medias"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    items = [(number(cobalt["cuentas_medias"], 3, signed=True), "cuentas/min en Cobalto entre mitades"),
             (number(cobalt["fallos_medios"], 3, signed=True), "fallos/min en Cobalto en el mismo periodo"),
             (number(did, 3, signed=True), "cuentas/min descontado el cambio de Ámbar"),
             (f"{number(morris['error_relativo_porcentaje'], 2)} %", "error de Morris en Cobalto")]
    return items


def open_workspace() -> None:
    st.session_state.navigation = "Simulación"
    st.session_state.mode = "Simulación"


def open_reference() -> None:
    st.session_state.navigation = "Simulación"
    st.session_state.mode = "Revisión"
    st.session_state.review_path = "."
    st.session_state.review_requested = True


STEPS = (
    ("s", "#38BDF8", "Streaming", "Un resumen por minuto y pasarela, escrito en dos CSV a medida que llega.", "6.000", "eventos · 2 × 3.000 filas",
     '<ul class="hm-chips"><li><i style="--c:#F59E0B"></i>ambar.csv<b>3.000</b></li><li><i style="--c:#3B82F6"></i>cobalto.csv<b>3.000</b></li></ul>'),
    ("m", "#CBD5E1", "Morris", "Ocho registros por pasarela estiman los fallos acumulados con un generador aleatorio propio.", "8", "registros por pasarela", ""),
    ("u", "#2DD4BF", "UMAP 2D", "Ajuste único con los primeros eventos; el resto se proyecta sin volver a entrenar.", "300 → 5.700", "ajuste → transformación", ""),
    ("k", "#A78BFA", "K-means", "Tres grupos con centroides fijos, comparados antes y después en bloques iguales.", "k = 3", "4 bloques de 1.500 resúmenes",
     '<ul class="hm-chips"><li><i style="--c:#2DD4BF"></i>Grupo<b>0</b></li><li><i style="--c:#A78BFA"></i>Grupo<b>1</b></li>'
     '<li><i style="--c:#EC4899"></i>Grupo<b>2</b></li></ul>'),
)


# Qué es, por qué, para qué y qué hace: una línea de lectura bajo el hero.
BRIEF_ITEMS = (
    ("Qué es", "Un observatorio interactivo de ciberseguridad en tiempo real que vigila dos pasarelas de "
               "autenticación: Ámbar y Cobalto."),
    ("Por qué", "Un ataque distribuido puede mantener intacto el volumen total de intentos fallidos mientras "
                "multiplica las cuentas afectadas; si solo se vigilan los fallos, pasa inadvertido."),
    ("Para qué", "Para detectar a tiempo ese cambio de alcance y evaluar en streaming algoritmos de bajo coste "
                 "frente al recuento exacto."),
    ("Qué hace", "Simula 6.000 resúmenes consecutivos, uno por minuto y pasarela; estima los fallos con contadores "
                 "de Morris frente a los CSV exactos; proyecta y agrupa el tráfico con UMAP 2D y K-means, ajustados "
                 "solo con los 300 primeros eventos, y compara el antes y el después entre pasarelas."),
)
BRIEF = ('<dl class="hm-brief" aria-label="Qué es, por qué, para qué y qué hace">'
         + "".join(f"<div><dt>{term}</dt><dd>{text}</dd></div>" for term, text in BRIEF_ITEMS) + "</dl>")


def _bento(preview: list[tuple[str, str]]) -> str:
    tiles = "".join(
        f'<article class="hm-tile {area}" style="--c:{color}"><div class="hm-th"><i aria-hidden="true"></i><h3>{title}</h3></div>'
        f'<p>{text}</p>{extra}<div class="hm-fig"><b>{figure}</b><span>{unit}</span></div></article>'
        for area, color, title, text, figure, unit, extra in STEPS)
    check = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m3.5 8.5 3 3 6-7" fill="none" stroke="currentColor" '
             'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    rows = "".join(f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>" for value, label in preview)
    reference = ('<article class="hm-tile hm-ref"><h3>Ejecución de referencia</h3>'
                 '<p>Ejecución sellada incluida en el proyecto. Sus archivos e integridad se comprueban antes de mostrarla.</p>'
                 + (f'<dl aria-label="Cifras clave de la referencia">{rows}</dl>' if preview else "")
                 + f'<span class="hm-verify">{check}Se abre con «Revisar resultados»</span></article>')
    return (f'<section class="hm-bento" aria-labelledby="hm-bento-title"><h2 class="sr-only" id="hm-bento-title">Del evento a la explicación</h2>'
            f'{tiles}{reference}</section>')


def render_home() -> None:
    from ui_theme import EMBLEM
    st.html(HOME_CSS)
    with st.container(border=True, key="card_home_hero"):
        st.markdown(
            f'<div class="hm-topbar"><div class="hm-brand">{EMBLEM}<div><b>CYBER DATA</b><br><span>Observatorio de autenticación</span></div></div>'
            '<span class="hm-badge"><i aria-hidden="true"></i>Semilla <b>42</b> · <b>6.000</b> eventos · <b>2</b> pasarelas</span></div>',
            unsafe_allow_html=True)
        intro, diagram = st.columns([1.1, 1], gap="large", vertical_alignment="center")
        with intro:
            st.markdown(
                '<header class="hm-hero"><h1><span class="a">Los fallos cuentan una parte.</span> '
                '<span class="b">Las cuentas revelan el cambio.</span></h1>'
                '<p class="hm-lead">Sigue la simulación en directo o explora cómo cambió el número de cuentas '
                'afectadas en la ejecución de referencia.</p></header>',
                unsafe_allow_html=True)
            with st.container(horizontal=True, key="home_actions"):
                st.button("Continuar simulación" if "experiment" in st.session_state else "Nueva simulación",
                          key="home_simulation", type="primary", on_click=open_workspace)
                st.button("Revisar resultados", key="home_review", on_click=open_reference)
        diagram.markdown(
            f'<figure class="hm-figure">{_scope_figure()}<figcaption>En el ejemplo del enunciado, '
            '40 intentos fallidos afectan primero a 2 cuentas y después a 25.</figcaption></figure>',
            unsafe_allow_html=True)
        st.markdown(BRIEF, unsafe_allow_html=True)

    st.markdown(_bento(reference_preview()), unsafe_allow_html=True)

    st.markdown(
        '<footer class="hm-foot"><div><h3>Qué incluye la simulación</h3><ul class="hm-list">'
        '<li>Primera proyección en el evento 300; después, un lote de 100 por actualización.</li>'
        '<li>Pausa, avanza lote a lote o cambia la velocidad sin perder lo recibido.</li>'
        '<li>Al terminar, descarga los CSV, el resumen JSON y el informe PDF.</li></ul></div>'
        '<div><h3>Cómo leer los resultados</h3><p class="hm-note">Los datos son sintéticos. Los grupos describen patrones y las alertas '
        'señalan cambios de comportamiento; por sí solos no confirman un ataque real. Las cuentas se miden por minuto, '
        'no como usuarios únicos de toda la simulación.</p></div></footer>', unsafe_allow_html=True)
