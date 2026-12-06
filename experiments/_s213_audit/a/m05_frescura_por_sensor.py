"""M05. Ultima pasada medida por sensor y por volcan (11 Tier A), en e956bd923, separando noche y dia.
Por que: el semaforo del encabezado y la frescura de la tarjeta miran la ultima pasada de CUALQUIER sensor; si un sensor entero
deja de llegar, la tarjeta sigue verde. Esta medicion dice cuanto hace que llego cada sensor.
Pregunta 1: si un sensor estuviera muerto, su ultima pasada saldria vieja: lo veria. Pregunta 2: imprime el total de records por
sensor; un sensor con 0 records es SIN DATO, no muerto. Control positivo: MODIS_TERRA, que NASA apago (cese 2026-12-01 segun la
memoria del proyecto; aqui se mide, no se asume): su ultima pasada debe ser anterior a ese dia.
Noche/dia: se usa el mismo criterio que frontend/diurno.js? No: se usa solar_zenith_deg > 90 (noche) del record; se declara.
Escena sin datos (diag_codigo_mirova.motivo_vacio) no cuenta como pasada medida, igual que el tablero.
Hora de referencia: Sun, 06 Dec 2026 09:31:40 GMT (insumos/HORA_SERVIDOR.txt).
"""
import json, subprocess, sys, io, datetime as dt
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
AHORA = dt.datetime(2026, 12, 6, 9, 31, 40)
VOLS = ["Isluga","Lascar","Lastarria","Tupungatito","PlanchonPeteroa","NevadosDeChillan","Copahue","Llaima","Villarrica","PuyehueCordonCaulle","Chaiten"]
tot = {}
for v in VOLS:
    d = json.loads(subprocess.run(["git", "-C", REPO, "show", "e956bd923:data/mirova_equivalent/" + v + ".json"], capture_output=True).stdout)
    rs = d["records"] if isinstance(d, dict) else d
    last = {}
    for r in rs:
        s = r.get("sensor"); 
        vac = bool((r.get("diag_codigo_mirova") or {}).get("motivo_vacio"))
        noche = (r.get("solar_zenith_deg") or 0) > 90
        k = (s, "noche" if noche else "dia")
        tot[k] = tot.get(k, 0) + 1
        if vac: continue
        t = r["datetime_utc"]
        if k not in last or t > last[k]: last[k] = t
    fila = []
    for k in sorted(last):
        h = (AHORA - dt.datetime.strptime(last[k][:16], "%Y-%m-%d %H:%M")).total_seconds() / 3600
        fila.append(f"{k[0]}/{k[1]}={last[k][5:16]} ({h:.0f} h)")
    print(v, "|", "; ".join(fila))
print("records totales por (sensor, turno):", json.dumps({f"{a}/{b}": n for (a, b), n in sorted(tot.items())}))
