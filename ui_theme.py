"""Sistema visual de CYBER DATA: tokens, CSS, componentes HTML y estilo Plotly.

Solo presentación: ningún componente calcula ni modifica datos del experimento.
Tema oscuro «centro de mando»: obsidiana #070B14, superficies #0E1525/#131C31.
Paletas categóricas validadas en modo oscuro (superficie #0E1525) con el validador de la
skill dataviz: pasarelas #F59E0B/#3B82F6 (ΔE CVD 32,8) y grupos #2DD4BF/#A78BFA/#EC4899
(ΔE CVD 11,6; el rosa #F472B6 propuesto daba 5,0 frente al turquesa con deuteranopía).
Todas superan 3:1 frente a la superficie; los grupos repiten su identidad con la forma.
"""
from __future__ import annotations

from html import escape
from typing import Iterable

import plotly.graph_objects as go
import streamlit as st

from bi_metrics import Kpi, number

# Tokens primitivos → semánticos (los mismos valores que las variables CSS de :root)
BG, SURFACE, SURFACE_2 = "#070B14", "#0E1525", "#131C31"
LINE, GRID, AXIS = "rgba(148,163,184,0.14)", "rgba(148,163,184,0.10)", "rgba(148,163,184,0.22)"
INK, TEXT, MUTED, SUBTLE = "#F8FAFC", "#E2E8F0", "#94A3B8", "#8A98AE"
AMBER = "#F59E0B"
BLUE = "#3B82F6"   # Cobalto en marcas de datos
SKY = "#38BDF8"    # Cobalto luminoso: acentos de interfaz
ALERT, CALM = "#F87171", "#34D399"
NEUTRAL = "#CBD5E1"
GATEWAY_COLORS = {"Ámbar": AMBER, "Cobalto": BLUE}
# Grupos con paleta propia, distinta de las pasarelas; sus ID son arbitrarios.
CLUSTER_COLORS = {"0": "#2DD4BF", "1": "#A78BFA", "2": "#EC4899"}
FONT = '"Plus Jakarta Sans", "Inter", system-ui, -apple-system, "Segoe UI", sans-serif'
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
    "live": '<span class="cd-dot" aria-hidden="true"></span>',
    "alert": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2 14.5 13.5h-13z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><rect x="7.3" y="6" width="1.4" height="4" rx=".7" fill="currentColor"/><circle cx="8" cy="11.6" r=".85" fill="currentColor"/></svg>',
}
# Emblema: escudo con tres nodos (los tres grupos) unidos al centro.
EMBLEM = ('<svg class="cd-emblem" viewBox="0 0 40 40" role="img" aria-label="CYBER DATA">'
          '<rect x=".5" y=".5" width="39" height="39" rx="10" fill="#101A30" stroke="rgba(148,163,184,.28)"/>'
          '<path d="M20 7.5 30.5 11v8.2c0 6.6-4.4 11.5-10.5 13.3C13.9 30.7 9.5 25.8 9.5 19.2V11z" fill="rgba(56,189,248,.08)" stroke="#38BDF8" stroke-width="1.6" stroke-linejoin="round"/>'
          '<path d="M20 19.5 14.8 15.6M20 19.5l5.2-3.9M20 19.5v6" stroke="#7DD3FC" stroke-width="1.2" stroke-opacity=".8"/>'
          '<circle cx="14.8" cy="15.6" r="2.1" fill="#2DD4BF"/><circle cx="25.2" cy="15.6" r="2.1" fill="#A78BFA"/>'
          '<circle cx="20" cy="25.5" r="2.1" fill="#EC4899"/><circle cx="20" cy="19.5" r="2.4" fill="#F8FAFC"/></svg>')

CSS = """
<style>
:root{
/* Primitivos */
--obsidian-950:#070B14;--obsidian-900:#0A101D;--obsidian-850:#0E1525;--obsidian-800:#131C31;--obsidian-750:#182238;
--slate-50:#F8FAFC;--slate-200:#E2E8F0;--slate-300:#CBD5E1;--slate-400:#94A3B8;--slate-450:#8A98AE;
--amber-500:#F59E0B;--sky-300:#7DD3FC;--sky-400:#38BDF8;--blue-500:#3B82F6;--blue-600:#2563EB;--blue-700:#1D4ED8;
--red-300:#FCA5A5;--red-400:#F87171;--emerald-300:#6EE7B7;--emerald-400:#34D399;--violet-300:#C4B5FD;
/* Semánticos */
--bg:var(--obsidian-950);--surface:var(--obsidian-850);--surface-2:var(--obsidian-800);--surface-3:var(--obsidian-750);--inset:var(--obsidian-900);
--line:rgba(148,163,184,.14);--line-strong:rgba(148,163,184,.26);--line-hover:rgba(148,163,184,.38);
--ink:var(--slate-50);--text:var(--slate-200);--muted:var(--slate-400);--subtle:var(--slate-450);
--brand:var(--blue-500);--brand-hi:var(--sky-400);--brand-text:var(--sky-300);--blue:var(--sky-400);--warm:var(--amber-500);
--alert:var(--red-400);--calm:var(--emerald-400);
--font-ui:"Plus Jakarta Sans","Inter",system-ui,-apple-system,"Segoe UI",sans-serif;
--font-num:"JetBrains Mono",ui-monospace,"SFMono-Regular",Menlo,monospace;
--radius:14px;--radius-sm:10px;--ease:cubic-bezier(.16,1,.3,1);
--shadow:0 1px 0 rgba(255,255,255,.03) inset,0 18px 40px -28px rgba(0,0,0,.9);
/* Componentes */
--card-bg:var(--surface);--card-border:var(--line);
--btn-bg:rgba(148,163,184,.07);--btn-bg-hover:rgba(148,163,184,.13);--btn-border:var(--line-strong);
--btn-primary:var(--blue-600);--btn-primary-hover:var(--blue-700);
--field-bg:var(--inset);--tip-bg:var(--surface-3)}
/* Superficies del navegador */
html{color-scheme:dark}
::selection{background:rgba(56,189,248,.32);color:#fff}
*{scrollbar-width:thin;scrollbar-color:#26324D transparent}
input,textarea{caret-color:var(--brand-hi)}
[data-testid="stApp"]{background:radial-gradient(1100px 420px at 12% -8%,rgba(59,130,246,.10),transparent 62%),
radial-gradient(800px 360px at 92% -12%,rgba(245,158,11,.05),transparent 60%),var(--bg)}
[data-testid="stApp"],[data-testid="stMarkdownContainer"]{font-family:var(--font-ui)}
.block-container{container:workspace / inline-size;max-width:1480px;padding:1.4rem 2rem 3rem}
[data-testid="stHeader"]{background:transparent;height:2rem}
[data-testid="stDecoration"]{display:none}
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"]{gap:1rem}
h1,h2,h3{letter-spacing:-.03em;color:var(--ink);font-family:var(--font-ui)}
[data-testid="stMain"] h3{font-size:1.02rem;font-weight:650;padding:0;line-height:1.4}
[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{color:var(--text)}
[data-testid="stMarkdownContainer"] strong{color:var(--ink)}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{font-size:.86rem;line-height:1.5;color:var(--muted)}
[data-testid="stCaptionContainer"]{opacity:1}
.num{font-family:var(--font-num);font-variant-numeric:tabular-nums;letter-spacing:-.02em}
/* Tarjetas */
[data-testid="stMain"] .stVerticalBlock[class*="st-key-card_"]{background:var(--card-bg);border:1px solid var(--card-border);border-radius:var(--radius);
box-shadow:var(--shadow);padding:18px 20px;transition:border-color .2s var(--ease)}
[data-testid="stMain"] .stVerticalBlock[class*="st-key-card_"]:hover{border-color:var(--line-strong)}
[data-testid="stMain"] .stVerticalBlock[class*="st-key-card_"] [data-testid="stVerticalBlock"]{gap:.75rem}
/* Pestañas: control segmentado oscuro */
[data-testid="stTabs"] [role="tablist"]{gap:4px;background:var(--inset);padding:4px;border-radius:12px;border:1px solid var(--line)}
[data-testid="stTabs"] [role="tab"]{height:40px;border-radius:8px;padding:0 18px;font-weight:600;background:transparent;flex:1;justify-content:center;
color:var(--muted);transition:color .15s,background-color .15s}
[data-testid="stTabs"] [role="tab"] p{font-family:var(--font-ui)}
[data-testid="stTabs"] [role="tab"]:hover{color:var(--ink);background:rgba(148,163,184,.06)}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{background:var(--surface-3);color:var(--ink);box-shadow:inset 0 0 0 1px var(--line-strong),0 6px 16px -10px rgba(0,0,0,.9)}
[data-testid="stTabs"] [role="tab"] .react-aria-SelectionIndicator{display:none}
[data-testid="stTabs"] [role="tabpanel"]{padding-top:.85rem}
/* Desplegables */
[data-testid="stExpander"]>details{background:var(--surface);border:1px solid var(--line)!important;border-radius:var(--radius)}
[data-testid="stExpander"]>details:hover{border-color:var(--line-strong)!important}
[data-testid="stExpander"]>details>summary{font-weight:600;color:var(--text)}
[data-testid="stExpander"]>details>summary:hover{color:var(--ink)}
[data-testid="stExpander"]>details>summary svg{color:var(--muted)}
/* Botones: secundario cristal, primario luminoso */
:is([data-testid="stBaseButton-secondary"],[data-testid="stDownloadButton"] button,[data-testid="stBaseButton-minimal"]){
background:var(--btn-bg);border:1px solid var(--btn-border);color:var(--text);backdrop-filter:blur(8px);
transition:background-color .18s var(--ease),border-color .18s var(--ease),color .18s,transform .18s var(--ease)}
:is([data-testid="stBaseButton-secondary"],[data-testid="stDownloadButton"] button):hover{background:var(--btn-bg-hover);border-color:var(--line-hover);color:var(--ink)}
:is([data-testid="stBaseButton-secondary"],[data-testid="stDownloadButton"] button):active{transform:translateY(1px)}
[data-testid="stBaseButton-primary"]{background:linear-gradient(180deg,var(--btn-primary),var(--btn-primary-hover));border:1px solid rgba(125,211,252,.35);color:#fff;
box-shadow:inset 0 1px 0 rgba(255,255,255,.18),0 8px 22px -10px rgba(59,130,246,.75);transition:filter .18s,box-shadow .18s var(--ease),transform .18s var(--ease)}
[data-testid="stBaseButton-primary"]:hover{filter:brightness(1.08);border-color:rgba(125,211,252,.6);
box-shadow:inset 0 1px 0 rgba(255,255,255,.22),0 12px 28px -10px rgba(56,189,248,.7)}
[data-testid="stBaseButton-primary"]:active{transform:translateY(1px)}
:is([data-testid="stBaseButton-primary"],[data-testid="stBaseButton-secondary"],[data-testid="stDownloadButton"] button):disabled{
background:rgba(148,163,184,.05);border-color:var(--line);color:#7C8BA1;box-shadow:none;filter:none;cursor:not-allowed}
[data-testid="stDownloadButton"] button [data-testid="stIconMaterial"]{color:var(--brand-hi)}
[data-testid="stBaseButton-primary"] p,[data-testid="stBaseButton-secondary"] p,[data-testid="stDownloadButton"] button p{font-weight:600;font-family:var(--font-ui)}
[data-testid="stBaseButton-primary"] p{color:#fff}
[data-testid="stMarkdownContainer"] :is(p,li,figcaption){text-wrap:pretty}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
/* Campos */
:is([data-testid="stSelectbox"],[data-testid="stMultiSelect"]) [data-baseweb="select"]>div,
[data-testid="stTextInput"] [data-baseweb="input"],[data-testid="stNumberInput"] [data-baseweb="input"]{
background:var(--field-bg);border-color:var(--line-strong);transition:border-color .15s}
:is([data-testid="stSelectbox"],[data-testid="stMultiSelect"]) [data-baseweb="select"]>div:hover,
[data-testid="stTextInput"] [data-baseweb="input"]:hover,[data-testid="stNumberInput"] [data-baseweb="input"]:hover{border-color:var(--line-hover)}
[data-testid="stWidgetLabel"] p{color:var(--muted);font-weight:600;font-size:.84rem}
[data-testid="stMultiSelect"] [data-baseweb="tag"]{background:rgba(56,189,248,.14);border:1px solid rgba(56,189,248,.35);color:var(--slate-200)}
[data-testid="stMultiSelect"] [data-baseweb="tag"] span{font-family:var(--font-num)}
[data-baseweb="popover"] [role="listbox"]{background:var(--surface-2);border:1px solid var(--line-strong)}
[data-testid="stSlider"] [role="slider"]{box-shadow:0 0 0 4px rgba(56,189,248,.18)}
[data-testid="stSliderTickBar"],[data-testid="stSliderThumbValue"]{font-family:var(--font-num);white-space:nowrap}
[data-testid="stSliderThumbValue"]{width:max-content}[data-testid="stSliderThumbValue"] *{white-space:nowrap;word-break:normal;overflow-wrap:normal}
[data-testid="stRadio"] label p{color:var(--text)}
[data-testid="stAlert"]{border-radius:var(--radius-sm)}
:is(button,input,[role="combobox"],[role="tab"],[role="slider"],summary,a,.cd-help):focus-visible{outline:2px solid var(--brand-hi);outline-offset:2px}
/* Métricas nativas restantes */
[data-testid="stMetricValue"]{font-family:var(--font-num);font-variant-numeric:tabular-nums;font-size:1.7rem;font-weight:600;letter-spacing:-.03em;color:var(--ink)}
[data-testid="stMetricLabel"] p{font-size:.86rem;font-weight:600;color:var(--muted)}
[data-testid="stMetricLabel"],[data-testid="stMetricLabel"] *{white-space:normal!important;overflow:visible!important;text-overflow:clip!important}
/* Panel lateral oscuro */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0B1222 0%,#080D18 100%);border-right:1px solid var(--line)}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:1rem}
[data-testid="stSidebar"] h3{font-size:.8rem;font-weight:650;color:var(--subtle);letter-spacing:.01em}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:var(--muted)}
[data-testid="stSidebar"] [data-testid="stExpander"]>details{background:rgba(148,163,184,.04)}
[data-testid="stSidebar"] hr{border-color:var(--line)}
.cd-side-brand{display:flex;align-items:center;gap:10px;margin:0 0 18px}
.cd-side-brand .cd-emblem{width:34px;height:34px}
.cd-side-brand b{display:block;font-size:.95rem;font-weight:750;letter-spacing:.04em;color:var(--ink)}
.cd-side-brand span{font-size:.78rem;color:var(--muted)}
/* Los encabezados HTML propios no llevan el enlace ancla de Streamlit */
:is(.cd-header,.cd-section,.cd-arch,.cd-card-head,.hm-hero,.hm-bento) [data-testid="stHeaderActionElements"]{display:none}
/* Rerun sin parpadeo: Streamlit no atenúa ni oculta lo ya dibujado mientras llega el siguiente lote. */
[data-stale="true"]{opacity:1!important;transition:none!important;filter:none!important}
/* El aviso del lote en curso flota en una esquina y no desplaza el panel. */
[data-testid="stMain"] [data-testid="stElementContainer"]:has([data-testid="stSpinner"]){position:absolute;width:0;height:0}
[data-testid="stMain"] .st-key-playback_timer{position:absolute;width:0;height:0;overflow:visible}
[data-testid="stMain"] [data-testid="stSpinner"]{position:fixed;right:20px;bottom:20px;z-index:1000;width:max-content;max-width:min(26rem,calc(100vw - 40px));
background:var(--surface-3);border:1px solid var(--line-strong);border-radius:10px;padding:10px 14px;box-shadow:0 14px 32px -10px rgba(0,0,0,.85)}
/* Cabecera de telemetría: sin animación de entrada; solo cambian sus valores. */
.cd-header{position:relative;overflow:hidden;background:radial-gradient(520px 180px at 0% 0%,rgba(56,189,248,.13),transparent 72%),
radial-gradient(420px 160px at 100% 0%,rgba(245,158,11,.06),transparent 70%),var(--surface);
border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:18px 22px 14px}
[data-testid="stMain"]:has(.st-key-card_controls) .cd-header{border-bottom-left-radius:0;border-bottom-right-radius:0;border-bottom-color:transparent}
[data-testid="stMain"] .stVerticalBlock.st-key-card_controls{margin-top:-1rem;border-top-left-radius:0;border-top-right-radius:0;
background:linear-gradient(180deg,var(--inset),var(--surface));padding:12px 22px}
.cd-header-top{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.cd-emblem{width:42px;height:42px;flex:none}
.cd-title{flex:1;min-width:220px}
.cd-title h1{font-size:1.35rem!important;font-weight:700!important;letter-spacing:-.03em;line-height:1.25;margin:0!important;padding:0!important}
.cd-title p{margin:2px 0 0;color:var(--muted)!important;font-size:.9rem!important}
.cd-badge{display:inline-flex;align-items:center;gap:8px;border-radius:999px;padding:6px 12px;font-size:.8rem;font-weight:650;white-space:nowrap;border:1px solid transparent}
.cd-badge svg{width:12px;height:12px}
.cd-dot{position:relative;width:8px;height:8px;border-radius:50%;background:currentColor;flex:none}
.cd-dot::after{content:"";position:absolute;inset:0;border-radius:50%;background:currentColor;animation:cdping 1.8s var(--ease) infinite}
@keyframes cdping{0%{transform:scale(1);opacity:.65}80%,100%{transform:scale(2.6);opacity:0}}
.cd-badge.live{background:rgba(56,189,248,.10);color:var(--sky-300);border-color:rgba(56,189,248,.38)}
.cd-badge.done{background:rgba(52,211,153,.10);color:var(--emerald-300);border-color:rgba(52,211,153,.32)}
.cd-badge.paused{background:rgba(148,163,184,.08);color:var(--slate-300);border-color:var(--line-strong)}
.cd-badge.error{background:rgba(248,113,113,.10);color:var(--red-300);border-color:rgba(248,113,113,.35)}
.cd-badge.review{background:rgba(167,139,250,.10);color:var(--violet-300);border-color:rgba(167,139,250,.35)}
.cd-progress{margin-top:16px}
.cd-progress-row{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:.84rem;color:var(--muted);margin-bottom:8px}
.cd-progress-row strong{color:var(--ink);font-weight:600}
.cd-track{position:relative;height:8px;background:rgba(148,163,184,.12);border-radius:999px}
.cd-fill{height:100%;background:linear-gradient(90deg,var(--blue-600),var(--sky-400));border-radius:999px;
box-shadow:0 2px 10px -2px rgba(56,189,248,.55);transition:width .5s var(--ease)}
.cd-tick{position:absolute;top:-3px;width:2px;height:14px;margin-left:-1px;border-radius:1px;background:var(--line-hover)}
.cd-tick.reached{background:var(--sky-300)}
.cd-marks{position:relative;height:18px;font:500 .72rem/1 var(--font-num);font-variant-numeric:tabular-nums;color:var(--subtle)}
.cd-marks span{position:absolute;top:6px;transform:translateX(-50%);white-space:nowrap}
.cd-marks span.reached{color:var(--sky-300)}
.cd-marks span:first-child,.cd-marks span:nth-child(2){transform:none}.cd-marks span:last-child{transform:translateX(-100%)}
.cd-run-note{margin:6px 0 0!important;font-size:.84rem!important;color:var(--muted)!important;overflow-wrap:anywhere}
/* KPI */
.cd-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px 14px}
.cd-kpis.cols-4{margin:8px 0 12px}
.cd-kpis.cols-2{grid-template-columns:repeat(auto-fit,minmax(min(195px,100%),1fr))}.cd-kpis.cols-1{grid-template-columns:1fr}
.cd-kpi{display:grid;grid-row:span 4;grid-template-rows:subgrid;row-gap:6px;min-width:0;background:linear-gradient(180deg,var(--surface-2),var(--surface));
border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:14px 16px;transition:border-color .2s var(--ease)}
.cd-kpi:hover{border-color:var(--line-strong)}
.stVerticalBlock[class*="st-key-card_"] .cd-kpi{background:transparent;border:0;box-shadow:none;padding:4px 2px}
.cd-kpi-head{display:grid;grid-template-columns:minmax(0,1fr) auto;align-content:start;align-items:start;gap:6px}
.cd-kpi-label{display:flex;align-items:baseline;gap:4px;min-width:0;font-size:.86rem;font-weight:600;color:var(--muted);line-height:1.35}
.cd-kpi-dot{flex:none;width:8px;height:8px;border-radius:50%;background:var(--accent);align-self:center;margin-right:3px}
.cd-kpi-label .cd-help{align-self:flex-start;margin-top:-3px}
.cd-kind{flex:none;font-size:.72rem;font-weight:600;color:var(--slate-300);background:rgba(148,163,184,.08);border:1px solid var(--line);border-radius:6px;padding:2px 7px}
.cd-kpi-value{white-space:nowrap;font-family:var(--font-num);font-variant-numeric:tabular-nums;font-size:1.9rem;font-weight:600;letter-spacing:-.04em;color:var(--ink);line-height:1.1}
.cd-delta{place-self:start;white-space:nowrap;display:inline-flex;align-items:center;gap:4px;font-family:var(--font-num);font-variant-numeric:tabular-nums;font-size:.8rem;font-weight:600;border-radius:999px;padding:2px 9px 2px 6px;border:1px solid transparent}
.cd-delta svg{width:13px;height:13px}
.cd-delta.alert{background:rgba(248,113,113,.12);color:var(--red-300);border-color:rgba(248,113,113,.25)}
.cd-delta.calm{background:rgba(52,211,153,.12);color:var(--emerald-300);border-color:rgba(52,211,153,.25)}
.cd-delta.neutral{background:rgba(148,163,184,.10);color:var(--slate-300);border-color:var(--line)}
.cd-kpi-note{grid-row:4;font-size:.82rem;line-height:1.45;color:var(--muted)}
.cd-more-kpis{display:none}
/* Ayuda contextual */
.cd-help{display:inline-grid;place-items:center;vertical-align:middle;width:24px;height:24px;padding:0;flex:none;
border:0;border-radius:50%;background:transparent;color:var(--subtle);cursor:pointer;transition:color .15s,background-color .15s}
.cd-help svg{width:15px;height:15px}
.cd-help:hover,.cd-help:focus-visible{background:rgba(56,189,248,.12);color:var(--brand-hi)}
.cd-tip{position:fixed;box-sizing:border-box;width:min(18rem,calc(100vw - 20px));max-height:calc(100dvh - 20px);overflow:auto;
background:var(--tip-bg);color:var(--slate-200);border:1px solid var(--line-strong);border-radius:10px;padding:10px 12px;
box-shadow:0 14px 32px -10px rgba(0,0,0,.85);font:400 .86rem/1.5 var(--font-ui);text-align:left}
@supports (top:anchor(bottom)){
  .cd-tip{position-anchor:auto;inset:auto;top:anchor(bottom);left:clamp(10px,calc(anchor(center) - 9rem),calc(100vw - 18rem - 10px));
    margin:4px 0 0;position-try-fallbacks:flip-block}
}
/* Cabecera de tarjeta e insight */
.cd-card-head{display:flex;flex-direction:column;gap:2px}
.cd-card-head h3{display:flex;align-items:center;gap:6px;font-size:1rem;font-weight:650;margin:0;padding:0;color:var(--ink)}
.cd-card-head p{margin:0;font-size:.85rem;color:var(--muted)!important;line-height:1.45}
.cd-section{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;margin:.5rem 0 .35rem}
.cd-section h2{font-size:1.2rem;font-weight:700;margin:0;padding:0}
.cd-section p{margin:3px 0 0;font-size:.88rem;color:var(--muted)!important}
.cd-insight{display:flex;gap:11px;align-items:flex-start;background:color-mix(in oklab,var(--tone,#38BDF8) 8%,var(--surface));
border:1px solid color-mix(in oklab,var(--tone,#38BDF8) 30%,transparent);border-radius:var(--radius-sm);padding:11px 14px}
.cd-insight svg{width:18px;height:18px;flex:none;color:var(--tone,#38BDF8);margin-top:1px}
.cd-insight b{display:block;font-size:.88rem;color:var(--ink);margin-bottom:2px}
.cd-insight span{font-size:.86rem;color:color-mix(in oklab,var(--tone,#38BDF8) 16%,var(--slate-300));line-height:1.5}
.cd-swatch{display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--c);margin-right:6px;vertical-align:baseline}
/* Vista previa del flujo (estado sin iniciar) */
.cd-arch{background:radial-gradient(640px 240px at 50% 0%,rgba(59,130,246,.09),transparent 70%),var(--surface);
border:1px solid var(--line);border-radius:var(--radius);padding:24px 24px 20px}
.cd-arch h2{font-size:1.2rem!important;font-weight:700!important;margin:0 0 6px!important;padding:0!important}
.cd-arch>p{color:var(--muted)!important;max-width:74ch;margin:0 0 18px!important;font-size:.94rem!important;line-height:1.6}
.cd-flow{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}
.cd-flow li{position:relative;background:var(--inset);border:1px solid var(--line);border-radius:12px;padding:14px 14px 12px;min-width:0;margin:0}
.cd-flow li::after{content:"";position:absolute;top:28px;right:-13px;width:12px;height:2px;background:linear-gradient(90deg,var(--line-hover),var(--sky-400))}
.cd-flow li:last-child::after{display:none}
.cd-flow .st{display:flex;align-items:center;gap:8px;margin-bottom:8px}
.cd-flow .st i{width:8px;height:8px;border-radius:50%;background:var(--c,#38BDF8);flex:none}
.cd-flow b{font-size:.92rem;color:var(--ink)}
.cd-flow code{display:block;background:none;padding:0;font:600 1.05rem/1.2 var(--font-num);font-variant-numeric:tabular-nums;color:var(--ink);letter-spacing:-.02em}
.cd-flow span{display:block;font-size:.8rem;color:var(--muted);line-height:1.45;margin-top:4px}
.cd-arch .cd-qa{margin-top:16px}
/* Grupos */
.cd-group{border:1px solid color-mix(in oklab,var(--c) 30%,transparent);border-radius:var(--radius-sm);padding:12px 14px;margin-bottom:10px;
background:color-mix(in oklab,var(--c) 6%,var(--surface))}
.cd-group-name{font-size:.84rem;font-weight:650;color:var(--ink);margin-bottom:4px}
.cd-group-value{font-family:var(--font-num);font-variant-numeric:tabular-nums;font-size:1.3rem;font-weight:600;color:var(--ink)}
.cd-group-value small{font-family:var(--font-ui);font-size:.8rem;font-weight:500;color:var(--muted);margin-left:4px}
.cd-group-body{font-size:.84rem;color:color-mix(in oklab,var(--c) 14%,var(--slate-300));line-height:1.55}
/* Guía de defensa */
.cd-guide{display:grid;gap:8px;min-width:0}
.cd-guide .guide-row{display:grid;grid-template-columns:minmax(0,4fr) minmax(0,1fr);align-items:start;border:1px solid var(--line);border-radius:10px;
background:rgba(148,163,184,.03);transition:border-color .15s}
.cd-guide .guide-row:hover{border-color:var(--line-strong)}
.cd-guide summary{display:grid;grid-template-columns:1rem minmax(0,1fr) minmax(0,2fr);
align-items:baseline;gap:12px;cursor:pointer;padding:12px;font-size:.88rem;line-height:1.5;overflow-wrap:anywhere;color:var(--text)}
.cd-guide summary strong{color:var(--ink)}
.cd-guide summary::-webkit-details-marker{display:none}
.cd-guide summary::before{content:"";width:7px;height:7px;border:solid var(--muted);border-width:0 2px 2px 0;transform:rotate(-45deg);transition:transform .2s var(--ease)}
.cd-guide details[open] summary::before{transform:rotate(45deg)}
.cd-guide .guide-fact{font-weight:500;font-variant-numeric:tabular-nums;color:var(--slate-300)}
.cd-guide .guide-view{padding:12px;color:var(--muted);font-size:.82rem;line-height:1.5}
.cd-guide dl{display:grid;grid-template-columns:fit-content(10rem) 1fr;gap:6px 14px;border-top:1px solid var(--line);
margin:0;padding:12px;color:var(--muted);font-size:.86rem}
.cd-guide dt{font-weight:600;color:var(--slate-300)}.cd-guide dd{margin:0}
.cd-qa{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}
.cd-qa div{border:1px solid var(--line);border-radius:var(--radius-sm);padding:12px 14px;background:rgba(148,163,184,.04)}
.cd-qa b{display:block;font-size:.84rem;color:var(--muted);font-weight:600;margin-bottom:4px}
.cd-qa span{font-size:.9rem;color:var(--text);line-height:1.5;font-variant-numeric:tabular-nums}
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
@container workspace (max-width:900px){
  .cd-flow{grid-template-columns:repeat(3,minmax(0,1fr))}.cd-flow li:nth-child(3)::after{display:none}
}
@container workspace (max-width:799px){
  [data-testid="stMain"] :is(.st-key-morris_charts,.st-key-map_charts,.st-key-map_selection,.st-key-comparison_charts){grid-template-columns:minmax(0,1fr)}
  :is(.st-key-morris_charts,.st-key-map_charts,.st-key-comparison_charts) .cd-card-head{min-height:0}
  [data-testid="stMain"] .st-key-map_filters,.cd-kpis.cols-4{grid-template-columns:repeat(2,minmax(0,1fr))}
  .cd-flow{grid-template-columns:repeat(2,minmax(0,1fr))}.cd-flow li::after{display:none}
}
@container workspace (max-width:540px){
  .cd-header{padding:12px 14px}.cd-header-top{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}
  .cd-header-top>.cd-emblem,.cd-title p,.cd-marks{display:none}.cd-title{min-width:0}
  .cd-title h1{font-size:1.02rem!important}.cd-badge{font-size:.74rem;padding:4px 8px}
  .cd-progress{margin-top:8px}.cd-progress-row{gap:2px 8px;line-height:1.35}.cd-track{height:6px}
  [data-testid="stMain"] .stVerticalBlock.st-key-card_controls{padding:12px 14px}
  .cd-kpis{gap:8px}.cd-kpis.cols-4 .cd-kpi{padding:10px}
  .cd-kpis.cols-4 .cd-kpi-head{grid-template-columns:minmax(0,1fr);gap:5px}
  .cd-kpis.cols-4 .cd-kind{grid-row:1;justify-self:start}
  .cd-more-kpis{display:flex;grid-column:1/-1;align-items:center;gap:8px;width:fit-content;min-height:32px;
    color:var(--muted);font-size:.85rem;cursor:pointer}
  .cd-more-kpis input{accent-color:var(--brand-hi)}
  .cd-kpis.cols-4{reading-flow:grid-order}
  .cd-more-kpis{order:1}
  .cd-kpi.context{order:2}
  .cd-kpis:has(.cd-more-kpis input:not(:checked)) .cd-kpi.context{display:none}
  .cd-kpi-value{font-size:1.55rem}
  .cd-arch{padding:16px}.cd-flow{grid-template-columns:minmax(0,1fr)}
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


MILESTONES = ((0, "0"), (300, "300 · ajuste"), (3000, "3.000 · mitad"), (6000, "6.000"))


def app_header(*, status: str, tone: str, events: int, total: int, detail: str, meta: str, note: str = "") -> None:
    """Cabecera de telemetría: identidad, estado de la sesión y progreso con sus hitos."""
    icon = {"live": "live", "done": "check", "paused": "pause", "error": "alert", "review": "check"}[tone]
    share = 0 if total == 0 else max(0.0, min(1.0, events/total))

    def reached(milestone: int) -> str:
        return " reached" if milestone and events >= milestone else ""

    marks = "".join(f'<span class="{reached(m).strip()}" style="left:{100*m/total:.4f}%">{escape(label)}</span>'
                    for m, label in MILESTONES)
    ticks = "".join(f'<i class="cd-tick{reached(m)}" style="left:{100*m/total:.4f}%"></i>' for m, _ in MILESTONES[1:-1])
    note_html = f'<p class="cd-run-note">{escape(note)}</p>' if note else ""
    st.markdown(
        f'<header class="cd-header"><div class="cd-header-top">{EMBLEM}'
        f'<div class="cd-title"><h1>Observatorio de autenticación</h1>'
        f'<p>Ámbar como referencia, Cobalto bajo observación: del volumen de fallos al alcance sobre las cuentas.</p></div>'
        f'<span class="cd-badge {tone}" role="status">{ICONS[icon]}{escape(status)}</span></div>'
        f'<div class="cd-progress"><div class="cd-progress-row"><span>Evento <strong class="num">{number(events)}</strong>'
        f' de <span class="num">{number(total)}</span> · {escape(meta)}</span><span>{escape(detail)}</span></div>'
        f'<div class="cd-track" role="progressbar" aria-label="Eventos procesados" aria-valuemin="0" aria-valuemax="{total}" aria-valuenow="{events}">'
        f'<div class="cd-fill" style="width:{100*share:.3f}%"></div>{ticks}</div>'
        f'<div class="cd-marks" aria-hidden="true">{marks}</div></div>{note_html}</header>',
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
            f'<div class="cd-kpi-head"><span class="cd-kpi-label"><i class="cd-kpi-dot" aria-hidden="true"></i>'
            f'<span>{escape(card.label)}</span>{helper}</span>'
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


def insight(title: str, body: str, *, tone: str = SKY, lead: bool = False) -> None:
    st.markdown(f'<div class="cd-insight{" lead" if lead else ""}" style="--tone:{tone}">{ICONS["insight"]}'
                f'<div><b>{escape(title)}</b><span>{escape(body)}</span></div></div>', unsafe_allow_html=True)


def swatch(color: str, label: str) -> str:
    return f'<span class="cd-swatch" style="--c:{color}" aria-hidden="true"></span>{escape(label)}'


def chart_style(fig: go.Figure, *, height: int = 330, legend: bool = True) -> go.Figure:
    """Plotly en modo oscuro: fondo transparente, rejilla tenue y tooltip sobre superficie oscura."""
    fig.update_layout(template="plotly_dark", height=height, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font={"family": FONT, "size": 13, "color": TEXT},
                      separators=",.", margin={"l": 8, "r": 12, "t": 34 if legend else 12, "b": 8},
                      legend={"orientation": "h", "yanchor": "bottom", "y": 1.0, "x": 0, "title": None,
                              "font": {"size": 12, "color": TEXT}, "traceorder": "normal", "itemwidth": 30,
                              "bgcolor": "rgba(0,0,0,0)"},
                      showlegend=legend,
                      hoverlabel={"bgcolor": SURFACE_2, "bordercolor": "rgba(148,163,184,0.45)", "align": "left",
                                  "font": {"family": FONT, "color": INK, "size": 13}},
                      modebar={"orientation": "h", "bgcolor": "rgba(0,0,0,0)", "color": SUBTLE, "activecolor": INK},
                      uirevision="preserve-view")
    # La separación evita que la etiqueta inferior del eje Y choque con la primera fecha.
    fig.update_xaxes(showgrid=False, zeroline=False, automargin=True, linecolor=AXIS, ticks="",
                     title_font={"size": 12, "color": MUTED}, tickfont={"family": FONT_NUM, "size": 11, "color": MUTED},
                     ticklabelstandoff=6)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True, linecolor=AXIS,
                     title_font={"size": 12, "color": MUTED}, tickfont={"family": FONT_NUM, "size": 11, "color": MUTED},
                     ticklabelstandoff=6)
    return fig


def plot(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, width="stretch", key=key, config=PLOT_CONFIG, theme=None)
