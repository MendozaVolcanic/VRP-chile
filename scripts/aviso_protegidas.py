#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ════════════════════════════════════════════════════════════════════
# FICHA SDA · aviso_protegidas.py · SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Avisar cada día si MIROVA publicó una alerta de 1 MW o más en uno de los 11 volcanes y el tablero no; y,
#                 desde S246, si el tablero publica 0,5 MW o más en una pasada que MIROVA miró sin ver nada.
# Lógica        : Para cada pasada con alerta de MIROVA busca nuestro record del mismo volcán y sensor (±120 s) y mira si
#                 el tablero lo publica, con el predicado del propio tablero. Al revés, para cada pasada que publicamos con
#                 0,5 MW o más mira si MIROVA la listó en 0. Abre un issue; no cambia ningún dato.
# Modelo/método : Comparación determinista. NO es caja negra (punto 5.5 Res.372).
# Datos entrada : Records JSON de data/mirova_equivalent; registros públicos de MIROVA (Mirova-v1); pasadas ya juzgadas.
#                 SIN datos personales.
# Variables     : Alerta protegida (1 MW o más, lectura A), pareo de 120 s, espera de 24 h si falta el record, tabla de
#                 MIROVA sin filas de un sensor hoy ni ayer.
# Limitaciones  : Sólo ve las pasadas que MIROVA lista: si MIROVA no listó la pasada, no hay con qué comparar y no avisa. Un 0
#                 de MIROVA puede ser una escena que no pudo medir. Las alertas de menos de 1 MW que nos faltan las cuenta la
#                 auditoría semanal.
# Refs/datos    : criterio de scripts/vigilancia_guardia_modis.py (S193, S194), retirada en S241. Entrenamiento: No aplica
#                 (sin ML). Ficha: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Aviso diario: MIROVA publicó una alerta de 1 MW o más y nosotros no (S241; aprobado por Nicolás el 2026-12-26).

POR QUÉ. Que MIROVA vea un cráter caliente y el tablero no lo muestre es la falla más grave para quien está de turno. Hasta
S241 este aviso salía de las vigilancias de la guardia K, que corrían aparte el detector anterior para compararlo con el de
producción. Esa comparación cumplió su plazo en los tres sensores (57, 83 y 76 alertas de 1 MW o más, ninguna que el
detector anterior viera y el nuevo callara) y se apagó. El aviso contra MIROVA no necesita al detector anterior: aquí
queda solo.

EL CRITERIO ES EL MISMO. Una alerta protegida (lectura A) que producción miró y no publica, o de la que no tiene record
pasadas 24 h (el NRT llega con atraso), y que nadie ha juzgado. Antes esas pasadas se repartían en cinco listas según lo
que hubiera hecho K; juntas son exactamente ésta (tests/test_aviso_protegidas_s241.py lo prueba contra la función
vieja). Las pasadas juzgadas se leen de los mismos dos archivos (scripts/perdidas_aceptadas.py).

VIGILANCIA CIEGA. Un aviso que no puede mirar no da error, da silencio. Por eso avisa también si la tabla de MIROVA está
detenida (global, por sensor o por volcán), si producción no escribe un volcán y sensor, o si producción volvió a escribir
con el detector anterior (la vía no corrió). S249: y si la tabla de MIROVA no trae filas de un sensor ni de hoy ni de ayer,
sin esperar los 7 días de la auditoría.

LO CONTRARIO: PUBLICAMOS DE MÁS (S246; aprobado por Nicolás el 2026-12-28). Un cráter que el tablero muestra caliente y MIROVA
frío en la misma pasada es calor real que MIROVA no alertó, o un reflejo o una nube que nos engañó. `de_mas` avisa si
publicamos 0,5 MW o más en una pasada que MIROVA listó en 0, y ese día MIROVA no alertó ni vio calor lejano en ese sensor.
Medido antes de encenderlo: 4 pasadas de noche del 1-mar al 27-dic de 2026 y 2 de día desde el 1-sep. Cada pasada avisa una
sola vez (`avisadas`), porque aquí no hay nada pendiente que juzgar: es para mirarla ese día.

Salida: data/audit_continuous/aviso_protegidas_latest.json y una línea en aviso_protegidas_history.jsonl.
Uso: python scripts/aviso_protegidas.py --cons C.csv --ocr O.csv     (calcula y guarda)
     python scripts/aviso_protegidas.py --abrir-issues               (lee lo guardado y abre o comenta los issues)
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import perdidas_aceptadas as pa  # noqa: E402
import vigilancia_guardia_modis as vg  # noqa: E402  (se reutilizan sus lecturas de producción; la guardia no se lee)

vs, aa = vg.vs, vg.aa
SENSORES = ("MODIS", "VIIRS375", "VIIRS750")
JUZGADAS = {"MODIS": pa.JUZGADAS_GUARDIA_MODIS, "VIIRS375": pa.JUZGADAS_GUARDIA_VIIRS,
            "VIIRS750": pa.JUZGADAS_GUARDIA_VIIRS}
LATEST = os.path.join(aa.OUTDIR, "aviso_protegidas_latest.json")
HISTORY = os.path.join(aa.OUTDIR, "aviso_protegidas_history.jsonl")
PREFIJO = "MIROVA alertó y no publicamos"
PREFIJO_DE_MAS = "Publicamos calor donde MIROVA no vio nada"
PREFIJO_DE_MAS_CIEGO = "Aviso de calor publicado de más ciego"
UMBRAL_DE_MAS_MW = 0.5
DIAS_DE_MAS = 3          # MIROVA puede listar la pasada un día después; más atrás ya no es un aviso del día
# Días sin filas de un sensor que todavía son normales: 1 (ayer). En la referencia de 2026, del 10-ene al 28-dic, faltó un
# día entero una sola vez (MODIS, 8-dic).
DIAS_TABLA_SIN_FILAS = 1


def sin_publicar(pasadas, ahora, juzgadas):
    """Las pasadas protegidas que el tablero no muestra. `prod_pub` False: la miramos y callamos. None: no hay record;
    se espera ESPERA_SIN_RECORD_H porque NASA y el NRT llegan con atraso, y después también es un cráter sin ver."""
    limite = (vg._dt(ahora) - timedelta(hours=vg.ESPERA_SIN_RECORD_H)).strftime("%Y-%m-%d %H:%M:%S")
    return [p for p in pasadas if p["protegida"]
            and (p["prod_pub"] is False or (p["prod_pub"] is None and p["instante_utc"] <= limite))
            and not vs.juzgada(p, juzgadas)]


def de_mas(filas, prod, hoy):
    """Pasadas que el tablero publica con UMBRAL_DE_MAS_MW o más y que MIROVA listó en 0, en los últimos DIAS_DE_MAS días.

    POR QUÉ el negativo limpio del banco (`neg_limpio`) y no cualquier 0: si MIROVA alertó en otra pasada del mismo sensor ese
    día, el cráter está caliente y la diferencia es de una nube o del ángulo, no una sorpresa. Una alerta de MIROVA de 0,05 MW
    o menos en VIIRS 375 cuenta como 0 (D-9). Si MIROVA no listó la pasada, no se sabe qué vio: no avisa."""
    import banco_paridad as bp  # noqa: E402
    win = ((date.fromisoformat(hoy) - timedelta(days=DIAS_DE_MAS)).isoformat(), hoy)
    recs = [dict(r) for r in prod if win[0] <= r["noche"] <= win[1] and r["pub"]
            and (r.get("disp") or 0) >= UMBRAL_DE_MAS_MW]
    if not recs:
        return []
    por_vb, noche_sensor, noche_volcan, _ = bp.indexar_referencia(filas, aa._coords_por_volcan(), win,
                                                                  regla_minimas=aa.REGLA_MINIMAS)
    bp.etiquetar(recs, por_vb, noche_sensor, noche_volcan)
    return [{"volcano": r["vol"], "sensor": r["b"], "satelite": r["sensor"], "fecha_utc": r["dt"].strftime("%Y-%m-%d %H:%M"),
             "vrp_mw": round(r["disp"], 3), "luz": r["luz"], "dist_km": r.get("d_mc")}
            for r in sorted(recs, key=lambda r: (r["dt"], r["vol"], r["b"])) if r["lab"] == "neg_limpio"]


def _clave_de_mas(p):
    return f"{p['volcano']}|{p['satelite']}|{p['fecha_utc']}"


def avisadas_antes():
    """Las claves que ya salieron en un issue. Sin archivo, o roto, ninguna: repetir un aviso es mejor que perderlo."""
    try:
        with open(LATEST, encoding="utf-8") as fh:
            return list((json.load(fh).get("de_mas") or {}).get("avisadas") or [])
    except (OSError, ValueError, AttributeError):
        return []


def avisos_tabla_detenida(filas, hoy, sensor):
    """POR QUÉ: MIROVA anota una fila por pasada de cada volcán, vea calor o no. Si la tabla se detiene, no hay alertas que
    comparar y el aviso salía VERDE, igual que en un día tranquilo, hasta los 7 días de `avisos_referencia`. Pasados esos
    7 días habla ese aviso; sin ninguna fila del sensor, `avisos_referencia_modis`."""
    ultima = max((f["fecha_utc"][:10] for f in filas
                  if f.get("sensor_bucket") == sensor and (f.get("fecha_utc") or "")[:4].isdigit()), default=None)
    if ultima and DIAS_TABLA_SIN_FILAS < (date.fromisoformat(hoy) - date.fromisoformat(ultima)).days <= aa.MAX_GT_STALE_DAYS:
        return [f"No se pudo comparar lo reciente: la tabla de MIROVA no trae pasadas de {vg.ETIQUETAS[sensor]} desde el "
                f"{ultima}. Es la tabla o el scraper de Mirova-v1, no los volcanes"]
    return []


def cargar(win, encs):
    """(filas de MIROVA, records de producción con `via` y `caida_k`) de los tres sensores, con el predicado del tablero."""
    import banco_paridad as bp  # noqa: E402  (node; se carga en runtime)
    from referencia_mirova_unificada import cargar_referencia_unificada  # noqa: E402
    filas = cargar_referencia_unificada(aa.CONS, aa.OCR)
    prod = bp.cargar_nuestros(aa._coords_por_volcan(), bp.inner_desde_html(), win)
    for r in prod:
        clave = (r["vol"], r.get("sensor"), r["dt"].strftime("%Y-%m-%d %H:%M"))
        e = encs.get(r["b"]) or {}
        r["via"], r["caida_k"] = clave in e.get("via", ()), (e.get("caidas") or {}).get(clave)
    return filas, prod


def leer_crudos():
    raw = {}
    for vol in aa.VOLS:
        try:
            with open(os.path.join(vg.PRODUCCION, vol + ".json"), encoding="utf-8") as fh:
                raw[vol] = json.load(fh).get("records") or []
        except (OSError, ValueError):
            raw[vol] = []                       # sin archivo: lo dice la frescura, no una caída del script
    return raw


def inicio_ventana(hoy, encendido):
    """Como las vigilancias retiradas: desde 14 días antes de que la vía empezara en ese sensor. Una alerta sin publicar
    sigue avisando hasta que alguien la juzgue; la ventana no la deja caer sola."""
    d0 = date.fromisoformat(hoy) - timedelta(days=vg.DIAS_NULO)
    if encendido:
        d0 = min(d0, date.fromisoformat(encendido[:10]) - timedelta(days=vg.DIAS_NULO))
    return d0.isoformat()


def evaluar(hoy, ahora):
    raw = leer_crudos()
    encs = {b: vg.encendido_desde_datos(raw, sensor=b) for b in SENSORES}
    ini = {b: inicio_ventana(hoy, encs[b]["encendido_utc"]) for b in SENSORES}
    filas, prod = cargar((min(ini.values()), hoy), encs)
    diurna = vs._diurna_por_defecto()
    out = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "hoy": hoy, "sensores": {}}
    antes, falla = avisadas_antes(), None
    try:
        pasadas_de_mas = de_mas(filas, prod, hoy)
    except Exception as ex:  # noqa: BLE001  (POR QUÉ: este aviso no puede botar el principal, el de alertas que nos faltan)
        pasadas_de_mas, falla = [], f"{type(ex).__name__}: {ex}"
    vigentes = set(antes) if falla else {_clave_de_mas(p) for p in pasadas_de_mas}
    out["de_mas"] = {"umbral_mw": UMBRAL_DE_MAS_MW, "dias": DIAS_DE_MAS, "pasadas": pasadas_de_mas,
                     "avisadas": [k for k in antes if k in vigentes], "falla": falla}
    for b in SENSORES:
        win, saltadas = (ini[b], hoy), []
        # la guardia retirada entra vacía: `sombra_pub` queda en None y se quita
        pasadas = [{k: v for k, v in p.items() if k != "sombra_pub"}
                   for p in vs.pasadas_de_alerta(filas, prod, [], win, diurna=diurna) if p["sensor"] == b]
        juzgadas = vs.leer_juzgadas(JUZGADAS[b], saltadas)
        enc, flag = encs[b]["encendido_utc"], vg.flag_produccion_encendido(b)
        propios = [r for r in prod if r["b"] == b and win[0] <= r["noche"]]
        avisos = (vs.avisos_referencia(filas, hoy) or vg.avisos_referencia_modis(filas, hoy, sensor=b))
        avisos += avisos_tabla_detenida(filas, hoy, b)
        avisos += vs._avisos_frescura(propios, hoy, "producción", "nrt.yml", sensores=[b])
        avisos += vg.avisos_via(flag, enc, propios, sensor=b) + vg.avisos_caidas(flag, enc, propios, hoy, sensor=b)
        faltan = sin_publicar(pasadas, ahora, juzgadas)
        out["sensores"][b] = {
            "veredicto": "SIN_PUBLICAR" if faltan else "CIEGO" if avisos else "VERDE", "ventana": list(win),
            "sin_publicar": faltan, "avisos": avisos, "juzgadas_saltadas": saltadas,
            "n_alertas_mirova": len(pasadas), "n_protegidas": sum(p["protegida"] for p in pasadas),
            "n_juzgadas": sum(1 for p in pasadas if p["protegida"] and vs.juzgada(p, juzgadas))}
    return out


def issues(out):
    """[(prefijo del título, cuerpo)]: uno por sensor y por clase, para comentar el que ya esté abierto en vez de repetir."""
    res = []
    for b, d in out["sensores"].items():
        e, ruta = vg.ETIQUETAS[b], os.path.relpath(JUZGADAS[b], ROOT).replace(os.sep, "/")
        if d["sin_publicar"]:
            lista = "\n".join(f"- {p['volcano']} {e} {p['fecha_utc']} UTC, MIROVA {p['vrp_mirova_mw']} MW: producción "
                              f"{vg.estado_produccion(p)}" for p in d["sin_publicar"])
            res.append((f"{PREFIJO}: {e}",
                        f"MIROVA publicó estas alertas de 1 MW o más en {e} y no están en el tablero:\n\n{lista}\n\n"
                        "Qué hacer: mirar la imagen de MIROVA de esa pasada, confirmar la alerta y llevarla a Nicolás. Una "
                        f"vez decidida, anotarla en `{ruta}` para que deje de avisar.\n"
                        "Detalle: data/audit_continuous/aviso_protegidas_latest.json."))
        if d["avisos"]:
            res.append((f"Aviso contra MIROVA ciego: {e}",
                        f"El aviso diario de alertas de MIROVA sin publicar no puede mirar todo en {e}:\n\n"
                        + "\n".join(f"- {a}" for a in d["avisos"])
                        + "\n\nMientras siga así, que no haya avisos no quiere decir que no falte nada."))
        if d["juzgadas_saltadas"]:
            res.append((f"Pasada juzgada mal escrita: {e}",
                        f"Estas entradas de `{ruta}` están mal escritas y no se aceptan (esas pasadas vuelven a avisar):\n\n"
                        + "\n".join(f"- {a}" for a in d["juzgadas_saltadas"])
                        + "\n\nCorregir o borrar cada entrada, con una sola anotación por pasada."))
    dm = out.get("de_mas") or {}
    if dm.get("falla"):
        res.append((PREFIJO_DE_MAS_CIEGO, f"No se pudo revisar si publicamos calor donde MIROVA no vio nada ({dm['falla']}). El "
                    "aviso de alertas de MIROVA que nos faltan sí corrió."))
    nuevas = [p for p in dm.get("pasadas", []) if _clave_de_mas(p) not in dm.get("avisadas", [])]
    if nuevas:
        def num(x):
            return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")
        lista = "\n".join(
            f"- {p['volcano']} {vg.ETIQUETAS[p['sensor']]} {p['fecha_utc']} UTC ({p['satelite']}, de {'día' if p['luz'] == 'dia' else 'noche'}): "
            f"publicamos {num(p['vrp_mw'])} MW" + (f" a {num(p['dist_km'])} km del centro de la grilla de MIROVA" if p["dist_km"] is not None else "")
            for p in nuevas)
        res.append((PREFIJO_DE_MAS,
                    f"El tablero publica {num(UMBRAL_DE_MAS_MW)} MW o más en estas pasadas. MIROVA las miró y las listó en 0, y hasta "
                    f"la hora de este aviso no había alertado ese día en ese sensor:\n\n{lista}\n\n"
                    "Qué hacer: comparar nuestra imagen con la imagen de MIROVA de esa pasada. Puede ser calor real que MIROVA no "
                    "alertó, una nube que tapó el cráter en su lectura, o un reflejo del Sol si es de día. Un 0 de MIROVA también "
                    "puede ser una escena que no pudo medir. Cada pasada avisa una sola vez; si ya se miró, cerrar este issue.\n"
                    "Detalle: data/audit_continuous/aviso_protegidas_latest.json (de_mas)."))
    return res


def abrir_issues(lista, hoy, gh=None):
    """Un issue abierto por prefijo exacto: si ya está, se comenta. Si gh falla en uno, sigue con los demás y al final cae."""
    def _gh(*args):
        r = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise RuntimeError(r.stderr.strip())
        return r.stdout
    gh, fallas = gh or _gh, []
    for prefijo, cuerpo in lista:
        try:
            abiertos = json.loads(gh("issue", "list", "--state", "open", "--limit", "200", "--json", "number,title"))
            num = next((i["number"] for i in abiertos if i["title"].startswith(prefijo + ": ")), None)
            if num is None:
                gh("issue", "create", "--title", f"{prefijo}: {hoy}", "--body", cuerpo)
            else:
                gh("issue", "comment", str(num), "--body", f"Corrida del {hoy}:\n\n{cuerpo}")
            print("issue:", prefijo, "abierto" if num is None else f"comentado en #{num}")
        except (RuntimeError, ValueError, OSError) as ex:
            fallas.append(f"{prefijo}: {ex}")
    if fallas:
        raise SystemExit("no se pudo abrir o comentar: " + "; ".join(fallas))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cons", help="CSV consolidado de Mirova-v1 (por defecto, el snapshot del repo)")
    ap.add_argument("--ocr", help="CSV OCR de Mirova-v1 (por defecto, el snapshot del repo)")
    ap.add_argument("--hoy", help="AAAA-MM-DD: mide al cierre de ese día (pruebas)")
    ap.add_argument("--abrir-issues", action="store_true")
    a = ap.parse_args(argv)
    if a.abrir_issues:
        with open(LATEST, encoding="utf-8") as fh:
            out = json.load(fh)
        abrir_issues(issues(out), out["hoy"])
        dm = out.get("de_mas") or {}
        claves = [_clave_de_mas(p) for p in dm.get("pasadas", [])]
        if not dm.get("falla") and claves != dm.get("avisadas", []):        # recién con el issue afuera: si gh falla, la próxima corrida lo reintenta
            out["de_mas"]["avisadas"] = claves
            with open(LATEST, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(out, fh, indent=1, ensure_ascii=False)
        return
    aa.CONS, aa.OCR = a.cons or aa.CONS, a.ocr or aa.OCR
    ya = datetime.now(timezone.utc)
    hoy = a.hoy or ya.date().isoformat()
    out = evaluar(hoy, f"{hoy} 23:59:59" if a.hoy else ya.strftime("%Y-%m-%d %H:%M:%S"))
    os.makedirs(aa.OUTDIR, exist_ok=True)
    with open(LATEST, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    linea = {"date": hoy, **{b: {"veredicto": d["veredicto"], "protegidas": d["n_protegidas"],
                                 "sin_publicar": len(d["sin_publicar"]), "avisos": len(d["avisos"])}
                             for b, d in out["sensores"].items()}, "de_mas": len(out["de_mas"]["pasadas"])}
    with open(HISTORY, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(linea, ensure_ascii=False) + "\n")
    for b, d in out["sensores"].items():
        print(f"{vg.ETIQUETAS[b]}: {d['veredicto']} · {d['n_protegidas']} alertas de 1 MW o más desde {d['ventana'][0]}, "
              f"{d['n_juzgadas']} ya juzgadas, {len(d['sin_publicar'])} sin publicar")
        for p in d["sin_publicar"]:
            print(f"  SIN PUBLICAR: {p['volcano']} {p['fecha_utc']} UTC, MIROVA {p['vrp_mirova_mw']} MW: producción "
                  f"{vg.estado_produccion(p)}")
        for x in d["avisos"] + d["juzgadas_saltadas"]:
            print("  AVISO:", x)
    print(f"Publicado de más ({UMBRAL_DE_MAS_MW} MW o más y MIROVA en 0, {DIAS_DE_MAS} días): {len(out['de_mas']['pasadas'])}")
    for p in out["de_mas"]["pasadas"]:
        print(f"  DE MÁS: {p['volcano']} {p['satelite']} {p['fecha_utc']} UTC, {p['vrp_mw']} MW")


if __name__ == "__main__":
    main()
