# -*- coding: utf-8 -*-
# ════════════════════════════════════════════════════════════════════
# FICHA SDA · scripts/controles_datos_publicados.py · SDA: VRP Chile (clon MIROVA), vigilancia · ID: VRP-CL
# Objetivo      : Revisar cada semana que los records publicados sean coherentes consigo mismos: que la potencia salga
#                 de las radiancias guardadas, que los ángulos y horas sean posibles y que no haya records repetidos.
# Lógica        : lee data/mirova_equivalent (11 volcanes), data/sombra_34 y data/historia_34, aplica los controles de
#                 CONTROLES a cada record, descuenta los casos con causa conocida y avisa por los que quedan.
# Modelo/método : aritmética y efemérides, sin ML. No cambia ningún dato ni decide alertas.
# Datos entrada : los JSON publicados, volcanoes.yaml, pipeline/grillas_mirova.yaml, scripts/ceses_esperados.json y
#                 config/controles_datos_conocidos.json. SIN datos personales.
# Responsable   : VRP Chile (S236). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Controles semanales de los datos publicados (salen de la auditoría S235, controles.py).

POR QUÉ. Los demás vigilantes miran si llegan datos, si calzan con MIROVA o si el sitio sirve lo desplegado. Ninguno
recalcula lo que ya está escrito: un reproceso a medias, una mezcla de git o un cambio de esquema pueden dejar records
imposibles con todo en verde.

QUÉ NO ES. No compara con MIROVA (auto_audit_weekly.py) ni con lo que ofreció NASA (cobertura).

LO QUE TIENE CAUSA CONOCIDA no se avisa pero se cuenta (`explicados`), y viene de docs/MIROVA_DIVERGENCES.md, D36:
- `vacia`: escena declarada sin fondo; guarda la radiancia del píxel y publica 0 MW.
- `exceso_no_positivo`: el fondo es igual o más caliente que el foco; la suma negativa se publica como 0 MW.
- `fondo_cero`: no se pudo estimar el fondo; la potencia es la radiancia entera del píxel.
Una causa que se repite mucho en un volcán deja de excusar (TOPE_CAUSA): un fondo en 0 aislado es D36, en decenas de
pasadas es una falla nueva.
- `lista`: caso puntual ya revisado, en config/controles_datos_conocidos.json, con su motivo y los valores que se
  revisaron. S245 (R19-A-07, aprobado por Nicolás el 2026-12-27): sólo excusa mientras el record diga esos mismos valores.
  POR QUÉ: lo que se aceptó fue una medida (el satélite inclinado a 72 grados), no la pasada; si un reproceso la reescribe
  con un ángulo de 250, es otro defecto y antes quedaba tapado.

Salida: 0 sin defectos nuevos, 1 hay defectos nuevos, 2 sin dato (faltan carpetas o records: un control que no miró
nada no puede decir que todo está bien).
"""
import argparse
import json
import math
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
CARPETAS = {"mirova_equivalent": 11, "sombra_34": 42, "historia_34": 32}      # mínimo de volcanes que tiene que haber
INICIO = datetime(2025, 2, 15)
PREFIJOS = {"MOD021KM": "MODIS_TERRA", "MYD021KM": "MODIS_AQUA", "VNP02IMG": "VIIRS_SNPP", "VJ102IMG": "VIIRS_NOAA20",
            "VJ202IMG": "VIIRS_NOAA21", "VNP02MOD": "VIIRS_SNPP_750", "VJ102MOD": "VIIRS_NOAA20_750",
            "VJ202MOD": "VIIRS_NOAA21_750"}
# Coeficiente de Wooster por área de píxel en el nadir (km2), los de producción.
K_AREA = {"MODIS": 18.9 * 1.0, "750": 19.7 * 0.5625, "375": 18.0 * 0.140625}
CENIT_MAX = 72.0          # MODIS llega a 65,5 grados y VIIRS a unos 70 en el borde del barrido
# Records por satélite en un mes completo: el menor medido de marzo de 2025 a noviembre de 2026, en 43 volcanes, fue 21
# (febrero de 2026, Terra). Bajo 15 falta casi un tercio de lo mínimo: se perdieron records ya publicados.
MINIMO_MENSUAL = 15
FIN_HISTORIA = "2026-10"  # último mes completo de historia_34 (termina el 2026-11-02, donde parte la sombra)
TOPE_CAUSA = (5, 0.002)   # por volcán y control: 5 casos o el 0,2 % de sus records; lo mayor medido fue 6 de 8.471
SEMILADO_GRILLA_KM = 25.5 * math.sqrt(2) + 0.5      # esquina de la grilla de 51 km, más media celda


def familia(sensor):
    return "MODIS" if sensor.startswith("MODIS") else "750" if sensor.endswith("_750") else "375"


def km(lat1, lon1, lat2, lon2):
    a, b, c, d = map(math.radians, (lat1, lon1, lat2, lon2))
    h = math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def cenit_solar(t, lat, lon):
    """Posición aproximada del Sol (Astronomical Almanac, error bajo 0,1 grados): basta para un control de 2 grados."""
    n = (t - datetime(2000, 1, 1, 12)).total_seconds() / 86400
    g = math.radians((357.528 + 0.9856003 * n) % 360)
    lam = math.radians((280.460 + 0.9856474 * n) % 360 + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    e = math.radians(23.439 - 4e-7 * n)
    ra, dec = math.atan2(math.cos(e) * math.sin(lam), math.cos(lam)), math.asin(math.sin(e) * math.sin(lam))
    h = math.radians(((18.697374558 + 24.06570982441908 * n) % 24) * 15 + lon) - ra
    la = math.radians(lat)
    return math.degrees(math.acos(max(-1, min(1, math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(h)))))


def _hora(s, formato="%Y-%m-%d %H:%M"):
    try:
        return datetime.strptime(s, formato)
    except (TypeError, ValueError):
        return None


def controlar(r, v, ahora, ceses):
    """Códigos de los controles que este record no pasa. `v`: volcán, con lat, lon (punto de medida), inner y centro."""
    malos = []
    mal = lambda codigo, condicion: malos.append(codigo) if condicion else None
    d, pc = r.get("diag_codigo_mirova") or {}, r.get("primary_cluster") or {}
    sensor, granulo = str(r.get("sensor")), str(r.get("granule"))
    t, vrp, n = _hora(r.get("datetime_utc")), r.get("vrp_mw"), r.get("n_anomalous_pixels")
    if sensor not in PREFIJOS.values():
        return ["sensor_desconocido"]
    if t is None or not INICIO <= t <= ahora:
        return ["fecha_imposible"]
    # Identidad
    p = granulo.split(".")
    mal("granulo_de_otro_sensor", PREFIJOS.get(p[0].replace("_NRT", "")) != sensor)
    mal("hora_distinta_al_granulo", len(p) < 3 or _hora(p[1] + p[2], "A%Y%j%H%M") != t)
    mal("satelite_despues_de_su_cese", sensor in ceses and t > ceses[sensor])
    mal("version_no_calza_con_el_granulo", ("NRT" in granulo) != (r.get("product_version") == "nrt"))
    mal("sin_via_o_sin_regimen", r.get("via_codigo_mirova") is not True or not (r.get("regimen") or {}).get("perfil"))
    proc = _hora(str(r.get("processed_utc"))[:19], "%Y-%m-%dT%H:%M:%S")
    mal("procesado_antes_de_la_pasada", proc is None or proc < t)
    # Potencia
    if not isinstance(vrp, (int, float)) or not 0 <= vrp <= 50000 or not isinstance(n, int):
        return malos + ["potencia_imposible"]
    lh, lb = d.get("L_hot"), d.get("L_bk")
    exigidos = [d.get("dayflag"), d.get("sunglint")]
    if n > 0:       # sin fondo estimado (L_bk en 0) la temperatura de fondo no existe
        exigidos += [lh, lb, pc.get("vrp_mw"), r.get("t_max_k"), 0 if lb == 0 else r.get("t_bg_k"), d.get("n_abs"), d.get("n_p1"), d.get("n_p2")]
    mal("campo_ausente", None in exigidos)
    if lh is not None and lb is not None:
        esperado = K_AREA[familia(sensor)] * (lh - lb)
        mal("potencia_distinta_a_sus_radiancias", abs(vrp - max(esperado, 0)) > max(0.002, 0.002 * abs(esperado)))
    mal("cumulo_distinto_a_la_suma", pc.get("vrp_mw") is not None and abs(pc["vrp_mw"] - vrp) > 0.0011)
    px = r.get("anomaly_pixels") or []
    mal("lista_de_pixeles_distinta_al_conteo", len(px) != n)
    pases = [d.get(k) for k in ("n_abs", "n_p1", "n_p2")]
    mal("pases_no_suman_el_conteo", None not in pases and sum(pases) != n)
    mal("alerta_sin_potencia_o_al_reves", (n > 0) != (vrp > 0))
    mal("escena_vacia_con_potencia", d.get("motivo_vacio") is not None and vrp > 0)
    tmax, tbg = r.get("t_max_k"), r.get("t_bg_k")
    mal("temperatura_maxima_imposible", tmax is not None and not 200 <= tmax <= (683 if familia(sensor) == "750" else 500))
    mal("fondo_imposible", (tbg is not None and not 180 <= tbg <= 340) or (lb == 0 and vrp > 0))
    mal("maxima_bajo_el_fondo", tmax is not None and tbg is not None and tmax < tbg)
    if px and tmax is not None and px[0].get("bt_k") is not None:
        mal("maxima_distinta_al_pixel_mas_caliente", abs(max(x.get("bt_k") or 0 for x in px) - tmax) > 0.02)
    # Geometría
    ang = [r.get(k) for k in ("sensor_zenith_deg", "solar_zenith_deg", "sensor_azimuth_deg", "solar_azimuth_deg")]
    if None in ang or not (0 <= ang[0] <= CENIT_MAX and 0 <= ang[1] <= 180 and all(-180.01 <= a <= 360 for a in ang[2:])):
        malos.append("angulo_imposible")
    # S245 (R19-A-07): el Sol se revisa aunque falle otro ángulo; si no, un ángulo excusado tapaba una hora o un día cambiados.
    if isinstance(ang[1], (int, float)) and 0 <= ang[1] <= 180:
        mal("sol_fuera_de_efemerides", abs(ang[1] - cenit_solar(t, v["lat"], v["lon"])) > 2)
        mal("dia_y_noche_cambiados", d.get("dayflag") is not None and (d["dayflag"] == 1) != (ang[1] < 90))
    s, vacio = d.get("sunglint"), d.get("motivo_vacio")
    # S250: con la regla sin corte de reflejo (en prueba, D46) una pasada diurna bajo 12 grados se mide a propósito y lo dice.
    sin_corte = any(str(x).endswith("_sin_corte_reflejo") for x in d.get("reglas_mirova") or [])
    if s is not None:
        mal("reflejo_solar_mal_declarado", (vacio == "sunglint" and (s >= 12 or sin_corte))
            or (vacio is None and s < 12 and d.get("dayflag") == 1 and not sin_corte))
    lat, lon, dist = (r.get("final_hotspot_" + k) for k in ("lat", "lon", "dist_km"))
    if None in (lat, lon, dist):
        mal("alerta_sin_posicion", n > 0)
        return malos
    mal("distancia_no_calza_con_la_posicion", abs(km(lat, lon, v["lat"], v["lon"]) - dist) > 0.15)
    mal("posicion_distinta_a_la_del_cumulo", pc.get("centroid_lat") is not None
        and km(lat, lon, pc["centroid_lat"], pc["centroid_lon"]) > 0.2)
    if v.get("centro"):
        # POR QUÉ desde el centro de la grilla: así decide la clase la vía (D-603); el campo de distancia mide al cráter.
        c = km(lat, lon, *v["centro"])
        mal("foco_fuera_de_la_grilla", c > SEMILADO_GRILLA_KM)
        if v.get("inner") and abs(c - v["inner"]) > 0.05:       # en el borde exacto manda el redondeo del centro
            mal("clase_no_calza_con_el_radio", (c <= v["inner"]) != (r.get("distance_class") == "summit"))
    else:
        mal("foco_fuera_de_la_grilla", dist > SEMILADO_GRILLA_KM + 5)
    return malos


def causa(r, codigo):
    """La causa conocida (D36) que explica el defecto, o None. Cada causa sólo excusa los controles que toca."""
    d = r.get("diag_codigo_mirova") or {}
    lh, lb, vrp = d.get("L_hot"), d.get("L_bk"), r.get("vrp_mw")
    if codigo in ("potencia_distinta_a_sus_radiancias", "pases_no_suman_el_conteo") and vrp == 0 \
            and d.get("motivo_vacio") == "fondo_no_estimado":
        return "vacia"
    if codigo in ("cumulo_distinto_a_la_suma", "alerta_sin_potencia_o_al_reves", "maxima_bajo_el_fondo") and vrp == 0 \
            and None not in (lh, lb) and lh <= lb and ((r.get("primary_cluster") or {}).get("vrp_mw") or 0) <= 0:
        return "exceso_no_positivo"
    if codigo == "fondo_imposible" and lb == 0 and not r.get("t_bg_k"):
        return "fondo_cero"
    return None


def meses_pobres(corpus, por_mes, primer_mes, ahora, ceses):
    """[(satélite, «mes: n records»)] de los meses completos con menos records que MINIMO_MENSUAL.

    POR QUÉ: los demás controles miran los records que hay; si una mezcla de git o un reproceso bota la mitad, los que
    quedan siguen siendo sanos. La sombra se cuenta desde el mes siguiente al primer record de cada volcán, porque se
    agregan volcanes; en los otros dos, desde marzo de 2025. El mes en curso no se mira: lo cubre data/cobertura."""
    fin = FIN_HISTORIA if corpus == "historia_34" else (ahora.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    a, m = map(int, (primer_mes if corpus == "sombra_34" else INICIO.strftime("%Y-%m")).split("-"))
    out = []
    while True:
        a, m = (a, m + 1) if m < 12 else (a + 1, 1)
        mes = f"{a}-{m:02d}"
        if mes > fin:
            return out
        for s in sorted(set(PREFIJOS.values())):
            if not (s in ceses and mes >= ceses[s].strftime("%Y-%m")) and por_mes[(s, mes)] < MINIMO_MENSUAL:
                out.append((s, f"{mes}: {por_mes[(s, mes)]} records"))


def no_finito(x):
    if isinstance(x, dict):
        return any(map(no_finito, x.values()))
    if isinstance(x, list):
        return any(map(no_finito, x))
    return isinstance(x, float) and not math.isfinite(x)


def revisar_archivo(args):
    corpus, ruta, v, ahora, ceses, conocidos = args
    raros = []                                    # NaN e infinitos: Python los acepta, JSON.parse del navegador no
    doc = json.loads(Path(ruta).read_text(encoding="utf-8"), parse_constant=lambda s: raros.append(s) or float("nan"))
    volcan, recs = Path(ruta).stem, doc.get("records") or []
    nuevos, explicados, usados = [], Counter(), set()

    def anotar(codigo, r):
        c = causa(r, codigo)
        clave = (corpus, codigo, volcan, str(r.get("sensor")), str(r.get("datetime_utc")))
        if c is None and clave in conocidos and all(k in r and r[k] == x for k, x in conocidos[clave].items()):
            c = "lista"; usados.add(clave)
        if c is None:
            nuevos.append(clave)
        else:
            explicados[f"{codigo}: {c}"] += 1
    if doc.get("volcano") != volcan:
        nuevos.append((corpus, "archivo_de_otro_volcan", volcan, "", ""))
    vistos, granulos, previo, por_mes = set(), set(), "", Counter()
    if raros and no_finito({k: x for k, x in doc.items() if k != "records"}):
        nuevos.append((corpus, "valor_no_finito", volcan, "", ""))
    for r in recs:
        if not isinstance(r, dict):
            nuevos.append((corpus, "record_ilegible", volcan, "", str(r)[:40])); continue
        por_mes[(r.get("sensor"), str(r.get("datetime_utc"))[:7])] += 1
        if raros and no_finito(r):
            anotar("valor_no_finito", r); continue
        clave, g = (r.get("datetime_utc"), r.get("sensor")), (r.get("granule"), r.get("sensor"))
        if clave in vistos:
            anotar("record_repetido", r)
        elif g in granulos:
            anotar("granulo_repetido", r)
        if str(clave[0]) < previo:
            anotar("fuera_de_orden", r)
        vistos.add(clave); granulos.add(g); previo = str(clave[0])
        try:
            for codigo in controlar(r, v, ahora, ceses):
                anotar(codigo, r)
        except (TypeError, ValueError, AttributeError, KeyError):      # un campo de otro tipo no tumba la revisión
            anotar("record_ilegible", r)
    for c, k in explicados.items():
        if not c.endswith(": lista") and k > max(TOPE_CAUSA[0], TOPE_CAUSA[1] * len(recs)):
            nuevos.append((corpus, "causa_conocida_demasiado_frecuente", volcan, "", f"{c}, {k} veces"))
    if recs:
        primero = min((mes for _, mes in por_mes), default="")
        nuevos += [(corpus, "mes_con_pocos_records", volcan, s, t) for s, t in meses_pobres(corpus, por_mes, primero, ahora, ceses)]
    return corpus, volcan, len(recs), nuevos, explicados, usados


def volcanes(raiz):
    grillas = yaml.safe_load((raiz / "pipeline" / "grillas_mirova.yaml").read_text(encoding="utf-8"))["volcanes"]
    out = {}
    for v in yaml.safe_load((raiz / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]:
        g = grillas.get(v["name"])
        out[v["name"]] = {"lat": v.get("vent_lat") or v["lat"], "lon": v.get("vent_lon") or v["lon"],
                          "inner": v.get("inner_radius_km"), "replica": bool(v.get("mirova_monitored")),
                          "centro": (g["centro_lat"], g["centro_lon"]) if g else None}
    return out


def leer_ceses(raiz):
    d = json.loads((raiz / "scripts" / "ceses_esperados.json").read_text(encoding="utf-8"))
    return {s: _hora(c["desde_utc"][:16].replace("T", " ")) for c in d["ceses"] for s in c["sensores"]}


def revisar(raiz, ahora, conocidos, procesos=4):
    vs, ceses, tareas, sin_dato = volcanes(raiz), leer_ceses(raiz), [], []
    if not ceses:
        sin_dato.append("ceses_esperados.json sin ningún cese legible")
    for corpus, minimo in CARPETAS.items():
        # En mirova_equivalent sólo los 11 con réplica: los demás son restos de abril del detector anterior (AD-02, S235).
        rutas = [p for p in sorted((raiz / "data" / corpus).glob("*.json")) if p.stem in vs
                 and (corpus != "mirova_equivalent" or vs[p.stem]["replica"])]
        if len(rutas) < minimo:
            sin_dato.append(f"{corpus}: {len(rutas)} volcanes, se esperaban {minimo}")
        tareas += [(corpus, str(p), vs[p.stem], ahora, ceses, conocidos) for p in rutas]
    if procesos > 1:
        with ProcessPoolExecutor(procesos) as ex:
            res = list(ex.map(revisar_archivo, tareas))
    else:
        res = [revisar_archivo(x) for x in tareas]
    n, nuevos, explicados, usados = Counter(), [], Counter(), set()
    for corpus, volcan, k, nu, ex_, us in res:
        n[corpus] += k; nuevos += nu; usados |= us
        for c, x in ex_.items():
            explicados[f"{corpus}, {c}"] += x
        if not k:
            sin_dato.append(f"{corpus}/{volcan}: sin records")
    return {"generado_utc": ahora.strftime("%Y-%m-%dT%H:%M:%SZ"), "records": dict(n), "nuevos": sorted(nuevos),
            "explicados": dict(sorted(explicados.items())), "sin_dato": sin_dato,
            "conocidos_que_ya_no_salen": sorted(set(conocidos) - usados)}


def resumen(res):
    total = sum(res["records"].values())
    lin = [f"Records revisados: {total} ({', '.join(f'{k} {v}' for k, v in res['records'].items())})."]
    if res["sin_dato"]:
        lin.append("SIN DATO: " + "; ".join(res["sin_dato"][:10]))
    lin.append(f"Defectos nuevos: {len(res['nuevos'])}.")
    por = Counter((x[0], x[1]) for x in res["nuevos"])
    for (corpus, codigo), k in por.most_common():
        ej = [" ".join(x[2:]) for x in res["nuevos"] if x[:2] == (corpus, codigo)][:5]
        lin.append(f"- {corpus}, {codigo}: {k}. Ejemplos: {'; '.join(ej)}")
    if any(x[1] == "distancia_no_calza_con_la_posicion" for x in res["nuevos"]):
        lin.append("Si las distancias fallan en todo un volcán, mirar primero si cambió su cráter en volcanoes.yaml: lo ya publicado mide desde el punto anterior.")
    lin.append("Con causa conocida (no se avisan): " + ("; ".join(f"{k} {v}" for k, v in res["explicados"].items()) or "ninguno") + ".")
    if res["conocidos_que_ya_no_salen"]:
        lin.append(f"De la lista de casos conocidos, {len(res['conocidos_que_ya_no_salen'])} ya no aparecen con los valores revisados: se pueden quitar (si cambiaron, el defecto sale arriba como nuevo).")
    return "\n".join(lin)


def leer_conocidos(ruta):
    """{(carpeta, control, volcán, sensor, pasada): {campo: valor revisado}}. Un caso sin sus valores no se acepta."""
    out = {}
    for g in json.loads(Path(ruta).read_text(encoding="utf-8"))["grupos"]:
        for c in g["casos"]:
            if not g["campos"] or len(c) != 3 + len(g["campos"]):
                raise ValueError(f"caso conocido sin los valores que se revisaron: {g['carpeta']}, {g['control']}, {c}")
            out[(g["carpeta"], g["control"], *c[:3])] = dict(zip(g["campos"], c[3:]))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="Controles semanales de los datos publicados")
    p.add_argument("--raiz", default=str(RAIZ)); p.add_argument("--conocidos")
    p.add_argument("--json-out"); p.add_argument("--resumen-out"); p.add_argument("--procesos", type=int, default=4)
    a = p.parse_args(argv)
    raiz = Path(a.raiz)
    conocidos = leer_conocidos(a.conocidos or raiz / "config" / "controles_datos_conocidos.json")
    ahora = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=5)
    res = revisar(raiz, ahora, conocidos, a.procesos)
    texto = resumen(res)
    print(texto, flush=True)
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.resumen_out:
        Path(a.resumen_out).write_text(texto, encoding="utf-8")
    return 2 if res["sin_dato"] else 1 if res["nuevos"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
