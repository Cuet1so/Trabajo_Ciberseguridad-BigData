"""Sistema visual de CYBER DATA: tokens, CSS, componentes HTML y estilo Plotly.

Solo presentación: ningún componente calcula ni modifica datos del experimento.
Paleta categórica validada con el validador de la skill dataviz (contraste, croma y
separación con daltonismo): pasarelas #D97706/#2563EB; grupos #0D9488/#7C3AED/#DB2777.
"""
from __future__ import annotations

from html import escape
from typing import Iterable

import plotly.graph_objects as go
import streamlit as st

from bi_metrics import Kpi, number

# Tokens
LINE, GRID = "#E2E8F0", "#E8EDF3"
INK, MUTED, SUBTLE = "#0F172A", "#475569", "#64748B"
BLUE = "#2563EB"
AMBER = "#D97706"
GATEWAY_COLORS = {"Ámbar": AMBER, "Cobalto": BLUE}
# Grupos con paleta propia, distinta de las pasarelas; sus ID son arbitrarios.
CLUSTER_COLORS = {"0": "#0D9488", "1": "#7C3AED", "2": "#DB2777"}
FONT = '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif'
FONT_NUM = '"JetBrains Mono", ui-monospace, "SFMono-Regular", Menlo, monospace'
PLOT_CONFIG = {"displaylogo": False, "scrollZoom": False, "toImageButtonOptions": {"scale": 2},
               "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]}

ICONS = {
    "up": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3.5 12.5 8H9.5v4.5h-3V8h-3z" fill="currentColor"/></svg>',
    "down": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 12.5 3.5 8h3V3.5h3V8h3z" fill="currentColor"/></svg>',
    "flat": '<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="3" y="7" width="10" height="2" rx="1" fill="currentColor"/></svg>',
    "info": '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.4"/><rect x="7.3" y="7" width="1.4" height="4.5" rx=".7" fill="currentColor"/><circle cx="8" cy="5" r=".85" fill="currentColor"/></svg>',
    "insight": '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 2.5a5.5 5.5 0 0 0-3.2 10v2.3c0 .4.3.7.7.7h5c.4 0 .7-.3.7-.7v-2.3A5.5 5.5 0 0 0 10 2.5Zm-1.8 15h3.6" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
    "check": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m3.5 8.5 3 3 6-7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "pause": '<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="4" y="3.5" width="2.6" height="9" rx="1" fill="currentColor"/><rect x="9.4" y="3.5" width="2.6" height="9" rx="1" fill="currentColor"/></svg>',
    "live": '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="3.5" fill="currentColor"/></svg>',
    "alert": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2 14.5 13.5h-13z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><rect x="7.3" y="6" width="1.4" height="4" rx=".7" fill="currentColor"/><circle cx="8" cy="11.6" r=".85" fill="currentColor"/></svg>',
}
# Emblema: escudo con tres nodos (los tres grupos) unidos al centro.
EMBLEM = ('<svg class="cd-emblem" viewBox="0 0 40 40" role="img" aria-label="CYBER DATA">'
          '<rect width="40" height="40" rx="10" fill="#0F172A"/>'
          '<path d="M20 7.5 30.5 11v8.2c0 6.6-4.4 11.5-10.5 13.3C13.9 30.7 9.5 25.8 9.5 19.2V11z" fill="none" stroke="#93B4F8" stroke-width="1.6" stroke-linejoin="round"/>'
          '<path d="M20 19.5 14.8 15.6M20 19.5l5.2-3.9M20 19.5v6" stroke="#93B4F8" stroke-width="1.3"/>'
          '<circle cx="14.8" cy="15.6" r="2.1" fill="#0D9488"/><circle cx="25.2" cy="15.6" r="2.1" fill="#7C3AED"/>'
          '<circle cx="20" cy="25.5" r="2.1" fill="#DB2777"/><circle cx="20" cy="19.5" r="2.4" fill="#2563EB"/></svg>')

CSS = """
<style>
:root{--surface:#fff;--inset:#f8fafc;--line:#e2e8f0;--ink:#0f172a;--muted:#475569;--subtle:#64748b;--blue:#2563eb;
--font-num:"JetBrains Mono",ui-monospace,"SFMono-Regular",Menlo,monospace;
--shadow:0 1px 2px rgba(15,23,42,.05),0 4px 14px -4px rgba(15,23,42,.07);--radius:12px}
.block-container{container:workspace / inline-size;max-width:1480px;padding:1.6rem 2rem 3rem}
[data-testid="stHeader"]{background:transparent;height:2rem}
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"]{gap:1rem}
h1,h2,h3{letter-spacing:-.02em;color:var(--ink)}
[data-testid="stMain"] h3{font-size:1.02rem;font-weight:650;padding:0;line-height:1.4}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{font-size:.86rem;line-height:1.5;color:var(--muted)}
[data-testid="stCaptionContainer"]{opacity:1}
.num{font-family:var(--font-num);font-variant-numeric:tabular-nums;letter-spacing:-.02em}
[data-testid="stMain"] .stVerticalBlock[class*="st-key-card_"]{background:var(--surface);border-radius:var(--radius);box-shadow:var(--shadow);padding:18px 20px}
[data-testid="stMain"] .stVerticalBlock.st-key-card_home_hero{padding:clamp(18px,3vw,40px)}
[data-testid="stMain"] .stVerticalBlock[class*="st-key-card_"] [data-testid="stVerticalBlock"]{gap:.75rem}
/* Pestañas como control segmentado */
[data-testid="stTabs"] [role="tablist"]{gap:4px;background:#e9edf3;padding:4px;border-radius:10px;border:1px solid var(--line)}
[data-testid="stTabs"] [role="tab"]{height:40px;border-radius:7px;padding:0 18px;font-weight:600;background:transparent;flex:1;justify-content:center;color:var(--muted)}
[data-testid="stTabs"] [role="tab"]:hover{color:var(--ink)}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{background:var(--surface);color:var(--ink);box-shadow:0 1px 2px rgba(15,23,42,.08),0 0 0 1px rgba(15,23,42,.04)}
[data-testid="stTabs"] [role="tab"] .react-aria-SelectionIndicator{display:none}
[data-testid="stTabs"] [role="tabpanel"]{padding-top:.85rem}
/* Desplegables y botones */
[data-testid="stMain"] [data-testid="stExpander"] details{background:var(--surface);border-color:var(--line);border-radius:var(--radius)}
[data-testid="stMain"] [data-testid="stExpander"] summary{font-weight:600}
[data-testid="stDownloadButton"] button,[data-testid="stBaseButton-secondary"]{border-color:#cbd5e1}
:is(button,input,[role="combobox"],[role="tab"],summary,a,.cd-help):focus-visible{outline:2px solid var(--blue);outline-offset:2px}
/* Métricas nativas restantes */
[data-testid="stMetricValue"]{font-family:var(--font-num);font-variant-numeric:tabular-nums;font-size:1.7rem;font-weight:600;letter-spacing:-.03em;color:var(--ink)}
[data-testid="stMetricLabel"] p{font-size:.86rem;font-weight:600;color:var(--muted)}
[data-testid="stMetricLabel"],[data-testid="stMetricLabel"] *{white-space:normal!important;overflow:visible!important;text-overflow:clip!important}
/* Barra lateral */
[data-testid="stSidebar"]{border-right:1px solid var(--line)}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:1rem}
[data-testid="stSidebar"] h3{font-size:.8rem;font-weight:650;color:var(--subtle);letter-spacing:.01em}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:var(--muted)}
.cd-side-brand{display:flex;align-items:center;gap:10px;margin:0 0 18px}
.cd-side-brand .cd-emblem{width:32px;height:32px}
.cd-side-brand b{display:block;font-size:.92rem;letter-spacing:.06em;color:var(--ink)}
.cd-side-brand span{font-size:.78rem;color:var(--subtle)}
/* Los encabezados HTML propios no llevan el enlace ancla de Streamlit */
:is(.cd-header,.cd-section,.cd-empty,.cd-card-head,.hm-hero,.hm-action) [data-testid="stHeaderActionElements"]{display:none}
/* Cabecera ejecutiva */
.cd-header{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:18px 22px 16px}
.cd-header-top{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.cd-emblem{width:40px;height:40px;flex:none}
.cd-title{flex:1;min-width:220px}
.cd-title h1{font-size:1.3rem!important;line-height:1.25;margin:0!important;padding:0!important}
.cd-title p{margin:2px 0 0;color:var(--muted);font-size:.9rem!important}
.cd-badge{display:inline-flex;align-items:center;gap:6px;border-radius:999px;padding:5px 11px;font-size:.8rem;font-weight:600;white-space:nowrap;border:1px solid transparent}
.cd-badge svg{width:12px;height:12px}
.cd-badge.live{background:#eff6ff;color:#1d4ed8;border-color:#bfdbfe}
.cd-badge.live svg{animation:cdpulse 1.6s ease-in-out infinite}
.cd-badge.done{background:#ecfdf5;color:#047857;border-color:#a7f3d0}
.cd-badge.paused{background:#f8fafc;color:#334155;border-color:var(--line)}
.cd-badge.error{background:#fef2f2;color:#b91c1c;border-color:#fecaca}
.cd-badge.review{background:#f5f3ff;color:#5b21b6;border-color:#ddd6fe}
@keyframes cdpulse{50%{opacity:.35}}
.cd-progress{margin-top:14px}
.cd-progress-row{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:.84rem;color:var(--muted);margin-bottom:7px}
.cd-progress-row strong{color:var(--ink);font-weight:600}
.cd-track{height:8px;background:#e9edf3;border-radius:999px;overflow:hidden}
.cd-fill{height:100%;background:var(--blue);border-radius:999px}
.cd-marks{position:relative;height:16px;font-size:.72rem;color:var(--subtle)}
.cd-marks span{position:absolute;top:3px;transform:translateX(-50%);white-space:nowrap}
.cd-marks span:first-child,.cd-marks span:nth-child(2){transform:none}.cd-marks span:last-child{transform:translateX(-100%)}
.cd-run-note{margin:6px 0 0!important;font-size:.84rem!important;color:var(--muted);overflow-wrap:anywhere}
/* KPI */
.cd-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px 14px}
.cd-kpis.cols-4{margin:8px 0 12px}
.cd-kpis.cols-2{grid-template-columns:repeat(auto-fit,minmax(min(195px,100%),1fr))}.cd-kpis.cols-1{grid-template-columns:1fr}
.stVerticalBlock[class*="st-key-card_"] .cd-kpi{border:0;box-shadow:none}
.cd-kpis.cols-1 .cd-kpi{box-shadow:none}
.cd-kpi{display:grid;grid-row:span 4;grid-template-rows:subgrid;row-gap:5px;min-width:0;background:var(--surface);
border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:var(--radius);box-shadow:var(--shadow);padding:13px 15px}
.cd-kpi-head{display:grid;grid-template-columns:minmax(0,1fr) auto;align-content:start;align-items:start;gap:5px}
.cd-kpi-label{display:flex;align-items:baseline;gap:3px;min-width:0;font-size:.86rem;font-weight:600;color:var(--muted);line-height:1.35}
.cd-kpi-label .cd-help{align-self:flex-start;margin-top:-3px}
.cd-kind{flex:none;font-size:.72rem;font-weight:600;color:#334155;background:#f1f5f9;border:1px solid var(--line);border-radius:6px;padding:2px 7px}
.cd-kpi-value{white-space:nowrap;font-family:var(--font-num);font-variant-numeric:tabular-nums;font-size:1.85rem;font-weight:600;letter-spacing:-.03em;color:var(--ink);line-height:1.1}
.cd-delta{place-self:start;white-space:nowrap;display:inline-flex;align-items:center;gap:4px;font-family:var(--font-num);font-variant-numeric:tabular-nums;font-size:.8rem;font-weight:600;border-radius:999px;padding:2px 9px 2px 6px}
.cd-delta svg{width:13px;height:13px}
.cd-delta.alert{background:#fef2f2;color:#b91c1c}.cd-delta.calm{background:#ecfdf5;color:#047857}.cd-delta.neutral{background:#f1f5f9;color:#334155}
.cd-kpi-note{grid-row:4;font-size:.82rem;line-height:1.45;color:var(--muted)}
.cd-more-kpis{display:none}
/* Ayuda contextual */
.cd-help{display:inline-grid;place-items:center;vertical-align:middle;width:24px;height:24px;padding:0;flex:none;
border:0;border-radius:50%;background:transparent;color:var(--subtle);cursor:pointer}
.cd-help svg{width:15px;height:15px}
.cd-help:hover,.cd-help:focus-visible{background:var(--inset);color:var(--blue)}
.cd-tip{position:fixed;box-sizing:border-box;width:min(18rem,calc(100vw - 20px));max-height:calc(100dvh - 20px);overflow:auto;
background:var(--ink);color:var(--surface);border:0;border-radius:8px;padding:10px 12px;
box-shadow:0 4px 16px #0f172a33;font:400 .86rem/1.5 system-ui,sans-serif;text-align:left}
@supports (top:anchor(bottom)){
  .cd-tip{position-anchor:auto;inset:auto;top:anchor(bottom);left:clamp(10px,calc(anchor(center) - 9rem),calc(100vw - 18rem - 10px));
    margin:3px 0 0;position-try-fallbacks:flip-block}
}
/* Cabecera de tarjeta e insight */
.cd-card-head{display:flex;flex-direction:column;gap:2px}
.cd-card-head h3{display:flex;align-items:center;gap:6px;font-size:1rem;font-weight:650;margin:0;padding:0;color:var(--ink)}
.cd-card-head p{margin:0;font-size:.85rem;color:var(--muted);line-height:1.45}
.cd-section{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;margin:.35rem 0 .45rem}
.cd-section h2{font-size:1.15rem;font-weight:650;margin:0;padding:0}
.cd-section p{margin:2px 0 0;font-size:.88rem;color:var(--muted)}
.cd-insight{display:flex;gap:11px;align-items:flex-start;background:#f8fafc;border:1px solid var(--line);border-left:3px solid var(--tone,#2563eb);border-radius:10px;padding:11px 14px}
.cd-insight svg{width:18px;height:18px;flex:none;color:var(--tone,#2563eb);margin-top:1px}
.cd-insight b{display:block;font-size:.88rem;color:var(--ink);margin-bottom:2px}
.cd-insight span{font-size:.86rem;color:var(--muted);line-height:1.5}
.cd-insight.lead{background:#eff6ff;border-color:#dbeafe;border-left-color:#2563eb}
.cd-swatch{display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--c);margin-right:6px;vertical-align:baseline}
.cd-empty{background:var(--surface);border:1px dashed #cbd5e1;border-radius:var(--radius);padding:24px}
.cd-empty h2{font-size:1.1rem!important;margin:0 0 6px!important;padding:0!important}.cd-empty p{color:var(--muted);max-width:72ch;margin:0 0 16px!important;font-size:.95rem!important;line-height:1.6}
/* Grupos */
.cd-group{border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:10px;background:#fff;box-shadow:inset 3px 0 0 var(--c)}
.cd-group-name{font-size:.84rem;font-weight:650;color:var(--ink);margin-bottom:4px}
.cd-group-value{font-family:var(--font-num);font-variant-numeric:tabular-nums;font-size:1.3rem;font-weight:600;color:var(--ink)}
.cd-group-value small{font-family:"Inter",sans-serif;font-size:.8rem;font-weight:500;color:var(--muted);margin-left:4px}
.cd-group-body{font-size:.84rem;color:var(--muted);line-height:1.55}
/* Guía de defensa */
.cd-guide{display:grid;gap:8px;min-width:0}
.cd-guide .guide-row{display:grid;grid-template-columns:minmax(0,4fr) minmax(0,1fr);align-items:start;border:1px solid var(--line);border-radius:8px}
.cd-guide summary{display:grid;grid-template-columns:1rem minmax(0,1fr) minmax(0,2fr);
align-items:baseline;gap:12px;cursor:pointer;padding:12px;font-size:.88rem;line-height:1.5;overflow-wrap:anywhere}
.cd-guide summary::-webkit-details-marker{display:none}
.cd-guide summary::before{content:"";width:7px;height:7px;border:solid var(--muted);border-width:0 2px 2px 0;transform:rotate(-45deg)}
.cd-guide details[open] summary::before{transform:rotate(45deg)}
.cd-guide .guide-fact{font-weight:500;font-variant-numeric:tabular-nums}
.cd-guide .guide-view{padding:12px;color:var(--muted);font-size:.82rem;line-height:1.5}
.cd-guide dl{display:grid;grid-template-columns:fit-content(10rem) 1fr;gap:6px 14px;border-top:1px solid var(--line);
margin:0;padding:12px;color:var(--muted);font-size:.86rem}
.cd-guide dt{font-weight:600}.cd-guide dd{margin:0}
.cd-qa{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}
.cd-qa div{border:1px solid var(--line);border-radius:10px;padding:12px 14px;background:#fff}
.cd-qa b{display:block;font-size:.84rem;color:var(--muted);font-weight:600;margin-bottom:4px}
.cd-qa span{font-size:.9rem;color:var(--ink);line-height:1.5}
/* Los umbrales usan el ancho disponible después de la barra lateral. */
[data-testid="stMain"] :is(.st-key-morris_charts,.st-key-map_charts,.st-key-map_selection,.st-key-comparison_charts,
.st-key-map_filters,.st-key-downloads_row){display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:stretch}
[data-testid="stMain"] .st-key-morris_charts{grid-template-columns:minmax(0,1.4fr) minmax(0,1fr)}
[data-testid="stMain"] .st-key-map_selection{grid-template-columns:minmax(0,2fr) minmax(0,1fr)}
[data-testid="stMain"] .st-key-map_filters{grid-template-columns:1fr 1fr 1.1fr 1.35fr;align-items:end}
[data-testid="stMain"] .st-key-downloads_row{grid-template-columns:repeat(auto-fit,minmax(min(155px,100%),1fr));gap:8px}
.st-key-downloads_row button{height:100%;min-height:44px}
.st-key-card_evidence{container:evidence / inline-size}
[data-testid="stMain"] .st-key-evidence_tables{display:grid;grid-template-columns:minmax(0,.42fr) minmax(0,.58fr)}
@container evidence (width < 800px){
  [data-testid="stMain"] .st-key-evidence_tables{grid-template-columns:minmax(0,1fr)}
}
:is(.st-key-morris_charts,.st-key-map_charts,.st-key-comparison_charts) .cd-card-head{min-height:4.2rem}
@container workspace (max-width:799px){
  [data-testid="stMain"] :is(.st-key-morris_charts,.st-key-map_charts,.st-key-map_selection,.st-key-comparison_charts){grid-template-columns:minmax(0,1fr)}
  :is(.st-key-morris_charts,.st-key-map_charts,.st-key-comparison_charts) .cd-card-head{min-height:0}
  [data-testid="stMain"] .st-key-map_filters,.cd-kpis.cols-4{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@container workspace (max-width:540px){
  .cd-header{padding:12px 14px}.cd-header-top{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}
  .cd-header-top>.cd-emblem,.cd-title p,.cd-marks{display:none}.cd-title{min-width:0}
  .cd-title h1{font-size:1.02rem!important}.cd-badge{font-size:.74rem;padding:4px 7px}
  .cd-progress{margin-top:8px}.cd-progress-row{gap:2px 8px;line-height:1.35}.cd-track{height:5px}
  .cd-kpis{gap:8px}.cd-kpis.cols-4 .cd-kpi{padding:10px}
  .cd-kpis.cols-4 .cd-kpi-head{grid-template-columns:minmax(0,1fr);gap:5px}
  .cd-kpis.cols-4 .cd-kind{grid-row:1;justify-self:start}
  .cd-more-kpis{display:flex;grid-column:1/-1;align-items:center;gap:8px;width:fit-content;min-height:32px;
    color:var(--muted);font-size:.85rem;cursor:pointer}
  .cd-more-kpis input{accent-color:var(--blue)}
  .cd-kpis.cols-4{reading-flow:grid-order}
  .cd-more-kpis{order:1}
  .cd-kpi.context{order:2}
  .cd-kpis:has(.cd-more-kpis input:not(:checked)) .cd-kpi.context{display:none}
  .cd-kpi-value{font-size:1.55rem}
  .st-key-map_filters :is(.st-key-group_filter,.st-key-source_filter){grid-column:1/-1}
  .cd-guide .guide-row{grid-template-columns:minmax(0,1fr)}
  .cd-guide .guide-view{padding:0 12px 10px 38px}
  .cd-guide summary{grid-template-columns:1rem 1fr;gap:4px 10px}
  .cd-guide summary>span{grid-column:2}.cd-guide dl{grid-template-columns:minmax(0,1fr);gap:2px}.cd-guide dd+dt{margin-top:6px}
}
@media(max-width:760px){
  .block-container{padding:2.4rem .9rem 2rem}
  [data-testid="stTabs"] [role="tab"]{padding:0 3px;height:38px}
  [data-testid="stTabs"] [role="tab"] p{font-size:.75rem;letter-spacing:-.01em}
  [data-testid="stTabs"] [role="tablist"]{gap:2px;padding:3px}
  [data-testid="stMain"] .stVerticalBlock[class*="st-key-card_"]{padding:14px}
}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;animation:none!important;transition:none!important}}
</style>
"""


def apply_theme() -> None:
    st.html(CSS)


def help_icon(label: str, text: str, key: str) -> str:
    """El navegador abre la ayuda en la capa superior y gestiona Escape y el foco."""
    target = escape(f"help-{key}", quote=True)
    return (f'<button type="button" class="cd-help" aria-label="Ayuda sobre {escape(label, quote=True)}" '
            f'popovertarget="{target}" aria-describedby="{target}">{ICONS["info"]}</button>'
            f'<span popover="auto" role="tooltip" class="cd-tip" id="{target}">{escape(text)}</span>')


def sidebar_brand() -> None:
    st.markdown(f'<div class="cd-side-brand">{EMBLEM}<div><b>CYBER DATA</b><span>Observatorio de autenticación</span></div></div>',
                unsafe_allow_html=True)


def app_header(*, status: str, tone: str, events: int, total: int, detail: str, meta: str, note: str = "") -> None:
    """Cabecera unificada: identidad, estado de la sesión y progreso del flujo."""
    icon = {"live": "live", "done": "check", "paused": "pause", "error": "alert", "review": "check"}[tone]
    share = 0 if total == 0 else max(0.0, min(1.0, events/total))
    marks = "".join(f'<span style="left:{100*m/total:.4f}%">{escape(label)}</span>'
                    for m, label in ((0, "0"), (300, "300 · ajuste"), (3000, "3.000 · mitad"), (6000, "6.000")))
    note_html = f'<p class="cd-run-note">{escape(note)}</p>' if note else ""
    st.markdown(
        f'<header class="cd-header"><div class="cd-header-top">{EMBLEM}'
        f'<div class="cd-title"><h1>Observatorio de autenticación</h1>'
        f'<p>Ámbar como referencia, Cobalto bajo observación: del volumen de fallos al alcance sobre las cuentas.</p></div>'
        f'<span class="cd-badge {tone}" role="status">{ICONS[icon]}{escape(status)}</span></div>'
        f'<div class="cd-progress"><div class="cd-progress-row"><span>Evento <strong class="num">{number(events)}</strong>'
        f' de <span class="num">{number(total)}</span> · {escape(meta)}</span><span>{escape(detail)}</span></div>'
        f'<div class="cd-track" role="progressbar" aria-label="Eventos procesados" aria-valuemin="0" aria-valuemax="{total}" aria-valuenow="{events}">'
        f'<div class="cd-fill" style="width:{100*share:.3f}%"></div></div><div class="cd-marks" aria-hidden="true">{marks}</div></div>{note_html}</header>',
        unsafe_allow_html=True)


def kpi_grid(cards: Iterable[Kpi], *, key: str, columns: int = 4, mobile_context: tuple[int, ...] = ()) -> None:
    items = []
    for index, card in enumerate(cards):
        card_id = escape(f"kpi-{key}-{index}", quote=True)
        if mobile_context and index == mobile_context[0]:
            controls = " ".join(escape(f"kpi-{key}-{i}", quote=True) for i in mobile_context)
            items.append(f'<label class="cd-more-kpis"><input type="checkbox" '
                         f'aria-controls="{controls}">Mostrar indicadores de contexto</label>')
        delta = ""
        if card.delta:
            delta = f'<span class="cd-delta {card.tone}">{ICONS[card.trend]}{escape(card.delta)}</span>'
        helper = help_icon(card.label, card.help, f"{key}-{index}") if card.help else ""
        items.append(
            f'<article class="cd-kpi{" context" if index in mobile_context else ""}" id="{card_id}" '
            f'style="--accent:{card.accent}" data-kpi="{escape(card.label, quote=True)}">'
            f'<div class="cd-kpi-head"><span class="cd-kpi-label"><span>{escape(card.label)}</span>{helper}</span>'
            f'<span class="cd-kind">{escape(card.kind)}</span></div>'
            f'<div class="cd-kpi-value">{escape(card.value)}</div>{delta}'
            f'<div class="cd-kpi-note">{escape(card.note)}</div></article>')
    st.markdown(f'<section class="cd-kpis cols-{columns}" aria-label="Indicadores">{"".join(items)}</section>', unsafe_allow_html=True)


def card_head(title: str, subtitle: str = "", help_text: str = "") -> None:
    helper = help_icon(title, help_text, "head-" + "-".join(title.split())) if help_text else ""
    sub = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    st.markdown(f'<div class="cd-card-head"><h3>{escape(title)} {helper}</h3>{sub}</div>', unsafe_allow_html=True)


def section(title: str, subtitle: str = "") -> None:
    sub = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    st.markdown(f'<div class="cd-section"><div><h2>{escape(title)}</h2>{sub}</div></div>', unsafe_allow_html=True)


def insight(title: str, body: str, *, tone: str = BLUE, lead: bool = False) -> None:
    st.markdown(f'<div class="cd-insight{" lead" if lead else ""}" style="--tone:{tone}">{ICONS["insight"]}'
                f'<div><b>{escape(title)}</b><span>{escape(body)}</span></div></div>', unsafe_allow_html=True)


def swatch(color: str, label: str) -> str:
    return f'<span class="cd-swatch" style="--c:{color}" aria-hidden="true"></span>{escape(label)}'


def chart_style(fig: go.Figure, *, height: int = 330, legend: bool = True) -> go.Figure:
    fig.update_layout(template="plotly_white", height=height, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font={"family": FONT, "size": 13, "color": MUTED},
                      separators=",.", margin={"l": 8, "r": 12, "t": 34 if legend else 12, "b": 8},
                      legend={"orientation": "h", "yanchor": "bottom", "y": 1.0, "x": 0, "title": None,
                              "font": {"size": 12, "color": INK}, "traceorder": "normal", "itemwidth": 30},
                      showlegend=legend,
                      hoverlabel={"bgcolor": INK, "bordercolor": INK, "align": "left",
                                  "font": {"family": FONT, "color": "#F8FAFC", "size": 13}},
                      modebar={"orientation": "h", "bgcolor": "rgba(255,255,255,0)", "color": SUBTLE, "activecolor": INK},
                      uirevision="preserve-view")
    # La separación evita que la etiqueta inferior del eje Y choque con la primera fecha.
    fig.update_xaxes(showgrid=False, zeroline=False, automargin=True, linecolor=LINE, ticks="",
                     title_font={"size": 12, "color": MUTED}, tickfont={"size": 12, "color": MUTED}, ticklabelstandoff=6)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True, linecolor=LINE,
                     title_font={"size": 12, "color": MUTED}, tickfont={"family": FONT_NUM, "size": 11, "color": MUTED},
                     ticklabelstandoff=6)
    return fig


def plot(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, width="stretch", key=key, config=PLOT_CONFIG, theme=None)
