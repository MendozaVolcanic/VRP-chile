# -*- coding: utf-8 -*-
"""Frente B, S213: escribe hallazgos.csv con el módulo csv (un campo con comas no corre las columnas)."""
import csv, os
B = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\b"
P = lambda f: os.path.join(B, f)
F = [
 ("401", "CLAUDE.md declara MIR sólo nocturno; producción procesa MODIS de día desde 2026-11-21",
  "CLAUDE.md:76; pipeline/profiles/mirova_equivalent.yaml:539", "CONFIRMADO", 3,
  f"python {P('05_historia_via_y_dia.py')}", P("05_historia_via_y_dia_salida.txt")),
 ("402", "Ficha v1.71 dice que el día MODIS no reprocesa la historia; el barrido del 2026-11-30 publicó 350 pasadas diurnas del 31-oct al 21-nov (11 alertas)",
  "docs/FICHA_SDA_VRP_CHILE.md:139", "CONFIRMADO (mecanismo SOSPECHA)", 2,
  f"python {P('10_numeros_auxiliares.py')}; python {P('06_modis_dia_por_fecha.py')}; python {P('08_frontera_dia_modis.py')}",
  P("10_numeros_auxiliares_salida.txt")),
 ("403", "D23 dice que el Test 1 no detecta en producción; con la vía es alerta directa",
  "docs/MIROVA_DIVERGENCES.md:2970; pipeline/mirova_v750_codigo.py:519", "CONFIRMADO", 2,
  f"python {P('02_inventario.py')} --doc-ref e956bd923 --code-ref e956bd923 --out base", P("base_estado_D.json")),
 ("404", "D27 dice que el día no existe y cita ENABLE_DAYTIME_MODIS = False; efectivo True",
  "docs/MIROVA_DIVERGENCES.md:3102; docs/MIROVA_DIVERGENCES.md:3176", "CONFIRMADO", 2,
  f"python {P('02_inventario.py')} --doc-ref e956bd923 --code-ref e956bd923 --out base", P("base_inventario.csv")),
 ("405", "Regla de concurrencia de CLAUDE.md: prueba citada inexistente y el no ambos lo incumplen nrt.yml y otros tres",
  "CLAUDE.md:281-283; tests/test_guard_declarado_vs_efectivo_s131.py:93; .github/workflows/nrt.yml:63; .github/workflows/nrt.yml:426",
  "CONFIRMADO (efecto SOSPECHA)", 1,
  f"python {P('02_inventario.py')} --doc-ref e956bd923 --code-ref e956bd923 --out base", P("base_inventario.csv")),
 ("406", "CLAUDE.md dice max-parallel=8 en el NRT; es 11", "CLAUDE.md:279; .github/workflows/nrt.yml:83", "CONFIRMADO", 1,
  f"python {P('02_inventario.py')} --doc-ref e956bd923 --code-ref e956bd923 --out base", P("base_inventario.csv")),
 ("407", "CLAUDE.md de loop/activo dice 45 volcanes y {25: 11, 5: 34}; main tiene 55 y {25: 11, 5: 44}",
  "fcca5106e:CLAUDE.md; e956bd923:volcanoes.yaml", "CONFIRMADO", 1,
  f"python {P('02_inventario.py')} --doc-ref fcca5106e --code-ref e956bd923 --out ctl_loopdoc_basecode",
  P("ctl_loopdoc_basecode_inventario.csv")),
 ("408", "24 citas archivo:línea de código corridas (18 MIROVA_DIVERGENCES, 2 MISSION, 4 pipeline)",
  "docs/MIROVA_DIVERGENCES.md; docs/MISSION.md:462; docs/MISSION.md:464; pipeline/path_d_cap.py:18", "CONFIRMADO (deriva de cada una SOSPECHA salvo 4 revisadas)", 1,
  f"python {P('09_resumen_citas.py')}", P("09_resumen_citas_salida.txt")),
 ("409", "Ficha SDA sin enlace público, canal ni acto, y sin campo explícito de datos personales",
  "docs/FICHA_SDA_VRP_CHILE.md:12; docs/FICHA_SDA_VRP_CHILE.md:16; docs/FICHA_SDA_VRP_CHILE.md:21", "CONFIRMADO", 1,
  "sed -n 11,22p D:/vrp-trabajo/temporales/s213-audit/main/docs/FICHA_SDA_VRP_CHILE.md", P("INFORME.md")),
 ("410", "Cabecera de versión de la ficha de 30.492 caracteres con 136 versiones anteriores",
  "docs/FICHA_SDA_VRP_CHILE.md:7; docs/FICHA_SDA_VRP_CHILE.md:42", "CONFIRMADO", 1,
  f"python {P('10_numeros_auxiliares.py')}", P("10_numeros_auxiliares_salida.txt")),
 ("411", "Módulos de decisión sin cabecera FICHA; la de la vía omite VIIRS 375 y fecha mal el encendido",
  "pipeline/geo_utils.py; pipeline/banderas_viirs_l1b.py; pipeline/scan_geometry.py; pipeline/profile.py; pipeline/mirova_v750_codigo.py:3-8",
  "CONFIRMADO", 1, "head -40 <archivo> | grep -c 'FICHA SDA'", P("INFORME.md")),
 ("412", "Acta 8 decidió corregir tasks/lessons.md (R8FU-118) en el mismo PR; sin cambios desde 2026-04-14",
  "docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA8_2026-12-02.md:106; tasks/lessons.md:426-428", "CONFIRMADO", 1,
  "git log -1 --format=%h e956bd923 -- tasks/lessons.md", P("INFORME.md")),
 ("413", "Rutas citadas que no existen en main (D9_PATH_D_CIRRUS_FP, F_S81_A_FASE1_DIAGNOSIS, 65_audit, archivos sólo en loop, síntesis fuera de git)",
  "docs/MIROVA_DIVERGENCES.md:1603; pipeline/profile.py:152; pipeline/path_d_intra_radio.py:12; CLAUDE.md:49",
  "CONFIRMADO", 1, f"python {P('02_inventario.py')} --doc-ref e956bd923 --code-ref e956bd923 --out base", P("base_inventario.csv")),
 ("414", "Encabezados que dicen pendiente o ABIERTA sobre cosas cerradas (S105 gates; R9FW-113)",
  "docs/MIROVA_DIVERGENCES.md:1898; docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA9_2026-12-02.md:60", "CONFIRMADO", 1,
  "lectura de las líneas en la instantánea de main", P("INFORME.md")),
 ("415", "Cinco pasadas MODIS crepusculares de junio y julio procesadas con umbrales diurnos del .m antes del encendido (0 MW)",
  "data/mirova_equivalent/Chaiten.json (e956bd923)", "CONFIRMADO (efecto SOSPECHA)", 1,
  f"python {P('07_modis_dia_tempranos.py')}", P("07_modis_dia_tempranos_salida.txt")),
]
with open(P("hallazgos.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "titulo", "archivo_linea", "confianza", "gravedad", "eje", "comando_reproduccion", "salida_cruda"])
    for i, t, a, c, g, cmd, sal in F:
        w.writerow([i, t, a, c, g, "B declarado contra efectivo", cmd, sal])
print(len(F), "filas")
