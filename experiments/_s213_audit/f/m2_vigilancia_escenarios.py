"""M2 (auditoría S213, frente F): qué ve la vigilancia de la sombra (scripts/vigilar_sombra_34.py de main e956bd923)
el día que entra un volcán nuevo, el día que Aqua no pasa, el día que NASA no tiene datos y el día que la sombra salta.

Corre la función `vigilar` REAL de la instantánea de main (D:/vrp-trabajo/temporales/s213-audit/main/scripts) sobre
copias de los JSON en D:/vrp-trabajo/temporales/s213-audit/f/, nunca sobre el repo.

Pregunta 1 (si lo vigilado estuviera roto, ¿la medición lo vería?): cada escenario rompe algo a propósito y dice si la
vigilancia pasa de OK a CIEGA. Pregunta 2 (instrumento muerto): el escenario E0 es el control: sobre los datos de la
base tiene que dar OK, y el E1 (volcán sin archivo) es el control positivo: tiene que dar CIEGA.

Uso: python m2_vigilancia_escenarios.py
"""
import copy
import io
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
MAIN = Path("D:/vrp-trabajo/temporales/s213-audit/main")
sys.path.insert(0, str(MAIN / "scripts"))
import vigilar_sombra_34 as VS  # noqa: E402

BASE = Path("D:/vrp-trabajo/temporales/s213-audit/f/base_sombra34")
TMP = Path("D:/vrp-trabajo/temporales/s213-audit/f/m2_tmp")
WF = MAIN / ".github/workflows/sombra-34.yml"
VOLC = VS.volcanes_de_la_matriz(WF)
ALTA = VS._utc("2026-11-03T00:00:00Z")   # el workflow la pide a la API: el commit más viejo de sombra-34.yml en main


def utc(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def cargar():
    return {v: json.loads((BASE / f"{v}.json").read_text(encoding="utf-8")) for v in VOLC if (BASE / f"{v}.json").exists()}


def escribir(datos, nombre):
    d = TMP / nombre
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.json"):
        f.unlink()
    for v, x in datos.items():
        (d / f"{v}.json").write_text(json.dumps(x), encoding="utf-8")
    return d


def correr(nombre, datos, ahora, volcanes=VOLC):
    d = escribir(datos, nombre)
    r = VS.vigilar(d, volcanes, utc(ahora), 48, ALTA)
    ciegos = [c["volcano"] for c in r["ciegos"]]
    print(f"{nombre}: ahora={ahora} veredicto={r['veredicto']} ciegos={len(ciegos)} {ciegos[:12]}")
    return r


def ultimo(regs, campo):
    ts = [utc(str(r[campo]).replace(" ", "T") + ("" if str(r[campo]).endswith("Z") else "Z"))
          for r in regs if r.get("via_codigo_mirova") is True and r.get(campo)]
    return max(ts) if ts else None


def main():
    base = cargar()
    print(f"volcanes en la matriz de la base: {len(VOLC)}; JSON leídos: {len(base)}")
    AHORA = "2026-12-06T09:31:40Z"   # hora del servidor al bajar los insumos

    # E0 control: datos de la base tal cual
    correr("E0_control_base", base, AHORA)

    # E1 volcán nuevo: los 10 de la etapa 1 sin archivo (estado de main en el merge de #1195, 94882380c, 05:02 UTC,
    # antes de la primera corrida despachada). Cron de la vigilancia: 23:27 UTC.
    nuevos = VOLC[-10:]
    sin_nuevos = {v: x for v, x in base.items() if v not in nuevos}
    correr("E1_volcan_nuevo_sin_archivo", sin_nuevos, "2026-12-06T23:27:00Z")

    # E2 Aqua (MODIS) no pasa 3 días: se borran todos los records MODIS de todos los volcanes desde el 2026-12-03
    e2 = copy.deepcopy(base)
    for v, x in e2.items():
        x["records"] = [r for r in x["records"] if not (str(r.get("sensor", "")).startswith("MODIS")
                                                        and str(r.get("datetime_utc", "")) >= "2026-12-03")]
    correr("E2_sin_MODIS_desde_12-03", e2, AHORA)

    # E2b: un sensor entero muerto desde siempre (sin ningún record MODIS)
    e2b = copy.deepcopy(base)
    for v, x in e2b.items():
        x["records"] = [r for r in x["records"] if not str(r.get("sensor", "")).startswith("MODIS")]
    correr("E2b_sin_MODIS_nunca", e2b, AHORA)

    # E3 NASA sin datos: nada con processed_utc en las últimas N horas (corridas que no escriben nada)
    for h in (24, 47, 49, 72):
        corte = utc(AHORA) - timedelta(hours=h)
        e3 = copy.deepcopy(base)
        for v, x in e3.items():
            x["records"] = [r for r in x["records"] if utc(r["processed_utc"]) < corte]
        correr(f"E3_nada_escrito_en_{h}h", e3, AHORA)

    # E4 frescura por proceso y no por pasada: ¿cuántos records tienen processed_utc mucho después de su pasada?
    tot = tarde = 0
    por_ver = {}
    for v, x in base.items():
        for r in x["records"]:
            if r.get("via_codigo_mirova") is not True:
                continue
            tot += 1
            pas = utc(r["datetime_utc"].replace(" ", "T") + "Z")
            pro = utc(r["processed_utc"])
            if pro - pas > timedelta(hours=48):
                tarde += 1
                por_ver[r.get("product_version")] = por_ver.get(r.get("product_version"), 0) + 1
    print(f"E4: records de la vía con processed_utc más de 48 h después de la pasada: {tarde} de {tot} "
          f"(por product_version: {por_ver})")
    # E4b escenario: NASA sin pasadas nuevas desde hace 72 h, pero la corrida de ayer reescribió (Standard) records
    # viejos. Se simula dejando sólo pasadas de más de 72 h y marcando como escritas hace 20 h las que fueron
    # reprocesadas (las que en la base tienen processed_utc más de 48 h después de su pasada).
    corte = utc(AHORA) - timedelta(hours=72)
    e4 = copy.deepcopy(base)
    for v, x in e4.items():
        x["records"] = [r for r in x["records"] if utc(r["datetime_utc"].replace(" ", "T") + "Z") < corte]
        for r in x["records"]:
            pas = utc(r["datetime_utc"].replace(" ", "T") + "Z")
            if utc(r["processed_utc"]) - pas > timedelta(hours=48):
                r["processed_utc"] = (utc(AHORA) - timedelta(hours=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = correr("E4b_sin_pasadas_72h_con_reemplazos_recientes", e4, AHORA)
    sin_reemp = copy.deepcopy(e4)
    # cuántos volcanes «frescos» sólo por records reescritos
    print("  volcanes OK en E4b:", len(VOLC) - len(r["ciegos"]))

    # E5 la vigilancia mira processed_utc, no la fecha de la pasada: diferencia por volcán en la base
    print("E5: última pasada contra último proceso por volcán (horas antes de AHORA):")
    for v, x in base.items():
        up = ultimo(x["records"], "datetime_utc")
        ur = ultimo(x["records"], "processed_utc")
        print(f"   {v}: última pasada {up:%m-%d %H:%M} ({(utc(AHORA) - up).total_seconds() / 3600:.0f} h); "
              f"último proceso {ur:%m-%d %H:%M} ({(utc(AHORA) - ur).total_seconds() / 3600:.0f} h)")

    # E6 volcán que sale de la matriz: deja de vigilarse aunque su JSON esté muerto
    e6 = copy.deepcopy(base)
    e6["Antuco"]["records"] = []
    correr("E6a_Antuco_vacio_en_matriz", e6, AHORA)
    correr("E6b_Antuco_vacio_fuera_de_matriz", e6, AHORA, [v for v in VOLC if v != "Antuco"])


if __name__ == "__main__":
    main()
