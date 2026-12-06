# s302_remoto_vs_tarjeta.py (VA). Compara lo que dice la tarjeta en vivo ("sin publicacion de MIROVA") con la fila real de Mirova-v1 (remoto).
# P1: si la tarjeta tuviera razon, no habria fila de MIROVA con VRP>0 para esa pasada. P2: control: Lascar 12-05 06:00 la tarjeta dice "confirmada": debe haber fila.
# Fuente: consolidado_remoto.csv bajado 2026-12-06 ~12:30 UTC (el ls lo muestra 09:30 en hora local de Chile) desde raw.githubusercontent.com/MendozaVolcanic/Mirova-v1/main/monitoreo_satelital/registro_vrp_consolidado.csv (51.389 filas).
# Denominador: las 6 detecciones mostradas en las tarjetas de los 11 Tier A al 2026-12-06 12:28 UTC (lista en s_navegador_salidas.txt).
import csv
rows=list(csv.DictReader(open(r'D:/vrp-trabajo/temporales/s213-audit/va/consolidado_remoto.csv',encoding='utf-8')))
casos=[("Isluga","2026-12-06 05:36","VIIRS375",0.39),("Lastarria","2026-12-06 06:24","VIIRS375",0.05),("Tupungatito","2026-12-06 06:24","VIIRS375",0.09),
       ("Nevados de Chillan","2026-12-06 06:24","VIIRS375",2.04),("Lascar","2026-12-05 06:00","VIIRS",0.29),("Chaiten","2026-12-05 06:06","VIIRS375",0.05)]
for vol,t,s,vrp in casos:
    hit=[r for r in rows if r["Volcan"]==vol and r["Sensor"]==s and abs((__import__('datetime').datetime.strptime(r["Fecha_Satelite_UTC"][:19],"%Y-%m-%d %H:%M:%S")-__import__('datetime').datetime.strptime(t,"%Y-%m-%d %H:%M")).total_seconds())<=150]
    print(vol,t,s,"nuestro",vrp,"->",[(r["Fecha_Satelite_UTC"],r["VRP_MW"],r["Clasificacion Mirova"],r["Fecha_Proceso_UTC"]) for r in hit] or "SIN FILA")
