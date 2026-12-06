"""Escribe hallazgos.csv del frente G con el módulo csv (comillas automáticas)."""
import csv
SEP = chr(92)
C = SEP.join(["C:", "Users", "nmend", "OneDrive", "Escritorio", "claude", "Volcanologia", "VRP Chile", "experiments",
              "_s213_audit", "g", ""])
M = SEP.join(["D:", "vrp-trabajo", "temporales", "s213-audit", "main", ""])
B = "e956bd92364a2f460b7097304c1cad1003b9fc8d"
F = [
 ("G-901", "Un alertado sin fondo se publica como calor: su radiancia entera entra a la potencia y nadie lo avisa",
  M + "pipeline/mirova_v750_codigo.py:731-735,919-929", "CONFIRMADO", 3, "G magnitudes",
  f"python experiments/_s213_audit/g/fondo_cero_sin_marca.py . {B}; python experiments/_s213_audit/g/sombra_alertas_detalle.py . {B}",
  C + "fondo_cero_sin_marca_salida.txt"),
 ("G-902", "El 0 casos de fondo perdido en parte en MODIS cubre 44 de 511 records; la historia no tiene el campo",
  M + "docs/ACTA_CIERRE_AUDITORIA_CODEX_2026-11-24.md:47", "CONFIRMADO", 2, "G magnitudes",
  f"python experiments/_s213_audit/g/campos_presentes.py . {B}", C + "campos_presentes_salida.txt"),
 ("G-903", "La regla D-9 (0,05 MW) apaga a MIROVA y no a nosotros: 414 Muy Bajo de VIIRS 375",
  M + "scripts/clase_mirova.py:107-109; " + M + "frontend/index.html:1354-1379,1773-1792", "CONFIRMADO", 2, "G umbrales",
  f"python experiments/_s213_audit/g/magnitudes_en_records.py . {B} data/mirova_equivalent salida.json",
  C + "magnitudes_mirova_equivalent_salida.txt"),
 ("G-904", "MODIS reproduce la magnitud de MIROVA sólo dentro de +-20 % por pasada; de día 1,21",
  M + "pipeline/mirova_v750_codigo.py:169-185,1264-1294", "CONFIRMADO", 2, "G magnitudes",
  f"python experiments/_s213_audit/g/razon_modis_desglose.py . {B} D:/vrp-trabajo/temporales/s213-audit/main/latest_consolidado.csv",
  C + "razon_modis_desglose_salida.txt"),
 ("G-905", "El corte de 5 km volcán fuera del gránulo se mide desde el centro de la grilla, no desde el cráter (Cordón Caulle a 7,6 km)",
  M + "pipeline/mirova_v750_codigo.py:1135-1142", "CONFIRMADO", 2, "G distancias",
  "python experiments/_s213_audit/g/chequeos_cortos.py D:/vrp-trabajo/temporales/s213-audit/main experiments/_s213_audit/g",
  C + "chequeos_cortos_salida.json"),
 ("G-906", "MODIS publica alertas diurnas con las constantes diurnas del .m de VIIRS 750 y la vara no las evalúa",
  M + "pipeline/mirova_v750_codigo.py:564,1160", "CONFIRMADO", 2, "G umbrales",
  f"python experiments/_s213_audit/g/campos_presentes.py . {B}", C + "registro_16_45_salida.txt"),
 ("G-907", "Umbrales del .m en espacio NTI de M13/M15 corren igual en MODIS y VIIRS 375 (control positivo del censo)",
  M + "pipeline/mirova_v750_codigo.py:562-564,471", "CONFIRMADO", 1, "G espacio de unidades",
  "python experiments/_s213_audit/g/equivalencias_fisicas.py D:/vrp-trabajo/temporales/s213-audit/main",
  C + "equivalencias_salida.json"),
 ("G-908", "El perfil de producción declara 36 umbrales que la vía no lee y el aviso de arranque imprime los de K",
  M + "pipeline/mirova_v750_codigo.py:876-885; " + M + "pipeline/profiles/mirova_equivalent.yaml:181,638; " + M + "pipeline/profile.py:1010",
  "CONFIRMADO", 1, "G constantes declaradas",
  "python experiments/_s213_audit/g/censo_constantes.py D:/vrp-trabajo/temporales/s213-audit/main experiments/_s213_audit/g",
  C + "censo_salida.txt"),
 ("G-909", "El halo del fondo y sus cortes por número de píxeles están en celdas, iguales en los tres sensores",
  M + "pipeline/mirova_v750_codigo.py:726", "CONFIRMADO", 1, "G celdas contra km",
  f"python experiments/_s213_audit/g/razon_vrp_contra_mirova.py . {B} D:/vrp-trabajo/temporales/s213-audit/main/latest_consolidado.csv salida.json",
  C + "razon_vrp_contra_mirova_salida.txt"),
 ("G-910", "Un record guarda potencia de cúmulo negativa y el tablero la devuelve sin recorte",
  M + "frontend/index.html:1374-1379", "CONFIRMADO", 1, "G magnitudes",
  f"python experiments/_s213_audit/g/magnitudes_en_records.py . {B} data/mirova_equivalent salida.json",
  C + "magnitudes_mirova_equivalent_salida.txt"),
]
with open(C + "hallazgos.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "titulo", "archivo_linea", "confianza", "gravedad", "eje", "comando_reproduccion", "salida_cruda"])
    w.writerows([(a, t, al.replace("/", SEP), c, g, e, cmd, sal) for a, t, al, c, g, e, cmd, sal in F])
with open(C + "hallazgos.csv", encoding="utf-8") as fh:
    r = list(csv.reader(fh))
print(len(r) - 1, "filas;", "columnas por fila:", sorted({len(x) for x in r}))
