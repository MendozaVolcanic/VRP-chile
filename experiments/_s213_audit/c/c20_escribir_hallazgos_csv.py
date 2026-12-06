"""Escribe hallazgos.csv del frente C con el módulo csv (un campo con comas sin comillas correría las columnas)."""
import csv, sys
sys.stdout.reconfigure(encoding='utf-8')
C = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\c" + "\\"
filas = [
 ("501", "MODIS sin pasadas nocturnas tres noches seguidas (4 a 6-dic) y la vigilancia por plataforma dice ok",
  "scripts/vigilar_plataformas.py:128-179", "CONFIRMADO", 3, "C vencimientos (cese de plataformas)",
  "python c08_aqua_por_noche.py; python c07_lance_aqua_huecos.py; python c06_simular_cese_plataformas.py",
  C + "c08_aqua_por_noche_salida.txt"),
 ("502", "Si Aqua muere del todo la alarma sale unas 71 h después; Aqua no figura en ceses_esperados.json",
  "scripts/vigilar_plataformas.py (VENTANA_H 72 h); scripts/ceses_esperados.json", "CONFIRMADO", 2,
  "C vencimientos (cese de plataformas)", "python c06_simular_cese_plataformas.py",
  C + "c06_simular_cese_plataformas_salida.txt"),
 ("503", "El atraso del cron de GitHub produce alarmas falsas «sin corrida verde en 26 h» (18 en un mes)",
  "scripts/nrt_monitor_decision.js:63 y :112", "CONFIRMADO", 2, "C vencimientos (planificador de GitHub)",
  "python c03_atraso_cron_github.py", C + "c03_atraso_cron_github_salida.txt"),
 ("504", "El sitio de Pages está en 0,862 GB de 1 GB; publica ~520 MB de experimentos por exclusión por nombre; nadie vigila el despliegue",
  ".github/workflows/pages-deploy.yml (paso Prepare Pages artifact)", "CONFIRMADO (peso); SOSPECHA (efecto sobre 1 GB)", 3,
  "C vencimientos (cuotas de GitHub Pages)", "git ls-tree -r -l <commit> con los filtros de pages-deploy.yml (INFORME.md §4)",
  r"D:\vrp-trabajo\temporales\s213-audit\c\c04_crecimiento.txt"),
 ("505", "El par usuario y clave vencido sigue en nrt.yml y 26 workflows: sin token, 8 logins fallidos por job (88 por corrida)",
  ".github/workflows/nrt.yml:187-190; pipeline/fetch.py:356-402", "CONFIRMADO (intentos); SOSPECHA (bloqueo)", 2,
  "C vencimientos (credenciales)", "python c09_simular_login_sin_token.py", C + "c09_simular_login_sin_token_salida.txt"),
 ("506", "El aviso del token calla si el secreto falta o el token deja de ser JWT",
  "scripts/token_edad.py; .github/workflows/nrt-healthcheck.yml:389-391", "CONFIRMADO", 2,
  "C vencimientos (credenciales)", "python c02_simular_token.py", C + "c02_simular_token_salida.txt"),
 ("507", "El NRT y las sombras instalan la última versión de sus librerías en cada corrida, sin versión fija",
  ".github/workflows/nrt.yml:149-152; .github/workflows/sombra-34.yml:102-106", "CONFIRMADO (sin pin); SOSPECHA (efecto)", 2,
  "C vencimientos (dependencias de terceros)", "leer las líneas citadas", C + "c01_censo_workflows_salida.txt"),
 ("508", "Nadie vigila el disparador externo del NRT (cron-job.org); sin él el cron de GitHub dio ~2,5 corridas al día",
  "D:/vrp-trabajo/temporales/s213-audit/insumos/runs_200.json; scripts/medir_atraso_despacho_nrt.py (sin workflow)",
  "CONFIRMADO (sin vigilancia); SOSPECHA (latencia)", 2, "C vencimientos (disparador externo)",
  "contar por event las corridas NRT en insumos/runs_200.json", C + "c01_censo_workflows_salida.txt"),
 ("509", "Repositorio de 13,8 GB (recomendado <5 GB) que crece ~22 MB al día", "insumos/repo.json; API repos/MendozaVolcanic/VRP-chile",
  "CONFIRMADO (tamaño); SOSPECHA (consecuencia)", 2, "C vencimientos (cuotas de GitHub)",
  "gh api repos/MendozaVolcanic/VRP-chile --jq .size", r"D:\vrp-trabajo\temporales\s213-audit\c\c05_crecimiento_objetos.txt"),
 ("510", "sync-mirova-csv sin timeout y con curl sin --max-time comparte push-main con el NRT",
  ".github/workflows/sync-mirova-csv.yml; scripts/sync_mirova_csv.sh:23-25 y :54", "SOSPECHA", 2,
  "C vencimientos (concurrencia y timeouts)", "leer las líneas citadas", C + "c01_censo_workflows_salida.txt"),
 ("511", "64 usos de acciones de Node 20 forzadas a Node 24", ".github/workflows/*.yml (actions/*@v4, setup-python@v5, github-script@v7)",
  "CONFIRMADO (uso); SOSPECHA (corte)", 1, "C vencimientos (plataforma de Actions)", "python c01_censo_workflows.py",
  C + "c01_censo_workflows_salida.txt"),
 ("512", "datetime.utcnow() marcado para retiro en dos archivos de código vivo", "pipeline/fetch.py:779", "CONFIRMADO", 1,
  "C vencimientos (versión de Python)", "grep -c utcnow() pipeline/*.py scripts/*.py", C + "c15_pytest_cmr_plazo_salida.txt"),
 ("513", "El tablero lee la sombra y la historia de los 34 desde raw.githubusercontent.com", "frontend/index.html:2177; frontend/historia_34.js:23",
  "CONFIRMADO (dependencia); SOSPECHA (falla)", 1, "C vencimientos (servicio externo)", "leer las líneas citadas",
  C + "INFORME.md"),
]
with open(C + "hallazgos.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "titulo", "archivo_linea", "confianza", "gravedad", "eje", "comando_reproduccion", "salida_cruda"])
    w.writerows(filas)
r = list(csv.reader(open(C + "hallazgos.csv", encoding="utf-8")))
assert all(len(x) == 8 for x in r), "columnas corridas"
print(f"filas escritas: {len(r)-1}; todas con 8 columnas")
