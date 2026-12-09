"""Página de bienvenida: contexto del experimento, sin generar datos."""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

import streamlit as st

from bi_metrics import number

REFERENCE_SUMMARY = Path("resultados/resumen_defensa.json")

HOME_CSS = """<style>
.hm-hero{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:32px;align-items:center;background:#fff;border:1px solid #e2e8f0;
border-radius:16px;box-shadow:0 1px 2px rgba(15,23,42,.05),0 8px 24px -10px rgba(15,23,42,.10);padding:40px 44px}
.hm-kicker{display:flex;align-items:center;gap:10px;font-size:.9rem;font-weight:600;color:#475569}
.hm-kicker .cd-emblem{width:30px;height:30px}
.hm-hero h1{font-size:clamp(2rem,3.5vw,3.05rem)!important;line-height:1.08!important;letter-spacing:-.035em;font-weight:700!important;color:#0f172a!important;
margin:18px 0 18px!important;padding:0!important;max-width:16ch}
.hm-hero h1 span{display:block}
.hm-lead{font-size:1.04rem!important;line-height:1.65;color:#334155;max-width:56ch;margin:0!important}
.hm-figure{margin:0;background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:18px 18px 12px}
.hm-figure svg{width:100%;height:auto;display:block}
.hm-figure figcaption{font-size:.8rem;color:#64748b;margin-top:8px;line-height:1.45}
.hm-steps{list-style:none;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0;margin:0;padding:0;counter-reset:s}
.hm-steps li{position:relative;padding:0 18px 0 0}
.hm-steps li::before{counter-increment:s;content:counter(s);display:grid;place-items:center;width:28px;height:28px;border-radius:50%;background:#0f172a;color:#fff;
font:600 .8rem/1 "JetBrains Mono",ui-monospace,monospace;margin-bottom:12px;position:relative;z-index:1}
.hm-steps li::after{content:"";position:absolute;left:28px;right:0;top:13.5px;height:1px;background:#cbd5e1}
.hm-steps li:last-child::after{display:none}
.hm-steps b{display:block;font-size:.98rem;color:#0f172a;margin-bottom:4px}
.hm-steps span{display:block;font-size:.86rem;line-height:1.5;color:#475569}
.hm-steps em{font-style:normal;font-family:"JetBrains Mono",ui-monospace,monospace;font-variant-numeric:tabular-nums;font-size:.8rem;color:#1d4ed8}
.hm-action h3{font-size:1.12rem;font-weight:650;margin:0 0 4px;padding:0}
.hm-action p{color:#475569;font-size:.92rem!important;line-height:1.55;margin:0!important}
.hm-preview{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-top:14px}
.hm-preview div{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:10px 12px}
.hm-preview b{display:block;font-family:"JetBrains Mono",ui-monospace,monospace;font-variant-numeric:tabular-nums;font-size:1.2rem;font-weight:600;color:#0f172a;letter-spacing:-.02em}
.hm-preview span{font-size:.78rem;color:#475569;line-height:1.35;display:block;margin-top:2px}
.hm-list{margin:12px 0 0;padding:0;list-style:none;display:grid;gap:8px}
.hm-list li{display:flex;gap:8px;font-size:.9rem;color:#334155;line-height:1.5}
.hm-list li::before{content:"";flex:none;width:6px;height:6px;border-radius:50%;background:#2563eb;margin-top:.55em}
.hm-note{font-size:.86rem!important;color:#475569;line-height:1.6;border-left:3px solid #cbd5e1;padding:2px 0 2px 14px;max-width:90ch}
@media(max-width:1000px){.hm-hero{grid-template-columns:1fr;padding:30px}.hm-steps{grid-template-columns:repeat(2,minmax(0,1fr));row-gap:22px}
.hm-steps li:nth-child(2)::after{display:none}}
@media(max-width:560px){.hm-hero{padding:22px 18px}.hm-steps{grid-template-columns:1fr;row-gap:16px}.hm-steps li::after{display:none}
.hm-steps li{display:grid;grid-template-columns:28px 1fr;column-gap:12px;padding:0}.hm-steps li::before{grid-row:span 2;margin:0}.hm-preview{grid-template-columns:1fr 1fr}}
</style>"""


def _scope_figure() -> str:
    """Ejemplo del enunciado: 40 fallos sobre 2 cuentas frente a 40 fallos sobre 25 cuentas."""
    rows = []
    for index, (title, accounts) in enumerate((("Día 1 · 40 fallos sobre 2 cuentas", 2), ("Día 2 · 40 fallos sobre 25 cuentas", 25))):
        top = 14 + index*124
        dots = "".join(f'<rect x="{8 + (i % 10)*12}" y="{top + 24 + (i//10)*12}" width="8" height="8" rx="2" fill="#94A3B8"/>' for i in range(40))
        if accounts == 2:
            targets = [(300, top + 38), (300, top + 62)]
            marks = "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="#2563EB"/>' for x, y in targets)
        else:
            targets = [(262 + (i % 5)*19, top + 22 + (i//5)*13) for i in range(25)]
            marks = "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="#2563EB"/>' for x, y in targets)
        links = "".join(f'<path d="M128 {top + 50} C 190 {top + 50}, 200 {y}, {x - 10} {y}" fill="none" stroke="#CBD5E1" stroke-width="1"/>'
                        for x, y in targets)
        rows.append(f'<text x="8" y="{top + 10}" font-size="12.5" font-weight="600" fill="#0F172A">{title}</text>'
                    f'{links}{dots}{marks}')
    legend = ('<rect x="8" y="262" width="8" height="8" rx="2" fill="#94A3B8"/><text x="22" y="270" font-size="11.5" fill="#475569">intento fallido</text>'
              '<circle cx="128" cy="266" r="4.5" fill="#2563EB"/><text x="138" y="270" font-size="11.5" fill="#475569">cuenta afectada</text>')
    return ('<svg viewBox="0 0 360 278" role="img" font-family="Inter, system-ui, sans-serif" '
            'aria-label="Mismo volumen, distinto alcance: 40 fallos sobre 2 cuentas frente a 40 fallos sobre 25 cuentas">'
            + "".join(rows) + legend + "</svg>")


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
             (f"{number(morris['error_relativo_porcentaje'], 2)} %", "error de Morris en Cobalto")]
    return items


def open_workspace() -> None:
    st.session_state.navigation = "Simulación"
    st.session_state.mode = "Simulación"


def open_reference() -> None:
    st.session_state.navigation = "Simulación"
    st.session_state.mode = "Revisión"
    st.session_state.review_path = "."
    st.session_state.review_requested = True


def render_home() -> None:
    from ui_theme import EMBLEM
    st.markdown(HOME_CSS, unsafe_allow_html=True)
    st.markdown(
        f'<section class="hm-hero"><div><div class="hm-kicker">{EMBLEM}CYBER DATA · Observatorio de autenticación</div>'
        '<h1>Los fallos cuentan una parte. <span>Las cuentas revelan el cambio.</span></h1>'
        '<p class="hm-lead">Dos pasarelas envían un resumen por minuto. Ámbar mantiene su comportamiento; Cobalto lo cambia a mitad del '
        'experimento sin alterar el volumen esperado de fallos. Este panel sigue el flujo en tiempo real y muestra dónde aparece la diferencia.</p></div>'
        f'<figure class="hm-figure">{_scope_figure()}<figcaption>Ejemplo del enunciado: el total de fallos es idéntico, '
        'pero el alcance es distinto.</figcaption></figure></section>', unsafe_allow_html=True)

    with st.container(border=True, key="card_home_pipeline"):
        st.markdown(
            '<ol class="hm-steps" aria-label="Del evento a la explicación">'
            '<li><b>Streaming</b><span><em>6.000</em> resúmenes, uno por minuto y pasarela, guardados en dos CSV a medida que llegan.</span></li>'
            '<li><b>Morris</b><span><em>8</em> registros por pasarela estiman los fallos acumulados con un generador aleatorio propio.</span></li>'
            '<li><b>UMAP 2D</b><span>Ajuste con los <em>300</em> primeros eventos; el resto se proyecta sin volver a entrenar.</span></li>'
            '<li><b>K-means</b><span><em>3</em> grupos fijos que se comparan antes y después con <em>1.500</em> resúmenes por bloque.</span></li></ol>',
            unsafe_allow_html=True)

    simulation, review = st.columns(2)
    with simulation, st.container(border=True, key="card_home_simulation", height="stretch"):
        running = "experiment" in st.session_state
        st.markdown(
            f'<div class="hm-action"><h3>{"Continuar simulación" if running else "Nueva simulación"}</h3>'
            '<p>Genera los eventos desde el ID 1 y controla la reproducción.</p><ul class="hm-list">'
            '<li>Primera proyección en el evento 300; después, un lote de 100 por actualización.</li>'
            '<li>Pausa, avanza lote a lote o cambia la velocidad sin perder lo recibido.</li>'
            '<li>Al terminar, descarga los CSV, el resumen JSON y el informe PDF.</li></ul></div>', unsafe_allow_html=True)
        st.button("Continuar simulación" if running else "Nueva simulación", key="home_simulation", type="primary",
                  width="stretch", on_click=open_workspace)
    with review, st.container(border=True, key="card_home_review", height="stretch"):
        preview = reference_preview()
        cells = "".join(f"<div><b>{escape(value)}</b><span>{escape(label)}</span></div>" for value, label in preview)
        st.markdown(
            '<div class="hm-action"><h3>Revisar resultados de referencia</h3>'
            '<p>Abre la ejecución sellada incluida en el proyecto. Antes de mostrarla se comprueban sus archivos e integridad.</p>'
            + (f'<div class="hm-preview" aria-label="Cifras clave de la referencia">{cells}</div>' if preview else "")
            + "</div>", unsafe_allow_html=True)
        st.button("Revisar resultados", key="home_review", width="stretch", on_click=open_reference)

    st.markdown('<p class="hm-note">Los datos son sintéticos. Los grupos describen patrones y las alertas señalan cambios de '
                'comportamiento; por sí solos no confirman un ataque real. Las cuentas se miden por minuto, no como usuarios únicos '
                'de toda la simulación.</p>', unsafe_allow_html=True)
