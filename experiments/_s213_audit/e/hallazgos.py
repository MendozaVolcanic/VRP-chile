# -*- coding: utf-8 -*-
"""Frente E S213: fuente única de los hallazgos; escribe hallazgos.csv con el módulo csv.
Se re-ejecuta cada vez que se agrega un hallazgo. Uso: python hallazgos.py"""
import csv
from pathlib import Path

E = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\e"
H = [
    dict(id="701", titulo="La regla de reversión de MODIS dice que el revert es limpio; hoy choca en 14 archivos (y 13 y 10 en VIIRS)",
         archivo_linea="experiments/_s171_modd_adopcion/REGLA_REVERSION_MODD_BORRADOR.md:244 (e956bd923); CLAUDE.md:38",
         confianza="CONFIRMADO", gravedad="2", eje="cierres: reversión",
         comando_reproduccion=f"bash {E}\\revert_simulado.sh", salida_cruda=f"{E}\\revert_simulado_salida.txt"),
    dict(id="702", titulo="Saturación: la ficha dice que sólo afecta a K y no cambia lo publicado; la vía MODIS pierde el píxel doblemente saturado igual",
         archivo_linea="docs/FICHA_SDA_VRP_CHILE.md:36 (límite ii); pipeline/mirova_v750_codigo.py:1062-1067,1085,1264-1270; pipeline/process_modis.py:257; docs/MIROVA_DIVERGENCES.md:2982 (D24 sin marca de la vía)",
         confianza="CONFIRMADO", gravedad="3", eje="cierres: actas Codex (F1V-115)",
         comando_reproduccion="sed -n 36p docs/FICHA_SDA_VRP_CHILE.md; sed -n 1060,1090p pipeline/mirova_v750_codigo.py; sed -n 1264,1272p pipeline/mirova_v750_codigo.py (instantánea main)",
         salida_cruda=f"{E}\\lecturas_citadas.txt"),
    dict(id="704", titulo="MEMORY.md da un estado viejo: 4 divergencias abiertas (el catálogo tiene 19), «aún no hay plan» de Codex y cierre de sesión al 50 %",
         archivo_linea=r"C:\Users\nmend\.claude\projects\C--Users-nmend-OneDrive-Escritorio-claude-Volcanologia-VRP-Chile\memory\MEMORY.md:57,77,83; CLAUDE.md:295; docs/MIROVA_DIVERGENCES.md (encabezados)",
         confianza="CONFIRMADO", gravedad="2", eje="cierres: memoria",
         comando_reproduccion=f"python {E}\\encabezados_divergencias.py; sed -n 57p;77p;83p MEMORY.md",
         salida_cruda=f"{E}\\lecturas_citadas_2.txt"),
    dict(id="705", titulo="Encabezados del catálogo de divergencias que contradicen su cuerpo (D32, D34, D21, D30, D11, nota S105; D33 sin verificar para la vía)",
         archivo_linea="docs/MIROVA_DIVERGENCES.md:3430,3436,3563,2885,3196,1677,1898,3523; CLAUDE.md:295; pipeline/mirova_v750_codigo.py:102,173",
         confianza="CONFIRMADO", gravedad="1", eje="cierres: divergencias",
         comando_reproduccion=f"python {E}\\encabezados_divergencias.py",
         salida_cruda=f"{E}\\encabezados_divergencias_salida.txt"),
    dict(id="706", titulo="A119 de CLAUDE.md dice «son 5 hoy» sobre una medición de S151, sin fecha ni ventana",
         archivo_linea="CLAUDE.md:214", confianza="CONFIRMADO", gravedad="1", eje="cierres: CLAUDE.md",
         comando_reproduccion="sed -n 214p CLAUDE.md (main e956bd923)", salida_cruda=f"{E}\\lecturas_citadas_2.txt"),
    dict(id="707", titulo="Revisiones condicionadas de actas con el disparador ya ocurrido y sin registro (R8FU-105 tras #1185; R6 decisión 2)",
         archivo_linea="docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA8_2026-12-02.md:105; docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA6_2026-11-28.md:58; pipeline/store.py:744-768",
         confianza="CONFIRMADO", gravedad="1", eje="cierres: actas Codex",
         comando_reproduccion="git grep -c <ID> e956bd923 -- docs scripts tests CLAUDE.md experiments pipeline; git grep -c <ID> fcca5106e -- tasks",
         salida_cruda=f"{E}\\menciones_ids_salida.txt"),
    dict(id="708", titulo="El acta de la ronda 9 dice ABIERTA R9FW-103, arreglado en #1180; AUDIT_S179 no anota la decisión 2 («Deja el plazo»)",
         archivo_linea="docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA9_2026-12-02.md:61; docs/AUDIT_S179.md:37; scripts/cobertura_publicada.py:168",
         confianza="CONFIRMADO", gravedad="1", eje="cierres: actas Codex",
         comando_reproduccion="git grep -n R9FW-103 e956bd923", salida_cruda=f"{E}\\menciones_ids_salida.txt"),
    dict(id="703", titulo="R8FU-111 se declaró «se cierra con las pruebas del arreglo #1177»: el mutante NRT sobre NRT sigue vivo",
         archivo_linea="docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA8_2026-12-02.md:84,106; pipeline/store.py:722-725; tests/test_store_reemplazo_r8fu101_s209.py",
         confianza="CONFIRMADO", gravedad="2", eje="cierres: actas Codex (R8FU-111)",
         comando_reproduccion=f"python {E}\\mutar_store_r8fu111.py M4 (y NADA, M0, M1 como controles)",
         salida_cruda=f"{E}\\mutar_store_r8fu111_salida.txt"),
]

if __name__ == "__main__":
    cols = "id,titulo,archivo_linea,confianza,gravedad,eje,comando_reproduccion,salida_cruda".split(",")
    H.sort(key=lambda h: (-int(h["gravedad"]), h["id"]))
    with open(Path(E) / "hallazgos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for h in H:
            w.writerow({c: h[c] for c in cols})
    print(f"{len(H)} hallazgos escritos")
