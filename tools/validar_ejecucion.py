"""Valida una ejecución frente al enunciado y a la referencia incluida.

Uso desde la raíz: python tools/validar_ejecucion.py ejecuciones/<carpeta> > validacion.json
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np, pandas as pd
from pypdf import PdfReader

root, ref = Path(sys.argv[1]), Path(".")
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
c = {}
amb, cob = (pd.read_csv(root/"datos"/f) for f in ("ambar.csv", "cobalto.csv"))
both = pd.concat([amb, cob]).sort_values("id")
c["filas_csv"] = {"Ámbar": len(amb), "Cobalto": len(cob)}
c["ids_1_6000_consecutivos"] = both.id.tolist() == list(range(1, 6001))
c["ambar_impar_cobalto_par"] = bool(amb.id.mod(2).eq(1).all() and cob.id.mod(2).eq(0).all())
c["pares_mismo_instante"] = bool((amb.instante.to_numpy() == cob.instante.to_numpy()).all())
c["inicio_0800"] = str(both.instante.iloc[0])
c["columnas"] = list(amb.columns)
evo = pd.read_csv(root/"resultados"/"evolucion_morris.csv")
c["puntos_actualizacion"] = len(evo)
c["puntos_300_a_6000"] = evo.eventos.tolist() == [300, *range(400, 6001, 100)]
s = json.loads((root/"resultados"/"resumen_defensa.json").read_text())
c["registros_morris"] = {g: len(v["registros_finales"]) for g, v in s["morris"].items()}
c["morris_exacto_igual_csv"] = {g: s["morris"][g]["exacto_csv"] == int(df.fallos.sum()) for g, df in (("Ámbar", amb), ("Cobalto", cob))}
m = json.loads((root/"modelos"/"metadatos.json").read_text())
c["umap_ids_entrenamiento_1_300"] = m["ids_entrenamiento"] == list(range(1, 301))
c["umap_transformados"] = m["eventos_transformados"]
c["lotes_transformados"] = len(m["lotes_transformados"])
c["lotes_de_100"] = all(len(l) == 100 if isinstance(l, list) else True for l in m["lotes_transformados"])
c["centroides"] = len(m["centroides"])
proj = pd.read_csv(root/"resultados"/"eventos_proyectados.csv")
c["coordenadas_finitas"] = int(np.isfinite(proj[["umap_x", "umap_y"]]).all(axis=1).sum())
c["grupos_distintos"] = sorted(proj.cluster.unique().tolist())
mit = s["mitades"]
c["bloques_1500"] = {f"{g}/{h}": v["minutos"] for g in mit for h, v in mit[g].items()}
c["suma_porcentajes_grupos"] = {f"{g}/{h}": round(sum(v[f"grupo_{i}_porcentaje"] for i in range(3)), 9) for g in mit for h, v in mit[g].items()}
pdf = " ".join(page.extract_text() for page in PdfReader(root/"resultados"/"Informe_Defensa_Tecnica.pdf").pages)
flat = pdf.replace("\n", " ")
c["pdf_contiene"] = {t: t in flat for t in ("97.440", "98.303", "98.206", "81.919", "+13,951", "+13,981", "16,58 %", "0,89 %")}
c["igual_a_referencia_sha256"] = {n: sha(root/n) == sha(ref/n) for n in ("datos/ambar.csv", "datos/cobalto.csv", "resultados/eventos_proyectados.csv", "resultados/evolucion_morris.csv")}
c["cifras"] = {"Ámbar": {k: s["morris"]["Ámbar"][k] for k in ("exacto_csv", "estimacion_morris", "error_relativo_porcentaje")},
               "Cobalto": {k: s["morris"]["Cobalto"][k] for k in ("exacto_csv", "estimacion_morris", "error_relativo_porcentaje")},
               "cambio_cuentas_Ámbar": mit["Ámbar"]["Después (3001–6000)"]["cuentas_medias"] - mit["Ámbar"]["Antes (1–3000)"]["cuentas_medias"],
               "cambio_cuentas_Cobalto": mit["Cobalto"]["Después (3001–6000)"]["cuentas_medias"] - mit["Cobalto"]["Antes (1–3000)"]["cuentas_medias"],
               "did_cuentas": s["diferencia_en_diferencias"]["cuentas_medias"],
               "did_fallos": s["diferencia_en_diferencias"]["fallos_medios"],
               "primera_alerta_id": s["deteccion"]["primera_deteccion"]["id"]}
print(json.dumps(c, indent=2, ensure_ascii=False))
