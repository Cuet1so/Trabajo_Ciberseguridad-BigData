# CYBER DATA — Auditoría 360º y refinamiento Power BI

Fecha: 09/12/2026. Base: `081c097` (main). Commit local intermedio: `2ae32db` (estilo Power BI). Requisitos: `enunciado_Trabajo_5.pdf`, leído antes de modificar código. Esta auditoría parte de la del 24/11 ([informe anterior](../auditoria_final/INFORME.md)) y no la repite: verifica lo resuelto y corrige lo pendiente. No asigna calificación.

## 1. Auditoría por áreas

| Área | Hallazgo | Gravedad | Estado |
|---|---|---|---|
| Rendimiento | Vista activa exclusiva, snapshot por lote, desplegables bajo demanda, caché de descargas, WebGL + `uirevision`, finalización/PDF única y mensaje de ajuste inicial: ya implementados | — | Verificado en código y medido |
| Reproducibilidad | `PREPARAR_ENTORNO.sh` no probaba `python3` (nombre habitual en macOS/Linux) ni reparaba `pip` como el preparador de Windows | Media | Corregido y probado |
| Copy / datos | El PDF y el Markdown de defensa usaban formato inglés («97,440», «16.58 %», «+13.951»): en español «13.951» se lee como trece mil | Alta | Corregido sin alterar el JSON verificado |
| Diseño | Barra «Deploy» visible; borde superior de KPI recortado por el radio; tipografía Arial en gráficas frente a Source Sans en la interfaz | Media | Corregido |
| Visualización | Leyenda Morris en dos filas; «0 %» sobre la primera fecha; etiquetas C0–C2 tapadas por la nube; marcadores de leyenda diminutos | Media | Corregido |
| Visualización | Tras cambiar la fuente, la etiqueta «9,3 %» de Cobalto 2.ª mitad desaparecía (texto mínimo uniforme) | Media (regresión propia) | Corregida y comprobada |
| Responsive | Etiquetas de KPI truncadas con «…» a 768 y 1024 px | Media | Corregido: ajuste en dos líneas |
| UX evaluación | Guía de defensa sin cifras por criterio; columnas ocultas por desplazamiento | Media | Rehecha: requisito, evidencia, cifra, vista y descarga |
| UX vista 3 | Orden distinto al prioritario; sin contraste directo grupo/perfil de fallos repartidos; cambio programado y alerta no diferenciados | Media | Reordenada; tabla de contraste; dos líneas etiquetadas |
| Resumen ejecutivo | En ejecución incompleta mostraba recuentos de resúmenes (redundantes con la barra) en vez de cuentas/min | Media | Medias provisionales de cuentas/min por pasarela, tipo de cifra en cada KPI |
| Copy de estado | «Estado: pausado» sin acción siguiente; ruta «.» sin explicar; fecha ISO en la alerta | Baja | Mensajes accionables y formato local |
| Accesibilidad | Todos los textos nuevos ≥ 4,5:1; barra decorativa gris del KPI «Fallos» 2,82:1 (no textual) | Baja | Documentado en `contraste.txt` |

## 2. Mejoras aplicadas y descartadas

**Aplicadas.** Estilo de tarjetas con sombra y acento lateral; `toolbarMode=minimal`; tipografía común en Plotly; separación de etiquetas de ejes; centroides como anotaciones (marcador WebGL sin cambios); leyenda de tamaño fijo; guía de defensa en tabla HTML accesible (`th scope`) calculada desde la ejecución; KPI provisionales; vista 3 en el orden cuentas → fallos → grupos → perfiles → DiD → conclusión; tabla «Grupo detectado frente a perfil Fallos repartidos»; marcas de cambio programado (ID 3.001, gris punteado, solo referencia visual) y primera alerta (rosa discontinuo); formato español en PDF, Markdown y CLI; preparador Unix con `python3` y `ensurepip`; README con inicio rápido; validador reproducible `tools/validar_ejecucion.py`.

**Decisión de integridad.** `review.py` compara literalmente el resumen guardado con uno recalculado. Cambiar el formato de los textos almacenados en `resumen_defensa.json` invalidaría en Revisión la referencia y las ejecuciones anteriores. Esos textos conservan su formato; `localize_decimals` los presenta en español solo en PDF/Markdown/CLI. La ejecución nueva produce un JSON **idéntico byte a byte** a la referencia.

**Descartadas.** Cambios en motor, semillas, parámetros, lotes o distribuciones; lectura incremental alternativa del CSV (coste medido ≈ 6 ms en la auditoría anterior); SEO web; nuevas dependencias de ejecución; conformidad WCAG integral (no verificada con lector de pantalla); equalizar alturas de KPI (Streamlit no estira columnas; impacto bajo).

## 3. Rendimiento

`tools/performance_audit.py`, mismo intérprete, caché Numba existente (no es arranque en frío absoluto). Sin cambios en el motor: las diferencias están dentro de la variación entre ejecuciones y **no se atribuyen mejoras ni regresiones**. RSS es el máximo del proceso (incluye ML y AppTest).

| Medida (s) | 24/11 primera | 2ae32db primera | Final primera | 24/11 caliente | 2ae32db caliente | Final caliente |
|---|---:|---:|---:|---:|---:|---:|
| Hasta 300 | 7,833 | 8,677 | 7,819 | 0,566 | 0,574 | 0,568 |
| Ajuste inicial UMAP+K-means | 7,760 | 8,600 | 7,744 | 0,497 | 0,502 | 0,499 |
| Lote medio | 0,134 | 0,132 | 0,128 | 0,095 | 0,103 | 0,087 |
| Lote p95 | 0,088 | 0,104 | 0,086 | 0,091 | 0,181 | 0,086 |
| Ejecución completa | 15,466 | 16,225 | 15,091 | 5,974 | 6,447 | 5,553 |
| Primera vista AppTest | 0,816 | 0,807 | 0,722 | 0,230 | 0,263 | 0,224 |
| Filtro medio | 0,162 | 0,167 | 0,166 | 0,159 | 0,172 | 0,175 |
| Filtro p95 | 0,171 | 0,178 | 0,178 | 0,170 | 0,203 | 0,213 |
| RSS máx. (MiB) | 434,1 | 349,2 | 403,1 | 434,1 | 349,2 | 403,1 |

Evidencias: `actual_2ae32db.json`, `final_p2.json`; la columna 24/11 procede de `../auditoria_final/despues_final.json`.

## 4. Defensa: siete preguntas con cifras calculadas

Cifras de la ejecución nueva de validación, idénticas a la referencia incluida (dashboard, JSON y PDF).

1. **Error de Morris en Ámbar:** 98.303 frente a 97.440 exactos → +863 intentos (0,89 %).
2. **Error de Morris en Cobalto:** 81.919 frente a 98.206 → −16.287 (16,58 %). Ocho registros reducen la varianza, no la eliminan.
3. **Cambio en Cobalto de cuentas afectadas por minuto:** 4,149 → 18,100 (+13,951; +336,28 %). Es una media por minuto: una misma cuenta puede repetirse en varios minutos.
4. **¿Se vería mirando solo los fallos?** No: 32,857 → 32,614 fallos/min (−0,243; −0,74 %). El diseño conserva la esperanza (32,8/min).
5. **Ámbar como control:** cuentas −0,029/min y fallos +0,264/min. Diferencia en diferencias: +13,981 cuentas/min y −0,507 fallos/min.
6. **Grupo de fallos repartidos frente a perfiles:** el Grupo 2 (100 % de sus resúmenes con perfil «Fallos repartidos») pasa en Cobalto de 9,73 % a 70,60 %, igual que el perfil sorteado; en Ámbar, 9,93 % y 9,67 %.
7. **¿Confirma un incidente?** No. El detector causal emite su primera alerta en el ID 3.160 (11/11/2026 10:19), 79 minutos después del cambio programado (ID 3.001), sin conocer ese ID. Grupos y alertas describen patrones; confirmar un incidente exige investigar los eventos originales.

## 5. Pruebas, validación y capturas

- `python -m pytest -q`: **58 superadas, 0 fallidas** (`pytest.xml`). Línea base: 55. Nuevas: anotaciones en centroides fijos, cifras de la guía de defensa desde la ejecución y contraste del grupo de fallos repartidos; la prueba del PDF exige formato español.
- `python -m pip check`: sin conflictos.
- `python run_experiment.py --output-dir ejecuciones/auditoria_powerbi` y `python verificar.py --output-dir ejecuciones/auditoria_powerbi --require-ml`: **VERIFICACIÓN COMPLETADA**. Era una carpeta temporal: se eliminó tras validarla, junto con `ejecuciones/auditoria_final`. Sus resultados quedan en `validacion.json` y se reproducen con esos dos comandos.
- `tools/validar_ejecucion.py` → `validacion.json`: 6.000 ID consecutivos, 3.000 filas por CSV, impares/pares con el mismo instante desde 08:00; 58 puntos (300, 400…6000); 8 registros Morris por pasarela con exacto = suma CSV; ID 1–300 de ajuste, 5.700 transformados en 57 lotes de 100; 3 centroides; 6.000 coordenadas finitas; 4 bloques de 1.500; porcentajes de grupos = 100 %; cifras presentes en el PDF; CSV, proyecciones y evolución Morris idénticos por SHA-256 a la referencia. Sin desviaciones frente a las cifras esperadas.
- Referencia: PDF y `DEFENSA_TECNICA.md` regenerados (solo formato numérico); manifiesto resellado tras validar la integridad previa; solo cambian esos dos hashes. `verificar.py --require-ml` correcto.
- Navegador real (`tools/verify_browser.py --simulate`, Chrome): Inicio, Nueva simulación, Revisión, primera proyección 300 con resumen provisional, estado de pausa, pestañas, filtros, tooltip, centroides etiquetados, pausa/reanudación, velocidad, siguiente lote (400), fin 6.000, descargas, reinicio confirmado, teclado, marcas de cambio/alerta, 3 vistas × 5 anchos (390/768/1024/1440/1920) sin desbordamiento horizontal y **0 errores JavaScript** (`navegador.json`).
- Capturas: [Inicio](capturas/inicio.png), [vista 1](capturas/vista_1.png), [vista 2](capturas/vista_2.png), [vista 3](capturas/vista_3_antes_despues.png), [guía de defensa](capturas/guia_defensa.png), [KPI a 1024 px](capturas/kpi_1024.png), [móvil](capturas/movil_mapa.png).

## 6. Matriz de la rúbrica

| Criterio | Máx | Evidencia | Prueba | Estado |
|---|---:|---|---|---|
| Generación y almacenamiento | 2 | 3.000 filas por CSV, escritura incremental, ID y tiempos pareados | `test_simulator`, `validacion.json`, `verificar.py` | VERIFICADO |
| Morris y contraste exacto | 2 | 8 registros/pasarela, RNG 420042, 98.303/97.440 y 81.919/98.206 | `test_morris_pipeline`, `test_real_full`, guía de defensa | VERIFICADO |
| UMAP: proyección de nuevos eventos | 2 | Ajuste ID 1–300; 5.700 transformados en 57 lotes; 4 variables | `test_real_6000_single_training_no_future_refit`, `--require-ml` | VERIFICADO |
| K-means e interpretación | 2 | 3 centroides fijos; medias por grupo; contraste con perfiles | `test_bi_presentation`, `validacion.json` | VERIFICADO |
| Dashboard y defensa con cifras | 2 | 3 vistas, 4 × 1.500, DiD, conclusión, PDF en formato español | AppTest, Chrome completo, `test_real_full` | VERIFICADO |

## 7. Archivos y limpieza

Modificados: `app.py`, `dashboard.py`, `ui_theme.py`, `bi_charts.py`, `report.py`, `pdf_report.py`, `run_experiment.py`, `PREPARAR_ENTORNO.sh`, `README.md`, `.streamlit/config.toml`, `tests/test_bi_presentation.py`, `tests/test_real_full.py`, `tools/verify_browser.py`, `resultados/Informe_Defensa_Tecnica.pdf`, `resultados/DEFENSA_TECNICA.md`, `ejecucion.json`. Nuevos: `tools/validar_ejecucion.py`, `docs/auditoria_powerbi/`. Eliminado: la carpeta vacía `assets/` (sin referencias; `powerbi.css` ya se retiró el 24/11). Se borraron las ejecuciones temporales de auditoría y de la QA de navegador, y las carpetas locales de herramientas de IA (`.claude/`, `.agents/`, `.codex/`, `.impeccable/`), ahora excluidas en `.gitignore`. Las ejecuciones personales en `ejecuciones/` siguen ignoradas por Git. Las evidencias de auditorías anteriores no se modifican.

## 8. Limitaciones

Windows nativo no disponible: `PREPARAR_WINDOWS.cmd` e `INICIAR_WINDOWS.cmd` se revisaron estáticamente, no se ejecutaron. `shellcheck` no está instalado; el script Unix se validó con `bash -n` y ejecución real, incluida una ruta con espacios y el caso de error sin lock. No hay auditoría con lector de pantalla ni declaración de conformidad WCAG 2.2 AA. El zoom de arrastre nativo puede restablecerse al recrear Plotly; existe el encuadre persistente. Las mediciones son locales (macOS arm64) y no constituyen un benchmark general. `playwright` (opcional, `requirements-browser.txt`) se instaló en `.venv` para la QA.

## 9. Metadatos para GitHub

Descripción: **CYBER DATA: laboratorio reproducible de ciberseguridad y Big Data en Streamlit, con Morris, UMAP y K-means sobre 6.000 eventos y defensa verificable.**

Topics: `python`, `big-data`, `cybersecurity`, `streamlit`, `umap`, `k-means`, `morris`, `data-streaming`, `plotly`, `machine-learning`.
