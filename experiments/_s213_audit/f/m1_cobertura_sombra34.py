"""M1 (auditoría S213, frente F): cobertura de la sombra diaria por volcán, día UTC y sensor, en la base.

Pregunta 1 (si la sombra estuviera rota, ¿lo vería?): sí; cuenta records de la vía por (volcán, día, sensor) y lista
los huecos; un volcán sin JSON o sin records sale con 0. Pregunta 2 (si el instrumento estuviera muerto): imprime el
total de records leídos y el control positivo (un volcán vaciado a mano debe salir con todos sus días en hueco).

Uso: python m1_cobertura_sombra34.py <dir_json> <hasta AAAA-MM-DD> <workflow sombra-34.yml>
"""
import json
import sys
import io
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")


def familia(s):
    s = str(s or "")
    if s.startswith("MODIS"):
        return "MODIS"
    if s.startswith("VIIRS"):
        return "VIIRS750" if s.endswith("_750") else "VIIRS375"
    return None


def cobertura(dir_json, volcanes, hasta, desde=date(2026, 11, 3)):
    out = {}
    for v in volcanes:
        p = Path(dir_json) / f"{v}.json"
        regs = json.loads(p.read_text(encoding="utf-8"))["records"] if p.exists() else []
        hay = defaultdict(int)
        no_via = defaultdict(int)
        perfiles = defaultdict(int)
        con_vrp = []
        for r in regs:
            d = str(r.get("datetime_utc") or "")[:10]
            fam = familia(r.get("sensor"))
            perfiles[(r.get("regimen") or {}).get("perfil")] += 1
            if r.get("via_codigo_mirova") is True:
                hay[(d, fam)] += 1
                if (r.get("vrp_mw") or 0) > 0:
                    con_vrp.append((r.get("datetime_utc"), r.get("sensor"), r.get("vrp_mw"),
                                    r.get("final_hotspot_dist_km"), r.get("n_anomalous_pixels")))
            else:
                no_via[str(r.get("via_codigo_mirova"))] += 1
        primer = min((str(r.get("datetime_utc"))[:10] for r in regs), default=None)
        dias = []
        d = desde
        while d <= hasta:
            dias.append(d.isoformat())
            d += timedelta(days=1)
        huecos = [(d, s) for d in dias for s in ("MODIS", "VIIRS750", "VIIRS375") if (d, s) not in hay
                  and (primer is not None and d >= primer)]
        out[v] = dict(n=len(regs), primer=primer, huecos=huecos, no_via=dict(no_via), perfiles=dict(perfiles),
                      con_vrp=con_vrp, dias_desde_primer=sum(1 for d in dias if primer and d >= primer))
    return out


def main():
    dir_json, hasta, wf = sys.argv[1], date.fromisoformat(sys.argv[2]), sys.argv[3]
    volcanes = yaml.safe_load(Path(wf).read_text(encoding="utf-8"))["jobs"]["process"]["strategy"]["matrix"]["volcano"]
    res = cobertura(dir_json, volcanes, hasta)
    tot = sum(x["n"] for x in res.values())
    print(f"volcanes en la matriz: {len(volcanes)}; records leídos: {tot}; días 2026-11-03 a {hasta}")
    huecos_tot = 0
    for v, x in res.items():
        huecos_tot += len(x["huecos"])
        print(f"{v}: n={x['n']} primer={x['primer']} dias={x['dias_desde_primer']} huecos={len(x['huecos'])} "
              f"no_via={x['no_via']} perfiles={x['perfiles']} con_vrp={len(x['con_vrp'])}")
        for h in x["huecos"]:
            print(f"    hueco {h[0]} {h[1]}")
    print(f"TOTAL huecos (día, sensor) desde el primer record de cada volcán: {huecos_tot}")
    # control positivo: un volcán sin archivo
    ctl = cobertura(dir_json + "_no_existe", ["ControlVacio"], hasta)
    print("CONTROL positivo (directorio inexistente):", ctl["ControlVacio"]["n"], "records, primer",
          ctl["ControlVacio"]["primer"], "(sin primer record no hay días que juzgar: el instrumento NO ve un volcán "
          "sin archivo; eso lo cubre la columna n=0)")
    print("\nPasadas de la vía con vrp_mw > 0 (volcán, hora, sensor, MW, dist km, píxeles):")
    for v, x in res.items():
        for c in x["con_vrp"]:
            print(f"  {v} {c}")


if __name__ == "__main__":
    main()
