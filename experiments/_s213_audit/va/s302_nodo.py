# s302_nodo.py (VA). P1: si la regla "sin publicacion de MIROVA" estuviera rota, ¿esta prueba lo veria? Si: control positivo
# (fila MIROVA a +60 s confirma) y negativo (a +300 s no). P2: instrumento muerto: el control positivo falla si node no corre la funcion.
# Mide: pasada nuestra DESPUES del ultimo registro de la referencia (corte) -> _mirova_confirmed=false (el tablero dice "sin publicacion").
# Usa el codigo REAL de frontend/index.html (e956bd923) extraido por texto y ejecutado con node (regla A97), no una reconstruccion.
import re, subprocess, json, sys
SRC = open(r"D:/vrp-trabajo/temporales/s213-audit/main/frontend/index.html", encoding="utf-8").read().split("\n")
def bloque(ini_pat, fin_linea_pat=None):
    for i,l in enumerate(SRC):
        if re.match(ini_pat, l): return i
    raise SystemExit("no encontre "+ini_pat)
def funcion(nombre):
    i = bloque(r"^function "+nombre+r"\b")
    depth=0; out=[]
    for l in SRC[i:]:
        out.append(l); depth += l.count("{")-l.count("}")
        if depth==0 and "{" in "".join(out): break
    return "\n".join(out)
consts = "\n".join(l for l in SRC if re.match(r"^const MIROVA_(PASADA_MS|MINIMA_MW|MINIMA_BUCKETS)\b", l))
js = consts+"\n"+funcion("sensorGroup")+"\n"+funcion("parseUtcMs")+"\n"+funcion("mirovaSensorBucket")+"\n"+funcion("ourSensorBucket")+"\n"+funcion("enrichWithMirovaConfirmation")+"""
const ours = [
 {sensor:"VIIRS_NOAA21_750", datetime_utc:"2026-12-06 06:24"},   // pasada nuestra, posterior al corte
 {sensor:"VIIRS_NOAA20_750", datetime_utc:"2026-12-06 05:36"},   // control: MIROVA tiene fila a +60 s
 {sensor:"VIIRS_NOAA20_750", datetime_utc:"2026-12-06 03:00"},   // control negativo: fila de MIROVA a +300 s (fuera de 120 s)
];
const mir = [
 {datetime_utc:"2026-12-06 04:48:02", sensor:"VIIRS", vrp_mw:"2.0", clasificacion:"ALERTA", distancia_km:"1"},          // ultimo dato de la referencia
 {datetime_utc:"2026-12-06 05:37:00", sensor:"VIIRS", vrp_mw:"2.0", clasificacion:"ALERTA", distancia_km:"1"},
 {datetime_utc:"2026-12-06 03:05:00", sensor:"VIIRS", vrp_mw:"2.0", clasificacion:"ALERTA", distancia_km:"1"},
];
enrichWithMirovaConfirmation(ours, mir);
console.log(JSON.stringify(ours.map(r=>({t:r.datetime_utc, confirmado:r._mirova_confirmed}))));
"""
open(r"D:/vrp-trabajo/temporales/s213-audit/va/s302_probe.js","w",encoding="utf-8").write(js)
print(subprocess.run(["node", r"D:/vrp-trabajo/temporales/s213-audit/va/s302_probe.js"],capture_output=True,text=True))
