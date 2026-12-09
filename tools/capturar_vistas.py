"""Captura Inicio y las tres vistas de la referencia a varios anchos (QA visual).

Uso, con la app arrancada en otro terminal:
    python tools/capturar_vistas.py --url http://127.0.0.1:8501 --out docs/rediseno_visual/despues --widths 1440 1024 390

Solo navega y lee: usa «Revisar resultados», que valida la referencia sin generar eventos.
Streamlit desplaza un contenedor interno; la altura de la ventana se amplía para ver la página completa.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

VIEWS = ("Fallos y Morris", "Mapa UMAP y grupos", "Antes y después")


def settle(page) -> None:
    page.get_by_role("button", name="Stop", exact=True).wait_for(state="hidden", timeout=30000)
    page.wait_for_timeout(900)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8501")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--widths", type=int, nargs="+", default=[1440])
    parser.add_argument("--height", type=int, default=2600)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    with sync_playwright() as api:
        browser = api.chromium.launch(channel="chrome", headless=True)
        for width in args.widths:
            page = browser.new_page(viewport={"width": width, "height": args.height}, device_scale_factor=1)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(args.url)
            expect(page.get_by_text("Las cuentas revelan el cambio", exact=False).first).to_be_visible(timeout=60000)
            settle(page)
            page.screenshot(path=str(args.out / f"inicio_{width}.png"))
            page.get_by_role("button", name="Revisar resultados", exact=False).first.click()
            expect(page.get_by_text("97.440", exact=True).first).to_be_visible(timeout=60000)
            for index, view in enumerate(VIEWS, 1):
                page.get_by_role("tab", name=view, exact=True).click()
                page.locator(".js-plotly-plot:visible").first.wait_for(state="visible", timeout=30000)
                settle(page)
                page.get_by_test_id("stMain").evaluate("element => element.scrollTo(0, 0)")
                page.screenshot(path=str(args.out / f"vista_{index}_{width}.png"))
            page.close()
        browser.close()
    print("Errores JavaScript:", errors or "ninguno")


if __name__ == "__main__":
    main()
