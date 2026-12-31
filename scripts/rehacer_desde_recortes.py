# ════════════════════════════════════════════════════════════════════
# FICHA SDA · rehacer_desde_recortes.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Medir de nuevo una parte de la historia con otras reglas del detector, sin bajar otra vez la imagen de NASA.
# Lógica        : Usa los recortes que dejó el reproceso (scripts/recortes_via.py). Cada volcan y dia lo procesa
#                 run_pipeline.process_date, la misma funcion de siempre; aqui solo se cambia de donde salen los archivos.
# Modelo/método : Orquestacion. No detecta ni mide nada. Sin aprendizaje automatico.
# Datos entrada : Artefacto recortes-* (zip o carpeta), entrega original del mismo trozo (compartido-*) y un perfil
#                 _s172_retro_*. SIN datos personales.
# Limitaciones  : El recorte esta en precision simple: la cifra vuelve a menos de 0,002 MW. No recupera lo que al original le
#                 falto: un dia incompleto alla sigue incompleto aca. Solo reprocesos: el NRT no lo usa.
# Refs/datos    : tests/test_rehacer_desde_recortes_s251.py. Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""S251: rehace los records de un trozo de la historia desde sus recortes guardados.

POR QUÉ. Cuando aparece otra regla de MIROVA hay que medir de nuevo miles de pasadas, y casi todo el tiempo se va en bajar
imágenes de NASA con el mismo permiso que usa el monitoreo en vivo. El detector sólo mira un cuadro de 50 km alrededor del
volcán, y ese pedazo ya quedó guardado.

CÓMO, sin copiar nada de la detección: corre run_pipeline.process_date, que elige pasadas, llama al procesador del sensor y
guarda el record. Se cambia sólo el borde. La búsqueda y bajada entrega los archivos del artefacto por su nombre (vacíos: el
procesador sólo usa el nombre) y los lectores devuelven los arreglos del recorte. MODIS necesita además saber en qué línea de la
imagen parte el recorte, para reconocer cada barrido de diez detectores.

QUÉ QUEDA ESCRITO. Lo mismo que entrega reproc-compartido.yml: SALIDA/<nombre del original>/ con un JSON por volcán y
resumen.json, para experiments/_s249_compartida/separar_trozos.py. Un día es `completo` sólo si lo fue en el original, si cada
record del original tiene su recorte, si ninguno falló y si todos salieron de la vía. POR QUÉ contra el original: una pasada cuyo
recorte no se guardó no deja rastro en el artefacto, y sin comparar parecería una noche con menos satélites.

--focos-aqua RAPIDA DEFINITIVA corrige la posición de Aqua con los focos de incendio (S251, scripts/posicion_aqua.py). Cada record de
Aqua dice en diag_codigo_mirova.posicion_aqua si se midió con la rápida reconstruida, con una aproximada
(corrimiento de más de 1,2 km, sin comprobar) o con la definitiva, y por qué.

--margen-cuadro GRADOS es un instrumento de medición: agranda el cuadro del recorte (D48) para comprobar que el borde está donde
dice la regla. Lo que sale NO es un reproceso: cambia el nombre de la carpeta, el perfil del resumen y de cada record, la marca de
la regla y el estado de los días («medicion»), así que ni el separador ni el reemplazo de la historia lo aceptan.

Uso: python scripts/rehacer_desde_recortes.py --profile _s172_retro_s251 --recortes recortes-1.zip \\
        --original <carpeta compartido-1-...> --salida DIR [--procesos 3] [--volcanes A,B] [--margen-cuadro 0.002]
Salida: 0 todo completo; 3 algún día incompleto; 1 error de programa; 2 mal uso.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
import numpy as np  # noqa: E402

from scripts.reproc_compartido import PREFIJO  # noqa: E402

PAT_ORIGINAL = re.compile(r"^compartido-\d+-\d{4}-\d\d-\d\d_\d{4}-\d\d-\d\d-intento-\d+$")   # el de separar_trozos.py
# Prefijo del archivo de radiancia -> plataforma, en el orden en que las recorre pipeline/fetch.py (dos pasadas del mismo minuto
# se guardan en ese orden).
PLATAFORMAS = {"MOD021KM": "MODIS_TERRA", "MYD021KM": "MODIS_AQUA", "VNP02IMG": "VIIRS_SNPP", "VJ102IMG": "VIIRS_NOAA20",
               "VJ202IMG": "VIIRS_NOAA21", "VNP02MOD": "VIIRS_SNPP_750", "VJ102MOD": "VIIRS_NOAA20_750", "VJ202MOD": "VIIRS_NOAA21_750"}
RECORTE = "recorte_cuadro_grilla"


class MalUso(Exception):
    pass


def plataforma(granulo: str) -> str:
    return PLATAFORMAS[granulo.split(".")[0].replace("_NRT", "")]


def dia_de(granulo: str) -> str:
    return datetime.strptime(granulo.split(".")[1], "A%Y%j").strftime("%Y-%m-%d")


def nombre_geo(granulo: str) -> str:
    """El archivo de posiciones de esa imagen: MOD021KM -> MOD03, VNP02IMG -> VNP03IMG. Conserva la fecha y la hora."""
    return granulo.replace("021KM", "03", 1) if "021KM" in granulo else granulo.replace("02", "03", 1)


class Artefacto:
    """Los recortes de un trozo, en zip o en carpeta: VOLCAN/FAMILIA__GRANULO.npz. Se leen de a uno, sin pasar por el disco."""

    def __init__(self, ruta):
        self.ruta = Path(ruta)
        self._zip = zipfile.ZipFile(self.ruta) if self.ruta.is_file() else None
        nombres = self._zip.namelist() if self._zip else [p.relative_to(self.ruta).as_posix() for p in self.ruta.rglob("*.npz")]
        self.de = defaultdict(dict)
        for n in nombres:
            if n.endswith(".npz"):
                volcan, archivo = n.split("/")[-2:]
                self.de[volcan][archivo[:-4].split("__", 1)[1]] = n

    def leer(self, volcan: str, granulo: str) -> dict:
        n = self.de[volcan].get(granulo)
        if n is None:
            raise FileNotFoundError(f"no está el recorte de {granulo}")
        with np.load(io.BytesIO(self._zip.read(n) if self._zip else (self.ruta / n).read_bytes())) as z:
            d = {k: z[k] for k in z.files}
        if d["lat"].shape != d["lon"].shape or d["lat"].ndim != 2:
            raise ValueError(f"recorte mal formado: {granulo}")
        return d

    def cerrar(self):
        if self._zip:
            self._zip.close()


def _doble(a):
    return a if a.dtype == bool else a.astype(np.float64)       # como lo entregan los lectores de la vía


class Borde:
    """Lo que se pone en el lugar de NASA y de los lectores mientras se rehace un volcán."""

    def __init__(self, artefacto: Artefacto, volcan: str, esperados: dict, aqua=None):
        self.art, self.volcan, self.esperados = artefacto, volcan, esperados
        self.aqua, self._marca, self.posiciones = aqua, None, {}       # posicion_aqua.PosicionAqua, o nada
        self._ultimo, self._geo, self._linea0 = (None, None), {}, 0

    def _recorte(self, granulo):
        if self._ultimo[0] != granulo:
            self._ultimo = (granulo, self.art.leer(self.volcan, granulo))
        return self._ultimo[1]

    def entregar(self, volcano, date, tmp_dir, **_k):
        """En vez de fetch.fetch_for_volcano: los archivos de ese día, vacíos. Van también los que el original midió y no tienen
        recorte: el lector los va a rechazar y el día queda incompleto por el mismo camino que un archivo dañado."""
        dia = date.strftime("%Y-%m-%d")
        nombres = {g for g in self.art.de[self.volcan] if dia_de(g) == dia} | self.esperados.get(dia, set())
        out = {}
        for plat in PLATAFORMAS.values():
            carpeta = Path(tmp_dir) / plat
            for g in sorted((g for g in nombres if plataforma(g) == plat), key=lambda g: g.split(".")[1:]):
                carpeta.mkdir(parents=True, exist_ok=True)
                self._geo[nombre_geo(g)] = g
                for n in (g, nombre_geo(g)):
                    (carpeta / n).touch()
                    out.setdefault(plat, []).append(carpeta / n)
        return out

    def radiancia(self, ruta, *_a, **_k):
        return {k[4:]: _doble(v) for k, v in self._recorte(Path(ruta).name).items() if k.startswith("rad_")}

    def posicion(self, ruta):
        granulo = self._geo[Path(ruta).name]
        d = self._recorte(granulo)
        self._linea0 = int(d["linea0"])
        la, lo = _doble(d["lat"]), _doble(d["lon"])
        if self.aqua:
            la, lo, self._marca = self.aqua.corregir(self.volcan, granulo, {**d, "lat": la, "lon": lo})
            if self._marca:
                self.posiciones[granulo] = self._marca["origen"]
        return la, lo, {k[4:]: _doble(v) for k, v in d.items() if k.startswith("ang_")}

    @contextlib.contextmanager
    def puesto(self, rp, MV, margen, perfil_medicion):
        """Pone el borde y lo saca al salir. Con margen agranda el cuadro y rotula cada record como medición."""
        calcular, cuadro = MV.calcular_vrp_granulo, MV.cuadro_grilla

        def con_linea(*a, **k):
            r = calcular(*a, **({**k, "linea0": self._linea0} if k.get("familia") == "MODIS" else k))
            if self._marca and r is not None:
                r["diag_codigo_mirova"]["posicion_aqua"] = dict(self._marca)
            if margen and r is not None:
                d = r["diag_codigo_mirova"]
                d["reglas_mirova"] = [f"{x}_margen_{margen:g}" if x == RECORTE else x for x in d["reglas_mirova"]]
            return r

        def agrandado(g):
            a0, a1, o0, o1 = cuadro(g)
            return a0 - margen, a1 + margen, o0 - margen, o1 + margen

        def sin_record(volcano, date, platform, l1b, n_antes, _geo):
            """La de run_pipeline relee el archivo de posiciones, que aquí está vacío, y puede pedirle a NASA el vecino."""
            if len(rp.fetch.incidencias_de_cobertura()) == n_antes:
                rp.fetch.registrar_incidencia("sin_record", volcano["name"], date.strftime("%Y-%m-%d"), platform,
                                              f"{l1b.name}: el procesador no devolvió record", pasada=rp._minuto_de_archivo(l1b))
        marca = rp.store._marca_regimen
        cambios = [(rp.fetch, "fetch_for_volcano", self.entregar), (rp, "_sin_record", sin_record), (MV, "calcular_vrp_granulo", con_linea),
                   (MV, "leer_radiancia_l1b", self.radiancia), (MV, "leer_radiancia_modis", self.radiancia),
                   (MV, "leer_geo_l1b", self.posicion), (MV, "leer_geo_mxd03", self.posicion)]
        if margen:
            cambios += [(MV, "cuadro_grilla", agrandado), (rp.store, "_marca_regimen", lambda: {**marca(), "perfil": perfil_medicion})]
        previos = [(m, n, getattr(m, n)) for m, n, _ in cambios]
        for m, n, f in cambios:
            setattr(m, n, f)
        try:
            yield
        finally:
            for m, n, f in previos:
                setattr(m, n, f)


def perfil_de(perfil: str, margen: float | None) -> str:
    return f"medicion_margen_{margen:g}_de_{perfil}" if margen else perfil


def rehacer_volcan(nombre, perfil, recortes, original, dias, destino, registro, margen=None, minimo=1.0,
                   focos_aqua=None) -> tuple[str, dict, dict]:
    """(volcán, {día: {estado, motivos}}, cuentas). `dias`: los del resumen original. Corre en su propio proceso si hay varios."""
    os.environ["VRP_PROFILE"] = perfil                       # pipeline/profile.py lo lee al importarse
    import pipeline.mirova_v750_codigo as MV
    from scripts import reproc_compartido as RC, run_pipeline as rp
    if rp.vrp_profile.PROFILE_NAME != perfil:
        raise MalUso(f"el perfil cargado es {rp.vrp_profile.PROFILE_NAME}, no {perfil}")
    volcan, = [v for v in rp.load_volcanoes() if v["name"] == nombre]
    fetch, store, t0 = rp.fetch, rp.store, time.monotonic()
    ruta = Path(original) / f"{nombre}.json"
    previos = json.loads(ruta.read_text(encoding="utf-8"))["records"] if ruta.exists() else []
    esperados = defaultdict(set)
    for r in previos:
        esperados[r["datetime_utc"][:10]].add(r["granule"])

    def se_procesa(r):
        """Una pasada diurna que este perfil no mira no es una que falte."""
        return not rp.diurno.aplica_filtro_nocturno(True, r["sensor"]) or rp.is_nighttime(
            volcan["lat"], volcan["lon"], datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M"))
    estado, art = {}, Artefacto(recortes)
    aqua = None
    if focos_aqua:
        from scripts.posicion_aqua import PosicionAqua
        aqua = PosicionAqua(*focos_aqua)
    borde, sello = Borde(art, nombre, esperados, aqua), "medicion" if margen else "completo"
    previa = store.DATA_DIR, rp.TMP_DIR
    Path(registro).mkdir(parents=True, exist_ok=True)
    fetch.limpiar_fallas()
    try:
        with tempfile.TemporaryDirectory(prefix="rehacer_") as tmp, open(Path(registro) / f"{nombre}.txt", "w", encoding="utf-8") as log, \
                contextlib.redirect_stdout(log), borde.puesto(rp, MV, margen, perfil_de(perfil, margen)):
            store.DATA_DIR, rp.TMP_DIR = Path(destino), Path(tmp)
            for dia, antes in sorted(dias.items()):
                if antes["estado"] == "sin_intentar":
                    estado[dia] = antes
                    continue
                nf, ni, motivos = len(fetch._FALLAS), len(fetch._INCIDENCIAS), []
                try:
                    rp.process_date(volcan, datetime.strptime(dia, "%Y-%m-%d"), nighttime_only=True, overwrite=True)
                except Exception as e:  # noqa: BLE001
                    motivos.append(f"{type(e).__name__}: {str(e)[:150]}")
                motivos += RC._motivos(fetch._FALLAS[nf:], fetch._INCIDENCIAS[ni:])
                del_dia = [r for r in store.get_records(nombre) if r["datetime_utc"][:10] == dia]
                claves = {(r["datetime_utc"], r["sensor"]) for r in del_dia}
                faltan = [f"{r['sensor']} {r['datetime_utc']}" for r in previos if r["datetime_utc"][:10] == dia
                          and (r["datetime_utc"], r["sensor"]) not in claves and se_procesa(r)]
                if faltan and not motivos:
                    motivos.append(f"el original tiene pasadas que aquí no salieron: {', '.join(faltan)[:200]}")
                if not motivos and not del_dia:
                    motivos.append("ningún record en todo el día")
                motivos += RC._via(del_dia, minimo) if del_dia else []
                if antes["estado"] != "completo":
                    motivos = [f"original {antes['estado']}: {m}" for m in antes["motivos"] or ["sin motivo escrito"]] + motivos
                estado[dia] = {"estado": "incompleto" if motivos else sello, "motivos": motivos}
    finally:
        store.DATA_DIR, rp.TMP_DIR = previa
        art.cerrar()
    cuentas = {"recortes": len(art.de[nombre]), "segundos": round(time.monotonic() - t0, 1)}
    if aqua:
        cuentas["posicion_aqua"] = dict(Counter(borde.posiciones.values()))
    return nombre, estado, cuentas


def arbol_limpio() -> bool:
    """¿El código que mide es el del commit que va a quedar escrito en cada record?"""
    r = subprocess.run(["git", "status", "--porcelain", "--", "pipeline", "scripts", "volcanoes.yaml"], cwd=RAIZ, capture_output=True, text=True)
    return r.returncode == 0 and not r.stdout.strip()


def rehacer(perfil, recortes, original, salida, volcanes=None, procesos=1, margen=None, minimo=1.0, focos_aqua=None) -> int:
    original, salida, recortes = Path(original), Path(salida), Path(recortes)
    if not PAT_ORIGINAL.match(original.name):
        raise MalUso(f"{original.name!r} no es una entrega de reproc-compartido.yml (compartido-N-DESDE_HASTA-intento-K)")
    if not recortes.exists():
        raise MalUso(f"no existe {recortes}")
    res = json.loads((original / "resumen.json").read_text(encoding="utf-8"))
    pedidos = volcanes or list(res["volcanes"])
    if [v for v in pedidos if v not in res["volcanes"]]:
        raise MalUso(f"el original no tiene {[v for v in pedidos if v not in res['volcanes']]}")
    # POR QUÉ: qué pasadas tenía cada día sale del JSON del original. Sin él, una que perdió su recorte no se echa de menos y el día
    # quedaría completo con una alerta menos.
    sin_json = [v for v in pedidos if any(d["estado"] == "completo" for d in res["volcanes"][v].values()) and not (original / f"{v}.json").exists()]
    if sin_json:
        raise MalUso(f"el resumen del original da días completos de {sin_json} y falta su archivo: no hay con qué saber qué pasadas tenía")
    nombre = original.name if margen is None else f"medicion-margen-{margen:g}-{original.name.removeprefix('compartido-')}"
    sellos = None
    if focos_aqua:
        faltan = [str(p) for p in focos_aqua if not Path(p).is_file()]
        if faltan:
            raise MalUso(f"no existe {', '.join(faltan)}")
        sellos = {k: hashlib.sha256(Path(p).read_bytes()).hexdigest() for k, p in zip(("rapida", "definitiva"), focos_aqua)}
    destino, registro = salida / nombre, salida / f"registro-{nombre}"
    if destino.exists():       # mezclaría dos corridas en un archivo
        raise MalUso(f"ya existe {destino}")
    destino.mkdir(parents=True)
    estado = {v: ({d: {"estado": "sin_intentar", "motivos": []} for d in ds}) for v, ds in res["volcanes"].items()}
    cuentas, t0, terminado, error = {}, time.monotonic(), False, False

    def escribir():
        nuevo = destino / "resumen.json.tmp"
        doc = {"perfil": perfil_de(perfil, margen), "terminado": terminado, "volcanes": estado,
               "imagenes": {"bajadas": 0, "usos": sum(c["recortes"] for c in cuentas.values()), "repetidas": [], "max_mb": 0},
               "desde_recortes": {"recortes": recortes.name, "original": original.name, "perfil_original": res["perfil"],
                                  "volcanes": cuentas, "segundos": round(time.monotonic() - t0, 1), "procesos": procesos}}
        if sellos:
            doc["desde_recortes"]["posicion_aqua"] = {
                "sha256": sellos, "pasadas": dict(sum((Counter(c.get("posicion_aqua", {})) for c in cuentas.values()), Counter()))}
        if margen is not None:
            doc["medicion"] = {"margen_cuadro_grados": margen, "aviso": "instrumento de medición: NO es un reproceso y no se aplica"}
        nuevo.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(nuevo, destino / "resumen.json")

    def tareas():
        for v in pedidos:
            yield v, perfil, str(recortes), str(original), res["volcanes"][v], str(destino), str(registro), margen, minimo, focos_aqua

    def anotar(v, hacer):
        nonlocal error
        try:
            _, estado[v], cuentas[v] = hacer()
        except MalUso:
            raise
        except Exception as e:  # noqa: BLE001
            error = True
            print(f"::error::{v}: {type(e).__name__}: {str(e)[:200]}")
            estado[v] = {d: {"estado": "incompleto", "motivos": [f"{type(e).__name__}: {str(e)[:150]}"]} for d in estado[v]}
        escribir()
        print(f"{v}: {cuentas.get(v)}")

    escribir()
    if procesos > 1:
        with ProcessPoolExecutor(max_workers=procesos) as ex:
            for v, f in [(t[0], ex.submit(rehacer_volcan, *t)) for t in tareas()]:
                anotar(v, f.result)
    else:
        for t in tareas():
            anotar(t[0], lambda t=t: rehacer_volcan(*t))
    terminado = True
    escribir()
    bien = "medicion" if margen is not None else "completo"
    malos = {f"{v} {d}": x for v in pedidos for d, x in estado[v].items() if x["estado"] != bien}
    for k, x in malos.items():
        print(f"  {x['estado']}: {k} | {'; '.join(x['motivos'])[:200]}")
    total = sum(len(estado[v]) for v in pedidos)
    print(f"Volcán-día {bien}: {total - len(malos)} de {total} | {time.monotonic() - t0:.0f} s con {procesos} proceso(s) | {destino}")
    return 1 if error else 3 if malos else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", required=True, help=f"sólo {PREFIJO}*: nunca la serie que se publica")
    ap.add_argument("--recortes", required=True, help="artefacto recortes-* del trozo: zip o carpeta")
    ap.add_argument("--original", required=True, help="carpeta compartido-* del mismo trozo, con su resumen.json")
    ap.add_argument("--salida", required=True, help="se crea dentro una carpeta con el nombre del original")
    ap.add_argument("--volcanes", default="", help="sólo estos, separados por coma")
    ap.add_argument("--procesos", type=int, default=1, help="en paralelo, por volcán")
    ap.add_argument("--minimo", type=float, default=1.0, help="C-vía mínima por volcán, día y sensor")
    ap.add_argument("--margen-cuadro", type=float, default=None, help="grados que se agranda el cuadro. MEDICIÓN: no sirve para aplicar")
    ap.add_argument("--focos-aqua", nargs=2, metavar=("RAPIDA", "DEFINITIVA"), default=None,
                    help="tablas de focos para rehacer la posición rápida de Aqua (scripts/posicion_aqua.py). Sin esto, la definitiva")
    a = ap.parse_args(argv)
    if not a.profile.startswith(PREFIJO):
        ap.error(f"el perfil {a.profile!r} no empieza por {PREFIJO!r}")
    if a.procesos < 1:
        ap.error("--procesos parte en 1")
    os.environ["VRP_PROFILE"] = a.profile
    from pipeline import profile
    if profile.PROFILE_NAME != a.profile:
        ap.error(f"el perfil cargado es {profile.PROFILE_NAME}")
    if not (profile.ENABLE_V750_CODIGO_MIROVA and profile.ENABLE_V375_CODIGO_MIROVA and profile.ENABLE_MODIS_CODIGO_MIROVA):
        ap.error(f"{a.profile} no mide los tres sensores con la vía: el recorte sólo trae lo que usa la vía")
    if a.margen_cuadro is not None and not (np.isfinite(a.margen_cuadro) and a.margen_cuadro != 0 and
                                             (profile.ENABLE_MODIS_RECORTE_CUADRO or profile.ENABLE_V375_RECORTE_CUADRO or profile.ENABLE_V750_RECORTE_CUADRO)):
        ap.error("--margen-cuadro pide un número distinto de cero y un perfil con el recorte al cuadro encendido")
    os.environ.setdefault("OMP_NUM_THREADS", "1")       # los procesos hijos: el paralelo es por volcán
    if not arbol_limpio():
        ap.error("hay cambios sin commit en pipeline, scripts o volcanoes.yaml: cada record diría un commit que no es el que lo midió")
    try:
        return rehacer(a.profile, a.recortes, a.original, a.salida, [v.strip() for v in a.volcanes.split(",") if v.strip()] or None,
                       a.procesos, a.margen_cuadro, a.minimo, a.focos_aqua)
    except MalUso as e:
        ap.error(str(e))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.exit(main())
