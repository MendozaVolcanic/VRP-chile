"""M8 (auditoría S213, frente F): cuánto JSON de la sombra baja y lee el tablero al abrirse y en cada sondeo de 5 min.

frontend/index.html (e956bd923) l. 1157 lee data/sombra_34/<V>.json entero (sin ventana `_recent`) para cada preliminar,
l. 6018 al abrir y l. 6122 a 6147 cada 5 min. Este script mide el tamaño de hoy en la base y lo proyecta con el ritmo
medido de records por volcán y día. Pregunta 1: si el archivo creciera sin tope, ¿se vería? Sí: tamaño por volcán y
ritmo. Pregunta 2: instrumento muerto = 0 bytes; se imprime. La proyección es ESTIMACION lineal.
Comprimido: cabecera real de raw.githubusercontent.com de Antuco.json (m8_raw_headers.txt, gzip, 30.698 bytes).
"""
import glob, io, json, os, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
D = "D:/vrp-trabajo/temporales/s213-audit/f/base_sombra34"
tot = sum(os.path.getsize(f) for f in glob.glob(D + "/*.json"))
n = {os.path.basename(f)[:-5]: len(json.load(open(f, encoding="utf-8"))["records"]) for f in glob.glob(D + "/*.json")}
kb_rec = tot / sum(n.values()) / 1024
viejos = [v for v, k in n.items() if k > 150]
rit = sum(n[v] for v in viejos) / len(viejos) / 33   # 2026-11-03 a 2026-12-05
ant = os.path.getsize(D + "/Antuco.json")
print(f"hoy: {len(n)} archivos, {tot / 1e6:.1f} MB sin comprimir; {kb_rec:.2f} KB por record; {rit:.1f} records por volcán y día")
print(f"Antuco: {ant / 1e3:.0f} KB sin comprimir contra 30,7 KB gzip servidos: razón {ant / 30698:.0f}")
for vol, dias in ((42, 365), (87, 365), (87, 730)):
    mb = (tot / len(n) + rit * kb_rec * 1024 * dias) * vol / 1e6
    print(f"en {dias} días con {vol} volcanes: ~{mb:.0f} MB de JSON que el navegador parsea al abrir y en cada sondeo "
          f"(ESTIMACION)")
