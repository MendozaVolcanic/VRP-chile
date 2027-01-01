# -*- coding: utf-8 -*-
# FICHA SDA (Resolución CPLT N°372). Nombre: reemplazo de la historia publicada de los 11 con el detector vigente.
# Propósito      : que toda la serie publicada mida el calor de la misma forma, para que un cambio en el gráfico sea del
#                  volcán y no del día en que cambió el método (2026-12-28).
# Lógica         : compara pasada por pasada la serie publicada con el reproceso y reemplaza sólo lo medido con el método
#                  anterior, con las reglas de abajo. Todo o nada, y por defecto es un ensayo que no escribe.
# Datos entrada  : JSON publicados; unión del reproceso (un .json.gz por volcán, informe_union.json y, si hay,
#                  rapidas_aqua.json.gz con las versiones rápidas de Aqua rescatadas).
# Salida         : JSON publicados reescritos (sólo con --aplicar) y un informe JSON.
# Responsable    : Nicolás Mendoza (SERNAGEOMIN). Reproceso por etapas aprobado por Nicolás el 2026-12-28; cada reemplazo
#                  pide su aprobación aparte (A45).
"""Reemplaza una ventana de la historia publicada con el reproceso del detector vigente (S249, etapa 0 del plan S248).

REGLAS, y por qué. Una pasada es (minuto, sensor).
- MÉTODO NUEVO = `diag_codigo_mirova.triangulos` en «grados», en MODIS además `fondo` en «vecinas», y (S250) `reglas_mirova`
  IGUAL a la lista que corresponde al perfil del reproceso para ese sensor, volcán y luz (pipeline/reglas_mirova.py, la misma
  función que la escribe). Sin esto último lo que el vivo escribe desde el 2026-12-28 pasaría por ya medido con las reglas
  nuevas. Igual y no «contiene»: una regla de más también es otro método. Lo publicado que ya lo trae no se toca: lo escribió el NRT vigente. Eso también hace repetible el guion (el flujo lo corre hasta 5 veces).
- Sólo entra un record con el método nuevo. Una escena no medida sin la marca no entra; un record medido sin ella rehúsa todo,
  porque el reproceso habría corrido con otro código.
- Una escena no medida (reflejo solar, sin ángulo, hueco) no borra una alerta medida: no dice que no haya calor (S209).
- Aqua: MIROVA publica la versión rápida, que NASA borra a los días. Si se rescató, entra la rápida y la definitiva queda en
  `standard_alternativo`, igual que en `pipeline/store.py`. Si lo publicado es rápido y no hay rescate, no se pisa.
- Fuera de eso, una versión rápida no reemplaza a una definitiva.
- Lo que el reproceso no trajo se conserva y se lista. Lo que trajo de más se agrega y se lista. Los dos tienen tope.
- Lo que no se reemplaza queda con su método anterior y a la vista en el informe: nada se omite en silencio.
- TODO O NADA entre todos los volcanes: primero se arma todo, después se escribe.
VUELTA ATRÁS: `--restaurar-desde DIR` (una copia de la serie en el tag previo) repone sólo la ventana y deja lo que escribió
el NRT. No sirve `git revert`: borraría las noches nuevas.

Uso: python experiments/_s249_historia/aplicar_historia.py --union DIR --desde D --hasta D --codigo-sha SHA[,SHA] \
        [--perfil _s172_retro_s250] --max-sin-par 0 --max-agregados 0 --informe RUTA [--volcanes A,B] [--datos DIR] [--aplicar]
Prueba: tests/test_historia_s249.py.
"""
from __future__ import annotations

import argparse
import copy
import gzip
import json
import os
import sys
from collections import Counter
from datetime import date
from functools import lru_cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
from pipeline import profile as _perfil  # noqa: E402
from pipeline import reglas_mirova as RG  # noqa: E402
from pipeline.store import crater_ciego  # noqa: E402

PERFIL = "_s172_retro_s248"
PERFILES = (PERFIL, "_s172_retro_s250", "_s172_retro_s251")   # S250: el segundo suma D42 a D47; S251: el tercero, D48 y D49, y mide como producción
LOS_11 = ("Isluga", "Lascar", "Lastarria", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue", "Llaima",
          "Villarrica", "PuyehueCordonCaulle", "Chaiten")
CAMPOS_ALTERNATIVO = ("product_version", "granule", "vrp_mw", "n_anomalous_pixels", "via_codigo_mirova", "distance_class",
                      "final_hotspot_dist_km")


class Rehusado(Exception):
    pass


def minuto(dt) -> str:
    return str(dt or "").replace("T", " ").rstrip("Z")[:16]


def clave(r) -> tuple:
    return minuto(r.get("datetime_utc")), r.get("sensor")


def dia(r) -> str:
    return minuto(r.get("datetime_utc"))[:10]


def _diag(r) -> dict:
    d = r.get("diag_codigo_mirova")
    return d if isinstance(d, dict) else {}


@lru_cache(maxsize=None)
def flags_de(perfil):
    """Los interruptores de las reglas nuevas en `perfil`, leídos con el cargador del pipeline (herencia incluida)."""
    previo = os.environ.get("VRP_PROFILE")
    os.environ["VRP_PROFILE"] = perfil
    try:
        return RG.de_thresholds(_perfil._load_profile()["thresholds"])
    finally:
        if previo is None:
            del os.environ["VRP_PROFILE"]
        else:
            os.environ["VRP_PROFILE"] = previo


def metodo_nuevo(r, volcan, perfil=PERFIL) -> bool:
    d, s = _diag(r), str(r.get("sensor"))
    familia = "MODIS" if s.startswith("MODIS") else "VIIRS750" if s.endswith("_750") else "VIIRS375"
    return d.get("triangulos") == "grados" and (familia != "MODIS" or d.get("fondo") == "vecinas") \
        and (d.get("reglas_mirova") or []) == RG.vigentes(flags_de(perfil), familia, volcan, d.get("dayflag"))


def reglas_ajenas(r, volcan, perfil=PERFIL) -> list:
    """Las reglas con que se midió lo publicado y que `perfil` no trae: ese record es de un método posterior."""
    s = str(r.get("sensor"))
    familia = "MODIS" if s.startswith("MODIS") else "VIIRS750" if s.endswith("_750") else "VIIRS375"
    return sorted(set(_diag(r).get("reglas_mirova") or []) - set(RG.vigentes(flags_de(perfil), familia, volcan, _diag(r).get("dayflag"))))


def medida(r) -> bool:
    return bool(_diag(r)) and not _diag(r).get("motivo_vacio")


def alerta(r) -> bool:
    return bool(r.get("n_anomalous_pixels")) and (r.get("vrp_mw") or 0) > 0


def _indice(records, que) -> dict:
    out = {}
    for r in records:
        k = clave(r)
        if k in out:
            raise Rehusado(f"REHUSADO: pasada repetida en {que}: {k}")
        out[k] = r
    return out


def validar_union(union, inf_v, volcan, desde, hasta, shas, perfil=PERFIL) -> None:
    """POR QUÉ antes de tocar nada: el perfil, el commit y la marca son la única prueba de con qué detector se midió."""
    if union.get("volcano") != volcan:
        raise Rehusado(f"REHUSADO: la unión de {volcan} dice ser de {union.get('volcano')!r}")
    for r in union.get("records", []):
        reg = r.get("regimen") or {}
        if reg.get("perfil") != perfil or reg.get("codigo_sha") not in shas:
            raise Rehusado(f"REHUSADO: {volcan} {clave(r)} viene de {reg.get('perfil')!r} en {reg.get('codigo_sha')!r}")
        if r.get("via_codigo_mirova") is not True:
            raise Rehusado(f"REHUSADO: {volcan} {clave(r)} no es de la vía")
        if medida(r) and not metodo_nuevo(r, volcan, perfil):
            raise Rehusado(f"REHUSADO: {volcan} {clave(r)} está medida sin la marca del método de {perfil}; "
                           f"trae las reglas {_diag(r).get('reglas_mirova') or []}")
    if inf_v.get("huecos"):
        raise Rehusado(f"REHUSADO: a la unión de {volcan} le faltan días: {inf_v['huecos'][:10]}")
    if not inf_v.get("desde") or inf_v["desde"] > desde or not inf_v.get("hasta") or inf_v["hasta"] < hasta:
        raise Rehusado(f"REHUSADO: la unión de {volcan} cubre {inf_v.get('desde')}..{inf_v.get('hasta')}, no {desde}..{hasta}")


def validar_rapidas(rapidas, volcan, shas, perfil=PERFIL) -> None:
    """Las rápidas rescatadas entran a la serie igual que la unión: se les exige lo mismo (verificador S249)."""
    for r in rapidas:
        reg = r.get("regimen") or {}
        if reg.get("perfil") != perfil or reg.get("codigo_sha") not in shas or r.get("via_codigo_mirova") is not True \
                or r.get("sensor") != "MODIS_AQUA" or r.get("product_version") != "nrt" or (medida(r) and not metodo_nuevo(r, volcan, perfil)):
            raise Rehusado(f"REHUSADO: la rápida {volcan} {clave(r)} no es de Aqua medida con {perfil} en un código aceptado")


# POR QUÉ esta lista: es lo que el tablero muestra o usa para decidir si publica. Un cambio aquí que no se liste es un cambio
# que Nicolás no vería al aprobar (verificador S249: el valor del tablero cambiaba sin aparecer en el informe).
def visible(r) -> dict:
    pc = r.get("primary_cluster") or {}
    return {"vrp": r.get("vrp_mw"), "tablero": pc.get("vrp_mw"), "n": r.get("n_anomalous_pixels"),
            "clase": r.get("distance_class"), "lat": r.get("final_hotspot_lat"), "lon": r.get("final_hotspot_lon"),
            "dist_km": r.get("final_hotspot_dist_km"), "dist_cumulo_km": pc.get("centroid_dist_km"),
            "motivo": _diag(r).get("motivo_vacio"), "version": r.get("product_version")}


def _al_lado(definitiva) -> dict:
    """Los mismos campos que escribe pipeline/store.py al conservar la rápida."""
    alt = {k: definitiva.get(k) for k in CAMPOS_ALTERNATIVO}
    alt["vrp_tablero_mw"] = (definitiva.get("primary_cluster") or {}).get("vrp_mw")
    return alt


def _con_su_definitiva(rapida, definitiva):
    m = copy.deepcopy(rapida)
    if definitiva is not None and medida(definitiva) and definitiva.get("product_version") == "standard":
        m["standard_alternativo"] = _al_lado(definitiva)
    return m


def reemplazar(publicado, union, rapidas, desde, hasta, perfil=PERFIL, retiradas=()):
    """(store nuevo, informe). No modifica las entradas.

    retiradas (S255): reglas que se corrigieron y ya no rigen, por su nombre completo. POR QUÉ hay que nombrarlas: la marca no dice
    cuál de dos reglas es la posterior. Sin nombrarla, lo medido con ella cuenta como de un método más nuevo y todo se rehúsa."""
    vigentes = {x for f in ("MODIS", "VIIRS375", "VIIRS750") for d in (0, 1) for x in RG.vigentes(flags_de(perfil), f, publicado["volcano"], d)}
    if vigentes & set(retiradas):
        raise Rehusado(f"REHUSADO: {sorted(vigentes & set(retiradas))} rige en {perfil}: no se puede dar por retirada")
    en = lambda r: desde <= dia(r) <= hasta  # noqa: E731
    nuevo_metodo = lambda r: metodo_nuevo(r, publicado["volcano"], perfil)  # noqa: E731
    _indice(publicado["records"], "la serie publicada")
    nuevos = _indice([r for r in union.get("records", []) if en(r)], "la unión")
    rescate = _indice([r for r in rapidas if en(r)], "las rápidas")
    for k, r in rescate.items():
        if k[1] != "MODIS_AQUA" or r.get("product_version") != "nrt" or (r.get("regimen") or {}).get("perfil") != perfil:
            raise Rehusado(f"REHUSADO: {k} no es una rápida de Aqua medida con {perfil}")
    n = Counter()
    listas = {x: [] for x in ("sin_par", "sin_marca", "alerta_conservada_por_no_medida", "aqua_rapida_conservada",
                              "version_menor", "agregados_claves", "cambios", "rapidas_sin_usar")}
    salida, dias_antes = [], set()
    for r in publicado["records"]:
        if not en(r):
            salida.append(copy.deepcopy(r))
            continue
        n["en_ventana"] += 1
        dias_antes.add(dia(r))
        k = clave(r)
        ajenas = [x for x in reglas_ajenas(r, publicado["volcano"], perfil) if x not in retiradas]
        if ajenas:   # POR QUÉ: un reproceso con menos reglas devolvería la serie a un método anterior sin que nadie lo note
            raise Rehusado(f"REHUSADO: {publicado['volcano']} {k} ya está publicada con reglas que {perfil} no trae: {ajenas}")
        nuevo, rap = nuevos.pop(k, None), rescate.pop(k, None)
        fila = [*k, r.get("vrp_mw")]
        if rap is not None and (nuevo_metodo(r) or not medida(rap)):
            listas["rapidas_sin_usar"].append([*k, _diag(rap).get("motivo_vacio") or "la pasada ya trae el método nuevo"])
        if nuevo_metodo(r):
            n["ya_con_metodo_nuevo"] += 1
            salida.append(copy.deepcopy(r))
            continue
        usa_rapida = rap is not None and medida(rap) and not crater_ciego(rap) and nuevo_metodo(rap)
        cand = rap if usa_rapida else nuevo
        motivo = None
        if cand is None:
            motivo = "sin_par"
        elif not nuevo_metodo(cand):
            motivo = "sin_marca"
        elif alerta(r) and not _diag(r).get("motivo_vacio") and (not medida(cand) or crater_ciego(cand)):
            motivo, fila = "alerta_conservada_por_no_medida", fila + [_diag(cand).get("motivo_vacio")]
        elif not usa_rapida and k[1] == "MODIS_AQUA" and r.get("product_version") == "nrt" and medida(r) and not crater_ciego(r) \
                and cand.get("product_version") != "nrt":
            motivo = "aqua_rapida_conservada"
        elif not usa_rapida and r.get("product_version") == "standard" and cand.get("product_version") != "standard":
            motivo = "version_menor"
        if motivo:
            listas[motivo].append(fila)
            salida.append(copy.deepcopy(r))
            continue
        m = _con_su_definitiva(cand, nuevo) if usa_rapida else copy.deepcopy(cand)
        n["con_rapida_rescatada"] += usa_rapida
        # POR QUÉ: dice cuándo se publicó por primera vez la pasada; al que no lo tenía no se le inventa (S150)
        if r.get("first_processed_utc"):
            m["first_processed_utc"] = r["first_processed_utc"]
        else:
            m.pop("first_processed_utc", None)
        salida.append(m)
        n["reemplazados"] += 1
        antes, despues = visible(r), visible(m)
        dif = [x for x in antes if antes[x] != despues[x]]
        if dif:
            listas["cambios"].append({"clave": list(k), "cambia": dif, **{f"{x}_antes": antes[x] for x in antes},
                                      **{f"{x}_despues": despues[x] for x in despues}})
    for k in sorted(nuevos):
        r, rap = nuevos[k], rescate.pop(k, None)
        if rap is not None and medida(rap) and not crater_ciego(rap) and nuevo_metodo(rap):
            r = _con_su_definitiva(rap, r)
            n["con_rapida_rescatada"] += 1
        if not nuevo_metodo(r):
            listas["sin_marca"].append([*k, r.get("vrp_mw")])
            continue
        salida.append(copy.deepcopy(r))
        listas["agregados_claves"].append([*k, r.get("vrp_mw")])
    # sort estable y sólo por instante, como pipeline/store.py: los empates conservan el orden publicado
    salida.sort(key=lambda r: minuto(r.get("datetime_utc")))
    store = {k: v for k, v in publicado.items() if k != "records"}
    store["records"] = salida
    informe = {x: n[x] for x in ("en_ventana", "ya_con_metodo_nuevo", "reemplazados", "con_rapida_rescatada")}
    informe.update(listas, agregados=len(listas["agregados_claves"]),
                   dias_nuevos=sorted({c[0][:10] for c in listas["agregados_claves"]} - dias_antes),
                   rapidas_sin_pasada_publicada=[list(k) for k in sorted(rescate)],
                   quedan_con_metodo_anterior=sum(1 for r in salida if en(r) and not nuevo_metodo(r)),
                   records_antes=len(publicado["records"]), records_despues=len(salida))
    return store, informe


def restaurar(actual, previo, desde, hasta):
    """Repone la ventana desde la serie previa: sólo los records que puso este reproceso; los agregados se quitan. Lo que el
    NRT reescribió después no se toca, y se lista porque queda con el método nuevo."""
    if actual.get("volcano") != previo.get("volcano"):
        raise Rehusado(f"REHUSADO: la serie previa es de {previo.get('volcano')!r} y la actual de {actual.get('volcano')!r}")
    antes = _indice(previo["records"], "la serie previa")
    out, inf = [], {"repuestos": 0, "quitados": 0, "quitados_claves": [], "del_nrt_sin_tocar": []}
    for r in actual["records"]:
        if desde <= dia(r) <= hasta:
            k = clave(r)
            if (r.get("regimen") or {}).get("perfil") in PERFILES:
                v = antes.get(k)
                inf["repuestos" if v is not None else "quitados"] += 1
                if v is None:
                    inf["quitados_claves"].append([*k, r.get("vrp_mw")])
                    continue
                r = v
            elif k in antes and antes[k] != r:
                inf["del_nrt_sin_tocar"].append([*k, r.get("vrp_mw")])
        out.append(copy.deepcopy(r))
    return dict({k: v for k, v in actual.items() if k != "records"}, records=out), inf


def _gz(p: Path):
    return json.loads(gzip.decompress(p.read_bytes()))


def _escribir(datos: Path, stores: dict) -> None:
    """Mismo formato que pipeline/store.py (indent 2, ASCII), con fin de línea de Unix también en Windows: el diff es sólo del
    dato. Primero se escriben todos los temporales y después se cambian: un error a mitad no deja la serie con dos métodos."""
    tmps = []
    try:
        for v, store in stores.items():
            tmp = datos / f"{v}.json.tmp"
            tmps.append((tmp, datos / f"{v}.json"))
            tmp.write_bytes(json.dumps(store, indent=2).encode("ascii"))
        for tmp, ruta in tmps:
            os.replace(tmp, ruta)
    finally:
        for tmp, _ in tmps:
            tmp.unlink(missing_ok=True)


def _ventana(desde, hasta) -> None:
    try:
        bien = date.fromisoformat(desde).isoformat() == desde and date.fromisoformat(hasta).isoformat() == hasta and desde <= hasta
    except ValueError:
        bien = False
    if not bien:
        raise Rehusado(f"REHUSADO: ventana mal escrita: {desde!r} a {hasta!r} (AAAA-MM-DD)")


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datos", default=str(RAIZ / "data" / "mirova_equivalent"))
    ap.add_argument("--union")
    ap.add_argument("--desde", required=True)
    ap.add_argument("--hasta", required=True)
    ap.add_argument("--perfil", default=PERFIL, choices=PERFILES, help="con qué perfil se recalculó la unión")
    ap.add_argument("--volcanes", default=",".join(LOS_11))
    ap.add_argument("--codigo-sha", default="")
    ap.add_argument("--reglas-retiradas", default="", help="reglas corregidas que lo publicado todavía trae, separadas por coma (S255)")
    ap.add_argument("--max-sin-par", type=int, default=0, help="pasadas publicadas sin reproceso que se toleran, en total")
    ap.add_argument("--max-agregados", type=int, default=0)
    ap.add_argument("--sin-rapidas", action="store_true", help="la ventana no tiene rápidas de Aqua rescatadas")
    ap.add_argument("--max-quitados", type=int, default=0, help="vuelta atrás: pasadas agregadas que se pueden quitar")
    ap.add_argument("--restaurar-desde", help="carpeta con la serie previa: vuelta atrás de la ventana")
    ap.add_argument("--informe", required=True)
    ap.add_argument("--aplicar", action="store_true")
    a = ap.parse_args(argv)
    datos, vols = Path(a.datos), [v for v in a.volcanes.split(",") if v]
    inf = {"perfil": a.perfil, "desde": a.desde, "hasta": a.hasta, "aplicado": False, "volcanes": {}}
    nuevos, codigo = {}, 0
    shas = set(x for x in a.codigo_sha.split(",") if x)
    try:
        _ventana(a.desde, a.hasta)
        if not a.restaurar_desde:
            if not a.union or not a.codigo_sha:
                raise Rehusado("REHUSADO: faltan --union y --codigo-sha")
            u = Path(a.union)
            inf_u = json.loads((u / "informe_union.json").read_text(encoding="utf-8"))["volcanes"]
            if a.sin_rapidas == (u / "rapidas_aqua.json.gz").exists():
                raise Rehusado("REHUSADO: las rápidas de Aqua se entregan en la unión o se declara --sin-rapidas, una de las dos")
            rap = {} if a.sin_rapidas else _gz(u / "rapidas_aqua.json.gz")["volcanes"]
        for v in vols:
            publicado = json.loads((datos / f"{v}.json").read_text(encoding="utf-8"))
            if publicado.get("volcano") != v:
                raise Rehusado(f"REHUSADO: {v}.json es de {publicado.get('volcano')!r}")
            if a.restaurar_desde:
                previo = json.loads((Path(a.restaurar_desde) / f"{v}.json").read_text(encoding="utf-8"))
                nuevos[v], inf["volcanes"][v] = restaurar(publicado, previo, a.desde, a.hasta)
                continue
            union = _gz(u / f"{v}.json.gz")
            validar_union(union, inf_u.get(v) or {}, v, a.desde, a.hasta, shas, a.perfil)
            validar_rapidas(rap.get(v, []), v, shas, a.perfil)
            nuevos[v], inf["volcanes"][v] = reemplazar(publicado, union, rap.get(v, []), a.desde, a.hasta, a.perfil,
                                                       tuple(x for x in a.reglas_retiradas.split(",") if x))
            if not inf["volcanes"][v]["en_ventana"]:
                raise Rehusado(f"REHUSADO: {v} no tiene nada publicado en la ventana")
        if a.restaurar_desde:
            quita = sum(i["quitados"] for i in inf["volcanes"].values())
            if quita > a.max_quitados:
                raise Rehusado(f"REHUSADO: la vuelta atrás quitaría {quita} pasadas, tope {a.max_quitados}")
        else:
            tot = {x: sum(len(i[x]) for i in inf["volcanes"].values()) for x in ("sin_par", "agregados_claves")}
            if tot["sin_par"] > a.max_sin_par:
                raise Rehusado(f"REHUSADO: {tot['sin_par']} pasadas sin par, tope {a.max_sin_par}")
            if tot["agregados_claves"] > a.max_agregados:
                raise Rehusado(f"REHUSADO: {tot['agregados_claves']} pasadas agregadas, tope {a.max_agregados}")
        if a.aplicar:
            _escribir(datos, nuevos)
            inf["aplicado"] = True
    except Rehusado as e:
        print(e, "; no se escribe nada", file=sys.stderr)
        inf["rehusado"] = str(e)
        codigo = 2
    Path(a.informe).parent.mkdir(parents=True, exist_ok=True)
    Path(a.informe).write_text(json.dumps(inf, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    for v, i in inf["volcanes"].items():
        print(f"{v:20s}", {k: (len(x) if isinstance(x, list) else x) for k, x in i.items()})
    return codigo


if __name__ == "__main__":
    raise SystemExit(main())
