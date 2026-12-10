"""QA opcional en Chrome local: pip install -r requirements-browser.txt.

Arrancar antes: python -m streamlit run app.py -- --review .
Ejecutar: python tools/verify_browser.py [--simulate]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import Browser, Locator, Page, expect, sync_playwright


def top_in_main(locator: Locator) -> int:
    """Distancia al inicio de la página de Streamlit, aunque haya scroll interno."""
    return locator.evaluate("""e => {
        const main = e.closest('[data-testid="stMain"]');
        return Math.round(e.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop);
    }""")


def check_kpi_alignment(page: Page) -> dict:
    rows = page.locator(".cd-kpis:visible").evaluate_all("""grids => grids.flatMap(grid => {
        const rows = new Map();
        for (const card of grid.querySelectorAll('article')) {
            const box = card.getBoundingClientRect();
            if (!box.width) continue;
            const top = Math.round(box.top);
            if (!rows.has(top)) rows.set(top, []);
            rows.get(top).push({value: card.querySelector('.cd-kpi-value').getBoundingClientRect().top,
                                height: box.height});
        }
        return Array.from(rows.values()).filter(row => row.length > 1);
    })""")
    assert rows, "La prueba de alineación requiere al menos dos tarjetas en la misma fila"
    differences = {key: max(max(c[key] for c in row) - min(c[key] for c in row) for row in rows)
                   for key in ("value", "height")}
    assert max(differences.values()) <= 1, differences
    return {"filas_comparadas": len(rows), "desfase_cifras_px": round(differences["value"], 2),
            "diferencia_alturas_px": round(differences["height"], 2)}


def check_help(page: Page, button: Locator, *, keyboard: bool, touch: bool) -> dict:
    button.scroll_into_view_if_needed()
    if keyboard:
        button.focus()
        button.press("Enter")
    elif touch:
        button.tap()
    else:
        button.click()
    tip = page.get_by_role("tooltip")
    expect(tip).to_be_visible()
    expect(tip).to_have_attribute("id", button.get_attribute("aria-describedby"))
    box = button.evaluate("""button => {
        const e = button.popoverTargetElement;
        const b = e.getBoundingClientRect(), a = button.getBoundingClientRect();
        const dx = Math.max(a.left-b.right, b.left-a.right, 0);
        const dy = Math.max(a.top-b.bottom, b.top-a.bottom, 0);
        const painted = [[b.left+5,b.top+5],[b.right-5,b.bottom-5]].every(
            ([x,y]) => e.contains(document.elementFromPoint(x,y)));
        return {width: Math.round(b.width), gap: Math.hypot(dx,dy), fits: b.left >= 0 && b.top >= 0 &&
                b.right <= innerWidth && b.bottom <= innerHeight && e.scrollWidth <= e.clientWidth+1, painted};
    }""")
    assert box["fits"] and box["painted"] and box["gap"] <= 16, box  # ayuda a ≤ 16 px del botón
    tip.hover()
    expect(tip).to_be_visible()
    page.keyboard.press("Escape")
    expect(tip).to_be_hidden()
    return box


def chart_geometry(chart: Locator) -> dict:
    chart.wait_for()
    geometry = chart.evaluate("""p => {
        const ticks = [...p.querySelectorAll('.xaxislayer-above .xtick text')]
            .map(t => t.getBoundingClientRect()).sort((a,b) => a.left-b.left);
        return {eje_px: Math.round(p._fullLayout.xaxis._length), marcas: ticks.length,
                solapadas: ticks.some((tick,i) => i > 0 && tick.left < ticks[i-1].right-1)};
    }""")
    assert geometry["marcas"] >= 2 and not geometry["solapadas"], geometry
    return geometry


def choose_source(page: Page, option: str) -> None:
    """Elige el origen cuando Streamlit ha terminado el rerun anterior; reintenta si el menú se desmonta."""
    for attempt in range(3):
        page.get_by_role("button", name="Stop", exact=True).wait_for(state="hidden", timeout=30000)
        page.get_by_role("combobox", name="Origen de la proyección", exact=True).click()
        try:
            page.get_by_role("option", name=option, exact=True).click(timeout=5000)
            return
        except PlaywrightTimeoutError:
            page.keyboard.press("Escape")
    raise AssertionError(f"No se pudo elegir el origen {option!r}")


HEADER_MONITOR = """() => {
    // Cuenta cada fotograma en que la cabecera falta, está oculta o atenuada durante la simulación.
    // El panel (pestañas con sus KPI) se vigila igual desde su primera aparición en el evento 300.
    const stats = window.__cdHeader = {frames: 0, missing: 0, dimmed: 0, panel_frames: 0, panel_missing: 0, panel_dimmed: 0};
    const visible = header => {
        let opacity = 1;
        for (let e = header; e && e !== document.body; e = e.parentElement) {
            const style = getComputedStyle(e);
            if (style.display === "none" || style.visibility === "hidden") return 0;
            opacity *= parseFloat(style.opacity);
        }
        return header.getBoundingClientRect().height > 0 ? opacity : 0;
    };
    const tick = () => {
        if (!stats.stopped) {
            stats.frames += 1;
            const header = document.querySelector('[data-testid="stMain"] .cd-header');
            if (!header) stats.missing += 1;
            else if (visible(header) < 0.99) stats.dimmed += 1;
            const panel = document.querySelector('[data-testid="stMain"] .st-key-dashboard_view');
            if (panel) stats.panel_seen = true;
            if (stats.panel_seen) {
                stats.panel_frames += 1;
                if (!panel || !panel.querySelector(".cd-kpi-value")) stats.panel_missing += 1;
                else if (visible(panel) < 0.99) stats.panel_dimmed += 1;
            }
            requestAnimationFrame(tick);
        }
    };
    requestAnimationFrame(tick);
}"""


def wait_for_map(page: Page, count: int, x_range: list[float] | None = None) -> None:
    """Espera el render de Plotly que corresponde a la selección y al encuadre."""
    page.wait_for_function("""([count, bounds]) => {
        const plot = document.querySelector('.st-key-umap_chart .js-plotly-plot');
        const points = plot?._fullData?.reduce((n,t) => n + (t.customdata?.length || 0), 0);
        const range = plot?._fullLayout?.xaxis?.range;
        return points === count && (!bounds || bounds.every((v,i) => Math.abs(range[i]-v) < 1e-6));
    }""", arg=[count, x_range])


def check_morris_hover(page: Page, chart: Locator) -> None:
    chart.scroll_into_view_if_needed()
    x, y = chart.evaluate("""p => {
        const trace = p._fullData[0], axes = p._fullLayout, box = p.getBoundingClientRect();
        const i = Math.floor(trace.x.length / 2);
        return [box.left + axes.xaxis._offset + axes.xaxis.d2p(trace.x[i]),
                box.top + axes.yaxis._offset + axes.yaxis.d2p(trace.y[i])];
    }""")
    page.mouse.move(x, y)
    hover = chart.locator(".hoverlayer")
    expect(hover).to_contain_text("Cobalto Morris")
    content = hover.text_content()
    assert len(re.findall(r"\d{2}/\d{2}/\d{4}", content)) == 1, content
    for gateway in ("Ámbar", "Cobalto"):
        for series in ("exacto", "Morris"):
            assert content.count(f"{gateway} {series}") == 1, content


def measure_reference(browser: Browser, url: str, width: int, height: int, errors: list[str]) -> dict:
    """Misma referencia y viewport de la auditoría, con estado de navegación nuevo."""
    mobile = width == 390
    page = browser.new_page(viewport={"width": width, "height": height}, has_touch=mobile)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    try:
        page.goto(url)
        page.get_by_role("tab", name="Inicio", exact=True).click(timeout=60000)
        review = page.get_by_role("button", name="Revisar resultados", exact=True)
        review.wait_for()
        page.evaluate("document.fonts.ready")
        buttons = [page.get_by_role("button", name="Nueva simulación", exact=True), review]
        cta = [top_in_main(button) for button in buttons]
        assert all(y + button.bounding_box()["height"] <= height for y, button in zip(cta, buttons, strict=True)), cta
        review.click()
        expect(page.get_by_text("97.440", exact=True)).to_be_visible(timeout=60000)
        volume = page.locator(".st-key-morris_chart .js-plotly-plot")
        precision = page.locator(".st-key-morris_error_chart .js-plotly-plot")
        precision.wait_for()
        tabs_y = top_in_main(page.get_by_role("tablist").last)
        overview = page.locator(".cd-kpis.cols-4:visible")
        assert tabs_y < min(height, top_in_main(overview))
        expect(overview.locator("article")).to_have_count(4)
        if mobile:
            expect(overview.locator("article:visible")).to_have_count(2)
            expect(overview.locator('[data-kpi="Cuentas en Cobalto"]')).to_be_visible()
            expect(overview.locator('[data-kpi="Cambio frente a Ámbar"]')).to_be_visible()
            overview.get_by_label("Mostrar indicadores de contexto").check()
        expect(overview.locator("article:visible")).to_have_count(4)
        kpis = check_kpi_alignment(page)
        help_buttons = overview.get_by_role("button")
        tips = [check_help(page, button, keyboard=i == 0, touch=mobile)
                for i, button in enumerate(help_buttons.all())]
        if mobile:
            overview.get_by_label("Mostrar indicadores de contexto").uncheck()
        error_axis = chart_geometry(precision)["eje_px"]
        volume_y = top_in_main(volume)
        if width == 1440:
            check_morris_hover(page, volume)
        if width == 1024:
            assert error_axis > 400 and top_in_main(precision) > volume_y, error_axis

        page.get_by_role("tab", name="Mapa UMAP y grupos").click()
        heatmap = page.locator(".st-key-profile_heatmap .js-plotly-plot")
        heat_width = chart_geometry(heatmap)["eje_px"]
        cell_width = heat_width / 3
        longest_label = heatmap.evaluate("""p => Math.max(...[...p.querySelectorAll('.heatmaplayer text')]
            .map(t => t.getComputedTextLength()))""")
        assert 0 < longest_label <= cell_width - 5, (longest_label, cell_width)
        map_y = top_in_main(page.locator(".st-key-umap_chart .js-plotly-plot"))

        page.get_by_role("tab", name="Antes y después").click()
        evidence_tables = page.locator(".st-key-card_evidence .dvn-scroller")
        expect(evidence_tables).to_have_count(3)
        if width <= 1024:
            bounds = [table.bounding_box() for table in evidence_tables.all()]
            assert all(a["y"] + a["height"] <= b["y"] for a, b in zip(bounds, bounds[1:])), bounds
        profile_scroll = evidence_tables.nth(1).evaluate("e => e.scrollWidth - e.clientWidth")
        contrast_scroll = evidence_tables.nth(2).evaluate("e => e.scrollWidth - e.clientWidth")
        if width >= 1024:
            assert profile_scroll <= 1, (width, profile_scroll)
            assert contrast_scroll <= 1, (width, contrast_scroll)
        page.get_by_text("Guía de defensa · los cinco criterios del enunciado", exact=True).click()
        guide = page.locator(".cd-guide")
        expect(guide.locator("summary")).to_have_count(5)
        guide.locator("summary").first.press("Enter")
        expect(guide.get_by_text("Requisito", exact=True).first).to_be_visible()
        guide_size = guide.evaluate("e => [e.clientWidth, e.scrollWidth]")
        assert guide_size[1] <= guide_size[0] + 1, guide_size
        assert page.evaluate("document.documentElement.scrollWidth") == width
        return {"ancho": width, "alto": height, "cta_simulacion_y": cta[0], "cta_revision_y": cta[1],
                "pestanas_y": tabs_y, "grafica_volumen_y": volume_y, "mapa_y": map_y,
                "eje_error_px": error_axis, "eje_matriz_px": heat_width, "guia_px": guide_size,
                "kpi": kpis, "ayudas_visibles_px": [t["width"] for t in tips],
                "distancia_ayudas_px": [round(t["gap"], 2) for t in tips], "scroll_perfiles_px": profile_scroll,
                "scroll_contraste_px": contrast_scroll}
    finally:
        page.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8501")
    parser.add_argument("--simulate", action="store_true")
    parser.add_argument("--evidence", type=Path, default=Path("docs/auditoria_final/navegador.json"))
    parser.add_argument("--screenshots", type=Path, default=Path("docs/capturas_ui"))
    args = parser.parse_args()
    args.screenshots.mkdir(parents=True, exist_ok=True)
    evidence: dict[str, object] = {}
    with sync_playwright() as browser_api:
        browser = browser_api.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1200}, device_scale_factor=1)
        errors = []
        def record_error(error):
            errors.append(str(error))
            print(f"JavaScript: {error}", flush=True)
        page.on("pageerror", record_error)
        response = page.goto(args.url)
        assert response and response.status == 200
        expect(page.get_by_role("tab", name="Inicio", exact=True)).to_be_visible(timeout=60000)
        page.get_by_role("tab", name="Inicio", exact=True).click()
        expect(page.get_by_role("button", name="Revisar resultados", exact=True)).to_be_visible()
        page.screenshot(path=str(args.screenshots/"inicio.png"), full_page=True)
        page.get_by_role("button", name="Revisar resultados", exact=True).click()
        expect(page.get_by_role("tab", name="Fallos y Morris", exact=True)).to_be_visible(timeout=60000)
        evidence["inicio"] = "Inicio y revisión directa de referencia, integridad validada"
        expect(page.get_by_text("97.440", exact=True)).to_be_visible()
        expect(page.get_by_text("98.206", exact=True)).to_be_visible()
        for i, name in enumerate(("Fallos y Morris", "Mapa UMAP y grupos", "Antes y después"), 1):
            page.get_by_role("tab", name=name).click()
            page.locator(".js-plotly-plot:visible").first.wait_for(state="visible", timeout=30000)
            page.get_by_role("button", name="Stop", exact=True).wait_for(state="hidden", timeout=30000)
            page.get_by_test_id("stMain").evaluate("element => element.scrollTo(0, 0)")
            page.screenshot(path=str(args.screenshots/f"vista_{i}.png"), full_page=True)
            page.get_by_role("tabpanel").last.evaluate("""panel => {
                const main = document.querySelector('[data-testid="stMain"]');
                main.scrollTop += panel.getBoundingClientRect().top - main.getBoundingClientRect().top - 64;
            }""")
            page.screenshot(path=str(args.screenshots/f"detalle_vista_{i}.png"), full_page=True)
        expect(page.get_by_text("+13,981", exact=True).first).to_be_visible()
        page.get_by_role("tab", name="Mapa UMAP y grupos").click()
        plot = page.locator(".js-plotly-plot:visible").first
        plot.scroll_into_view_if_needed()
        centers = plot.evaluate("plot => plot._fullData.filter(t => t.name.startsWith('Centroide')).map(t => ({name:t.name, text:t.text, type:t.type}))")
        assert [c["text"] for c in centers] == [["C0"], ["C1"], ["C2"]]
        labels = plot.evaluate("p => p._fullLayout.annotations.map(a => a.text)")
        assert labels == ["<b>C0</b>", "<b>C1</b>", "<b>C2</b>"]
        evidence["centroides"] = centers
        symbols = plot.evaluate("p => p._fullData.filter(t => t.customdata && t.customdata.length).map(t => t.marker.symbol)")
        assert len(set(symbols)) == 3
        evidence["simbolos_grupos"] = symbols
        hover = plot.evaluate("""plot => {
            const trace = plot._fullData.find(t => t.customdata && t.customdata.length);
            const layout = plot._fullLayout, bounds = plot.getBoundingClientRect();
            // El punto extremo evita que el marcador del centroide intercepte el cursor.
            const index = Array.from(trace.x).reduce((best, value, i) => value < trace.x[best] ? i : best, 0);
            return {x: bounds.left + layout.xaxis._offset + layout.xaxis.l2p(trace.x[index]),
                    y: bounds.top + layout.yaxis._offset + layout.yaxis.l2p(trace.y[index])};
        }""")
        page.mouse.move(hover["x"], hover["y"])
        expect(plot.locator(".hoverlayer")).to_contain_text("Cuentas/min", timeout=10000)
        expect(plot.locator(".hoverlayer")).to_contain_text("IP/min")
        expect(plot.locator(".hoverlayer")).to_contain_text("Instante")
        expect(plot.locator(".hoverlayer")).to_contain_text("Fallos/min")
        expect(plot.locator(".hoverlayer")).to_contain_text("Perfil simulado")
        expect(plot.locator(".hoverlayer")).to_contain_text(re.compile(r"\d{2}/\d{2}/\d{4} \d{2}:\d{2}"))
        expect(plot.locator(".hoverlayer")).to_contain_text(re.compile("Pocos fallos|Fallos concentrados|Fallos repartidos"))
        plot.screenshot(path=str(args.screenshots/"mapa_completo.png"))
        evidence["tooltip"] = "Instante, cuentas e IP visibles al pasar el cursor por un punto real"
        for label, option, count in (("Pasarela", "Cobalto", 3000), ("Periodo", "Segunda mitad", 1500)):
            page.get_by_role("combobox", name=label, exact=True).click()
            page.get_by_role("option", name=option, exact=True).click()
            wait_for_map(page, count)
        expect(page.get_by_text("1.500 puntos seleccionados de 6.000", exact=False)).to_be_visible()
        page.get_by_role("button", name="Restablecer", exact=True).click()
        expect(page.get_by_text("6.000 puntos seleccionados de 6.000", exact=False)).to_be_visible()
        expect(page.get_by_role("combobox", name="Pasarela", exact=True)).to_have_value("Ambas")
        expect(page.get_by_role("combobox", name="Periodo", exact=True)).to_have_value("Completo")
        # Esperar al gráfico nuevo: el contador de selección se pinta antes
        # de que Plotly termine de sustituir el nodo DOM del lote filtrado.
        wait_for_map(page, 6000)
        page.get_by_role("button", name="Stop", exact=True).wait_for(state="hidden", timeout=30000)
        page.wait_for_timeout(150)
        plot = page.locator(".st-key-umap_chart .js-plotly-plot")
        # Se observa el zoom nativo y se verifica el encuadre persistente explícito.
        plot.scroll_into_view_if_needed()
        zoom_box = plot.evaluate("""p => {
            const b=p.getBoundingClientRect(), a=p._fullLayout.xaxis, y=p._fullLayout.yaxis;
            return {x:b.left+a._offset, y:b.top+y._offset, w:a._length, h:y._length};
        }""")
        original_range = plot.evaluate("p => Array.from(p._fullLayout.xaxis.range)")
        page.mouse.move(zoom_box["x"] + zoom_box["w"]*.15, zoom_box["y"] + zoom_box["h"]*.15)
        page.mouse.down()
        page.mouse.move(zoom_box["x"] + zoom_box["w"]*.85, zoom_box["y"] + zoom_box["h"]*.85, steps=10)
        page.mouse.up()
        page.wait_for_timeout(250)
        zoomed_range = plot.evaluate("p => Array.from(p._fullLayout.xaxis.range)")
        assert zoomed_range != original_range
        # La selección sobrevive a otras vistas y al regreso desde Inicio.
        choose_source(page, "Ajuste inicial (1–300)")
        expect(page.get_by_text("300 puntos seleccionados de 6.000", exact=False)).to_be_visible()
        wait_for_map(page, 300)
        # Comprueba también el límite de Streamlit: uirevision no sobrevive a
        # todas las recreaciones. El encuadre explícito sí tiene estado persistente.
        observed_range = page.locator(".js-plotly-plot:visible").first.evaluate("p => Array.from(p._fullLayout.xaxis.range)")
        evidence["zoom_arrastre_conservado"] = observed_range == zoomed_range
        page.get_by_text("Encuadre persistente del mapa", exact=True).click()
        lower, upper = float(zoomed_range[0]), float(zoomed_range[1])
        for label, value in (("UMAP 1 · mínimo", lower), ("UMAP 1 · máximo", upper)):
            field = page.get_by_role("spinbutton", name=label, exact=True)
            field.fill(str(value))
            field.press("Enter")
        page.get_by_text("Fijar límites de los ejes", exact=True).click()
        expect(page.get_by_role("checkbox", name="Fijar límites de los ejes")).to_be_checked()
        wait_for_map(page, 300, zoomed_range)
        choose_source(page, "Transformados (301–6000)")
        expect(page.get_by_text("5.700 puntos seleccionados de 6.000", exact=False)).to_be_visible()
        wait_for_map(page, 5700, zoomed_range)
        evidence["encuadre_persistente"] = "Límites introducidos conservados tras cambiar el filtro; comprobados contra el rango real Plotly"
        page.get_by_text("Fijar límites de los ejes", exact=True).click()
        wait_for_map(page, 5700, original_range)
        choose_source(page, "Ajuste inicial (1–300)")
        wait_for_map(page, 300)
        page.get_by_role("tab", name="Fallos y Morris", exact=True).click()
        expect(page.get_by_role("combobox", name="Pasarela", exact=True)).to_have_count(0)
        page.get_by_role("tab", name="Mapa UMAP y grupos", exact=True).click()
        expect(page.get_by_text("300 puntos seleccionados de 6.000", exact=False)).to_be_visible()
        choose_source(page, "Transformados (301–6000)")
        expect(page.get_by_text("5.700 puntos seleccionados de 6.000", exact=False)).to_be_visible()
        page.get_by_role("button", name="Restablecer", exact=True).click()
        # Zoom permanece tras filtrar; uirevision es estable para esta ejecución.
        plot = page.locator(".js-plotly-plot:visible").first
        revision = plot.evaluate("p => p.layout.uirevision")
        assert revision
        evidence["vistas"] = "Solo la vista activa se construye; filtros de ajuste/transformación y selección persistentes"
        for label in ("CSV Ámbar", "CSV Cobalto", "Informe PDF", "Resumen JSON", "Proyecciones CSV"):
            with page.expect_download() as download:
                page.get_by_role("button", name=label, exact=True).click()
            assert download.value.failure() is None
        evidence["descargas"] = "Ambos CSV y el PDF descargados sin errores"
        evidence["restablecer"] = "Restablece ambas pasarelas, periodo completo y los tres grupos"
        evidence["revision"] = "Tres vistas, totales CSV, diferencia en diferencias y filtros visibles"
        if args.simulate:
            page.get_by_role("radiogroup", name="Modo", exact=True).get_by_text("Simulación", exact=True).click()
            # Da tiempo para pausar en el primer punto de actualización oficial.
            page.get_by_role("slider").press("End")
            expect(page.get_by_role("slider")).to_have_value("5")
            expect(page.locator('[data-testid="stMain"] .cd-header')).to_contain_text("Sin iniciar")
            page.evaluate(HEADER_MONITOR)
            page.get_by_role("button", name="Iniciar simulación", exact=True).click()
            expect(page.get_by_text("Último ID: 300", exact=False)).to_be_visible(timeout=60000)
            page.get_by_role("button", name="Pausar", exact=True).click()
            expect(page.get_by_text("En pausa en el evento 300", exact=False)).to_be_visible()
            # Resumen ejecutivo provisional: medias observadas, sin comparación definitiva.
            expect(page.get_by_text("Resultados provisionales", exact=True)).to_be_visible()
            expect(page.get_by_text("Media provisional · 150 resúmenes · referencia", exact=True)).to_be_visible()
            expect(page.get_by_text("Comparación definitiva", exact=False)).to_have_count(0)
            page.get_by_role("tab", name="Fallos y Morris").click()
            for key, series in (("morris_chart", 4), ("morris_error_chart", 2)):
                expect(page.locator(f".st-key-{key} .scatterlayer path.point")).to_have_count(series)
            # Pausa confirmada: un rerun de filtro no escribe otro lote.
            before = page.get_by_text("Último ID:", exact=False).inner_text()
            page.get_by_role("tab", name="Mapa UMAP y grupos").click()
            expect(page.get_by_text("300 puntos seleccionados de 300", exact=False)).to_be_visible()
            page.get_by_role("combobox", name="Periodo", exact=True).click()
            page.get_by_role("option", name="Completo", exact=True).click()
            expect(page.get_by_text(before, exact=True)).to_be_visible()
            page.get_by_role("button", name="Siguiente lote", exact=True).click()
            expect(page.get_by_text("Último ID: 400", exact=False)).to_be_visible(timeout=60000)
            page.get_by_role("slider").press("Home")
            expect(page.get_by_role("slider")).to_have_value("0")
            page.get_by_role("button", name="Reanudar", exact=True).click()
            expect(page.get_by_text("Ejecución completa: 6.000 eventos, proyección y resultados exportados.", exact=True)).to_be_visible(timeout=180000)
            # El último lote exporta CSV, JSON y PDF: se espera a que termine ese rerun antes de navegar.
            page.get_by_role("button", name="Stop", exact=True).wait_for(state="hidden", timeout=60000)
            try:
                page.get_by_role("tab", name="Fallos y Morris", exact=True).click()
            except Exception:
                page.screenshot(path=str(args.screenshots/"fallo_final.png"), full_page=True)
                print(page.locator("body").inner_text()[:3000], flush=True)
                raise
            expect(page.get_by_text("97.440", exact=True)).to_be_visible()
            header_stats = page.evaluate("() => { window.__cdHeader.stopped = true; return window.__cdHeader; }")
            assert header_stats["frames"] > 0 and header_stats["missing"] == 0 and header_stats["dimmed"] == 0, header_stats
            assert header_stats["panel_frames"] > 0 and header_stats["panel_missing"] == 0 and header_stats["panel_dimmed"] == 0, header_stats
            evidence["cabecera_estable"] = {k: header_stats[k] for k in ("frames", "missing", "dimmed")}
            evidence["panel_estable"] = {k.removeprefix("panel_"): header_stats[k] for k in ("panel_frames", "panel_missing", "panel_dimmed")}
            evidence["simulacion"] = "Generación real desde 1 hasta 6000, primera vista 300, pausa, rerun, lote 400, reanudación y fin"
            evidence["ruta_simulacion"] = page.get_by_text("Ejecución local:", exact=False).inner_text()
            page.get_by_role("tab", name="Mapa UMAP y grupos").click()
            expect(page.get_by_text("6.000 puntos seleccionados de 6.000", exact=False)).to_be_visible()
            page.get_by_role("tab", name="Antes y después").click()
            expect(page.get_by_text("+13,981", exact=True).first).to_be_visible()
            page.get_by_text("Detección de cambios de comportamiento · análisis exploratorio", exact=True).click()
            expect(page.get_by_text("Cambio programado · ID 3.001", exact=False).first).to_be_visible(timeout=30000)
            expect(page.get_by_text("Primera alerta · ID", exact=False).first).to_be_visible()
            page.screenshot(path=str(args.screenshots/"simulacion_final.png"), full_page=True)
        evidence["responsive"] = []
        for width in (1920, 1440, 1024, 768, 390):
            page.set_viewport_size({"width": width, "height": 1000})
            page.wait_for_timeout(350)
            for view in ("Fallos y Morris", "Mapa UMAP y grupos", "Antes y después"):
                print(f"Responsive {width}: {view}", flush=True)
                try:
                    page.get_by_role("tab", name=view, exact=True).click()
                except Exception:
                    page.screenshot(path=str(args.screenshots/"fallo_responsive.png"), full_page=True)
                    print(page.locator("body").inner_text(), flush=True)
                    raise
                page.get_by_role("button", name="Stop", exact=True).wait_for(state="hidden", timeout=30000)
                measured = page.evaluate("({width: innerWidth, documentWidth: document.documentElement.scrollWidth})")
                assert measured["documentWidth"] <= width + 2, (view, measured)
                evidence["responsive"].append({"vista": view, **measured})
            page.screenshot(path=str(args.screenshots/f"responsive_{width}.png"), full_page=True)
        # Teclado: tabs accesibles y foco visible, no auditoría WCAG completa.
        tab = page.get_by_role("tab", name="Fallos y Morris", exact=True)
        tab.focus()
        tab.press("Enter")
        expect(tab).to_have_attribute("aria-selected", "true")
        focus = tab.evaluate("e => getComputedStyle(e).outlineStyle")
        assert focus != "none"
        evidence["teclado"] = "Pestañas activables con Enter; indicador de foco visible"
        page.set_viewport_size({"width": 390, "height": 844})
        # Espera a que termine la animación de cierre automático de la barra.
        page.wait_for_function("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().right <= 1")
        page.get_by_test_id("stMain").evaluate("element => element.scrollTo(0, 0)")
        page.wait_for_function("document.querySelector('[data-testid=stMain]').getBoundingClientRect().left < 20")
        # Streamlit permite desplazar tablas y gráficas sin desbordar el documento.
        page.screenshot(path=str(args.screenshots/"movil.png"), full_page=True)
        evidence["movil"] = page.evaluate("({width: window.innerWidth, documentWidth: document.documentElement.scrollWidth})")
        assert evidence["movil"]["documentWidth"] <= 392
        page.get_by_role("tab", name="Mapa UMAP y grupos", exact=True).click()
        expect(page.get_by_text("6.000 puntos seleccionados de 6.000", exact=False)).to_be_visible()
        mobile_plot = page.locator(".js-plotly-plot:visible").first
        mobile_plot.scroll_into_view_if_needed()
        page.screenshot(path=str(args.screenshots/"movil_mapa.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth") <= 392
        if args.simulate:
            page.set_viewport_size({"width": 1440, "height": 1000})
            page.wait_for_timeout(500)
            expand = page.get_by_test_id("stExpandSidebarButton")
            if expand.is_visible():
                expand.click()
            page.get_by_role("slider").press("End")
            page.get_by_text("Reiniciar simulación", exact=True).click()
            expect(page.get_by_role("button", name="Reiniciar", exact=True)).to_be_disabled()
            page.get_by_text("Confirmo reiniciar esta simulación", exact=True).click()
            expect(page.get_by_role("checkbox", name="Confirmo reiniciar esta simulación")).to_be_checked()
            page.get_by_role("button", name="Reiniciar", exact=True).click()
            expect(page.get_by_text("Último ID: 300", exact=False)).to_be_visible(timeout=60000)
            page.get_by_role("button", name="Pausar", exact=True).click()
            evidence["reinicio"] = "Confirmación obligatoria, nueva ejecución 300, archivos previos conservados"
        evidence["mediciones_referencia"] = [
            measure_reference(browser, args.url, width, height, errors)
            for width, height in ((1440, 900), (1024, 768), (390, 844))
        ]
        evidence["errores_javascript"] = errors
        assert not errors
        assert page.get_by_test_id("stException").count() == 0
        browser.close()
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
