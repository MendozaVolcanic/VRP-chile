# ════════════════════════════════════════════════════════════════════
# FICHA SDA · reproc_compartido.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Rehacer la historia bajando cada imagen de NASA una sola vez y usandola en todos los volcanes que cubre.
# Lógica        : Dia por fuera, volcan por dentro. Cada volcan y dia lo procesa run_pipeline.process_date, la misma
#                 funcion de siempre; aqui solo se guarda la imagen bajada para el volcan siguiente, se borra cuando nadie
#                 mas la necesita y se escribe que dias de que volcanes quedaron completos.
# Modelo/método : Orquestacion. No detecta ni mide nada. Sin aprendizaje automatico.
# Datos entrada : volcanoes.yaml, perfil _s172_retro_*, granulos L1B de NASA. SIN datos personales.
# Limitaciones  : Un archivo danado en NASA deja incompleto ese dia en todos los volcanes que cubre. Solo reprocesos: el NRT
#                 no lo usa.
# Refs/datos    : tests/test_reproc_compartido_s249.py. Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""S249: reproceso de la historia con las imágenes compartidas entre volcanes.

POR QUÉ. Una pasada de satélite ve de una vez cientos de kilómetros de cordillera: una misma imagen cubre en promedio 4,9 de
los 11 volcanes principales y 14,1 de los otros 42 (tasks/S248_PLAN_HISTORIA.md, sección 4). El reproceso trabaja de a un
volcán, así que la baja de nuevo para cada uno, y bajar es cerca del 60 % del tiempo.

CÓMO, sin copiar nada de la detección ni de la búsqueda:
  1. Se fijan los días y los volcanes, de norte a sur.
  2. Antes de cada día se ensaya la búsqueda de cada volcán con la bajada anulada: dice qué volcanes van a pedir cada imagen.
  3. Se llama a run_pipeline.process_date por volcán. Lo único cambiado es el borde con NASA: si la imagen ya está en disco,
     se entrega esa. Los reintentos, las fallas y la cobertura los sigue llevando pipeline/fetch.py.
  4. La radiancia (cerca de 9 de cada 10 MB) se borra al terminar el último volcán que la usa; la posición, al fin del día,
     porque scripts/geo_vecina.py puede volver a pedirla.

QUÉ QUEDA ESCRITO. `resumen.json` parte con todos los volcán-día en `sin_intentar` y cada uno pasa a `completo` sólo si no
tuvo ninguna falla y sus records son de la vía. Todo se comprueba ANTES de escribirlo: si el runner corta el trabajo, lo
último escrito es lo que se sube y se une. POR QUÉ por día y no por trabajo: con la imagen compartida un archivo malo toca a muchos volcanes, y
botar el trabajo entero perdería cientos de noches buenas; aceptarlo entero publicaría una noche sin mirar como 0 MW. El
unidor (experiments/_s249_compartida/separar_trozos.py) toma sólo los días completos y lista los demás.

Salida: 0 todo completo; 3 algún día incompleto o sin intentar; 1 error de programa o permiso de NASA rechazado; 2 mal uso.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
for _p in (RAIZ, RAIZ / "experiments" / "_s172_retro_paquete"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
_reloj = time.monotonic
PREFIJO = "_s172_retro_"


def _nombre(g) -> str:
    return g.data_links()[0].split("/")[-1]


def _es_posicion(nombre: str) -> bool:
    """MOD03, MYD03, VNP03IMG, VJ103MOD...: el archivo de posiciones, no el de radiancia."""
    return "03" in nombre.split(".")[0][3:]


class Compartidas:
    """Las imágenes en disco y el borde con NASA. Se pone en el lugar de `fetch.earthaccess`: todo lo que no es bajar pasa
    directo al original."""

    def __init__(self, fetch, carpeta: Path):
        self.fetch, self.carpeta = fetch, Path(carpeta)
        self._ea, self._bajar, self._buscar = fetch.earthaccess, fetch.download_granules, fetch.search_granules
        self.bajadas, self.usos, self.max_mb = Counter(), 0, 0
        self.nuevo_dia()

    def nuevo_dia(self) -> None:
        for p in self.carpeta.glob("*") if self.carpeta.exists() else ():
            if p.is_file():
                self._borrar(p)
        self.pendientes, self._malas, self._busquedas = defaultdict(set), {}, {}

    def __getattr__(self, nombre):
        return getattr(self._ea, nombre)

    # ── lo que reemplaza ──
    def download(self, granulos, local_path=None, **k):
        """`local_path` se ignora: todo va a la carpeta común. Lo que falte se pide junto, como lo pide fetch."""
        self.carpeta.mkdir(parents=True, exist_ok=True)
        faltan = [g for g in granulos if not (self.carpeta / _nombre(g)).exists()]
        if faltan:
            try:
                self._ea.download(faltan, local_path=str(self.carpeta), **k)
            finally:
                self.bajadas.update(n for n in map(_nombre, faltan) if (self.carpeta / n).exists())
                self._medir()
        rutas = [self.carpeta / _nombre(g) for g in granulos]
        return [p for p in rutas if p.exists()]

    @staticmethod
    def _borrar(p: Path) -> None:
        """Borrar es sólo por disco: si un lector que falló dejó tomado el archivo, se avisa y el trabajo sigue."""
        try:
            p.unlink(missing_ok=True)
        except OSError as e:
            print(f"  AVISO: no se pudo borrar {p.name}: {type(e).__name__}")

    def _medir(self) -> None:
        """Sólo informa el disco usado: corre también cuando la bajada falló y no puede cambiar ese error por uno propio (un
        temporal que desaparece mientras se mide)."""
        with contextlib.suppress(OSError):
            self.max_mb = max(self.max_mb, sum(p.stat().st_size for p in self.carpeta.iterdir() if p.is_file()) // 10**6)

    def bajar_par(self, granulos, destino):
        """POR QUÉ se recuerda la que falló: fetch ya gastó sus 4 intentos (casi 2 minutos). Repetirlos por cada volcán que
        la imagen cubre no la arregla y sí agota el tiempo del trabajo. Cada volcán anota igual su propia falla."""
        clave = tuple(map(_nombre, granulos))
        if clave in self._malas:
            raise self._malas[clave]
        try:
            rutas = self._bajar(granulos, destino)
        except self.fetch.EarthdataCredentialError:
            raise
        except Exception as e:
            self._malas[clave] = e
            raise
        self.usos += len(rutas)
        return rutas

    def buscar(self, producto, lat, lon, radio, fecha):
        """El ensayo y la corrida ven la misma lista. Una búsqueda que falló no se guarda: la corrida la vuelve a hacer."""
        clave = (producto, lat, lon, radio, fecha)
        if clave not in self._busquedas:
            n = len(self.fetch._FALLAS)
            lista = self._buscar(producto, lat, lon, radio, fecha)
            if len(self.fetch._FALLAS) > n:
                return lista
            self._busquedas[clave] = lista
        return list(self._busquedas[clave])

    @contextlib.contextmanager
    def puestas(self):
        f = self.fetch
        f.earthaccess, f.download_granules, f.search_granules = self, self.bajar_par, self.buscar
        try:
            yield self
        finally:
            f.earthaccess, f.download_granules, f.search_granules = self._ea, self._bajar, self._buscar

    # ── cuándo se borra ──
    def ensayar(self, volcan: dict, fecha: datetime, nocturno: bool) -> None:
        """Anota qué imágenes va a pedir este volcán. No deja rastro en la cobertura. Si algo falla aquí se ignora: la
        corrida de verdad lo va a encontrar y anotar, y a lo más una imagen se borra al fin del día y no antes."""
        f = self.fetch
        listas = (f._FALLAS, f._INCIDENCIAS, f._BUSQUEDAS)
        largos, plataformas = [len(x) for x in listas], copy.deepcopy(f._PLATAFORMAS)
        buena, hosts, entrar = f._DESCARGA_BUENA, set(f._HOSTS_DESCARGA_BUENA), f.auth

        def anotar(granulos, _destino):
            for n in map(_nombre, granulos):
                self.pendientes[n].add(volcan["name"])
            return []
        f.download_granules, f.auth = anotar, lambda: None
        try:
            f.fetch_for_volcano(volcan, fecha, self.carpeta, nighttime_only=nocturno)
        except Exception as e:
            print(f"  [ensayo] {volcan['name']}: {type(e).__name__}; se resuelve en la corrida")
        finally:
            f.download_granules, f.auth = self.bajar_par, entrar
            for x, n in zip(listas, largos):
                del x[n:]
            f._PLATAFORMAS.clear()
            f._PLATAFORMAS.update(plataformas)
            f._DESCARGA_BUENA = buena
            f._HOSTS_DESCARGA_BUENA.clear()
            f._HOSTS_DESCARGA_BUENA.update(hosts)

    def termino(self, volcan: str) -> None:
        for n, quienes in self.pendientes.items():
            quienes.discard(volcan)
            if not quienes and not _es_posicion(n):
                self._borrar(self.carpeta / n)

    def cuenta(self) -> dict:
        return {"bajadas": sum(self.bajadas.values()), "usos": self.usos,
                "repetidas": sorted(n for n, k in self.bajadas.items() if k > 1), "max_mb": int(self.max_mb)}


class EstadoPorVolcan:
    """fetch guarda para el proceso dos cosas que son de cada volcán: si su búsqueda por ventana se apagó y cuánto plazo de
    CMR gastó. Hoy hay un proceso por volcán; aquí se cambian al pasar de uno a otro, para que la mala racha de uno no la
    paguen los demás. Con tres ventanas apagadas el caído es el catálogo: ahí queda apagada para todos."""
    TOPE = 3

    def __init__(self, fetch):
        self.fetch, self.apagada, self.gastado = fetch, set(), {}

    @contextlib.contextmanager
    def de(self, volcan: str):
        f = self.fetch
        f._VENTANA_APAGADA = volcan in self.apagada or len(self.apagada) >= self.TOPE
        f.reiniciar_plazo_cmr()
        f._CMR_GASTADO.update(self.gastado.get(volcan, {}))
        antes = f._VENTANA_APAGADA
        try:
            yield
        finally:
            self.gastado[volcan] = dict(f._CMR_GASTADO)
            if f._VENTANA_APAGADA and not antes:
                self.apagada.add(volcan)


def _motivos(fallas, incidencias) -> list[str]:
    """Lo que hoy hace salir en rojo a run_pipeline.py --estricto-cobertura, de lo anotado mientras corría este volcán y
    día (todo, aunque viniera sin rótulo: ante la duda, incompleto)."""
    out = [f"{f['etapa']} {f['plataforma']} {f.get('pasada') or ''}: {f['motivo']}" for f in fallas]
    return out + [f"{i['tipo']} {i['plataforma'] or ''} {i.get('pasada') or ''}: {i['motivo']}" for i in incidencias
                  if i["cuenta_estricto"]]


def _sumar_plataformas(acumulado: dict, antes: dict, ahora: dict) -> None:
    """Lo que este volcán y día agregó al conteo por plataforma, para que su cobertura sea la de una corrida propia."""
    for p, c in ahora.items():
        previo = antes.get(p, {})
        a = acumulado.setdefault(p, {"con_granulos": 0, "sin_granulos": 0, "retirada": 0, "cese_desde": None})
        for k in ("con_granulos", "sin_granulos", "retirada"):
            a[k] += c[k] - previo.get(k, 0)
        if c["retirada"] > previo.get("retirada", 0):
            a["cese_desde"] = c["cese_desde"]


def _sin_ceros(plataformas: dict) -> dict:
    return {p: c for p, c in plataformas.items() if c["con_granulos"] or c["sin_granulos"] or c["retirada"]}


def _via(records: list, minimo: float) -> list[str]:
    """C-vía de un volcán y un día. POR QUÉ no por trabajo: con 42 volcanes juntos, uno entero medido con el detector
    antiguo quedaría bajo el 10 % que se tolera en 2025. POR QUÉ no al final: un trabajo cortado antes dejaría días dados
    por completos sin haberlo comprobado."""
    import controles_via as CV
    c = Counter((CV.sensor(r.get("sensor")), str(r.get("via_codigo_mirova"))) for r in records if CV.sensor(r.get("sensor")))
    codigo, lineas = CV.revisar(c, "via", minimo)
    return [f"C-vía: {x}" for x in lineas if x.startswith("::error::")] if codigo else []


def correr(nombres, dias, resumen, cobertura_dir, minimo: float = 1.0, minutos_max: float | None = None,
           nocturno: bool = True, recortes_dir: str | None = None) -> int:
    from scripts import run_pipeline as rp
    fetch, store = rp.fetch, rp.store
    todos = {v["name"]: v for v in rp.load_volcanoes()}
    if [n for n in nombres if n not in todos]:
        raise ValueError(f"volcanes desconocidos: {[n for n in nombres if n not in todos]}")
    ya = [n for n in nombres if (store.DATA_DIR / f"{n}.json").exists()]
    if ya:   # mezclaría dos corridas en un archivo y un día fallido pasaría por medido
        raise ValueError(f"ya hay archivo de salida de {ya} en {store.DATA_DIR}")
    volcanes = sorted((todos[n] for n in nombres), key=lambda v: -v["lat"])
    textos = [d.strftime("%Y-%m-%d") for d in dias]
    estado = {v["name"]: {d: {"estado": "sin_intentar", "motivos": []} for d in textos} for v in volcanes}
    plataformas: dict = {v["name"]: {} for v in volcanes}
    t0, hubo_error, terminado, por_volcan = _reloj(), False, False, EstadoPorVolcan(fetch)

    fetch.limpiar_fallas()
    fetch.reiniciar_ventana()
    fetch.configurar_ventana(dias)
    fetch.configurar_pasadas_existentes(None)
    fetch.configurar_pasadas_objetivo(None)
    fetch.configurar_archivos_vistos(None)
    imagenes = Compartidas(fetch, rp.TMP_DIR / "_compartidas")

    def escribir():
        ruta = Path(resumen)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        # Se escribe aparte y se cambia de una vez: con el disco lleno queda el resumen anterior, no uno vacío.
        nuevo = ruta.with_name(ruta.name + ".tmp")
        nuevo.write_text(json.dumps({"perfil": rp.vrp_profile.PROFILE_NAME, "terminado": terminado, "volcanes": estado,
                                    "imagenes": imagenes.cuenta()}, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(nuevo, ruta)

    def un_dia(fecha, dia) -> bool:
        """False si hay que detener el trabajo."""
        nonlocal hubo_error
        imagenes.nuevo_dia()
        fetch.reset_transient_breakers()
        for v in volcanes:
            with por_volcan.de(v["name"]):
                imagenes.ensayar(v, fecha, nocturno)
        # POR QUÉ una vez por día y no por volcán: con el servidor de NASA caído, cada volcán volvería a esperar 3 minutos.
        fetch.reset_transient_breakers()
        for v in volcanes:
            nombre = v["name"]
            if minutos_max and _reloj() - t0 > minutos_max * 60:
                print(f"::warning::tiempo agotado antes de {nombre} {dia}: lo que falta queda sin intentar")
                return False
            antes, error, seguir = copy.deepcopy(fetch._PLATAFORMAS), [], True
            nf, ni = len(fetch._FALLAS), len(fetch._INCIDENCIAS)
            with por_volcan.de(nombre):
                try:
                    rp.process_date(v, fecha, nighttime_only=nocturno, overwrite=True)
                    rp._anotar_no_procesa(v, fecha, nocturno)
                except fetch.EarthdataCredentialError as e:
                    print(f"::error::NASA rechazó el permiso en {nombre} {dia}: {str(e)[:200]}")
                    error, hubo_error, seguir = [f"permiso de NASA rechazado: {str(e)[:150]}"], True, False
                except Exception as e:
                    print(f"::error::{nombre} {dia}: {type(e).__name__}: {str(e)[:200]}")
                    error, hubo_error = [f"{type(e).__name__}: {str(e)[:150]}"], True
            _sumar_plataformas(plataformas[nombre], antes, fetch._PLATAFORMAS)
            motivos = error + _motivos(fetch._FALLAS[nf:], fetch._INCIDENCIAS[ni:])
            del_dia = [r for r in store.get_records(nombre) if r["datetime_utc"][:10] == dia]
            # Cada noche pasan varios satélites sobre cada volcán: un día sin un solo record es un catálogo vacío o una
            # falla que nadie anotó, no una noche tranquila.
            if not motivos and not del_dia:
                motivos = ["ningún record en todo el día"]
            motivos += _via(del_dia, minimo) if del_dia else []
            estado[nombre][dia] = {"estado": "incompleto" if motivos else "completo", "motivos": motivos}
            imagenes.termino(nombre)
            escribir()
            if not seguir:
                return False
        return True

    escribir()
    fetch.auth()   # si no se puede entrar, se sabe ahora y no después de esperarlo por cada volcán
    from scripts.recortes_via import guardando
    # S250: lo que recibe el detector queda guardado, para medir de nuevo sin bajar la imagen; no cambia la medición
    with imagenes.puestas(), (guardando(recortes_dir) if recortes_dir else contextlib.nullcontext()) as recortes:
        terminado = all(un_dia(f, d) for f, d in zip(dias, textos))
        imagenes.nuevo_dia()

    codigo = 0
    for v in volcanes:
        n = v["name"]
        suyas = [[x for x in lista if x["volcan"] == n] for lista in
                 (fetch.fallas_de_cobertura(), fetch.incidencias_de_cobertura(), rp._busquedas_de_la_corrida())]
        print(f"\n=== {n} ===")
        codigo = max(codigo, rp.informar_cobertura(suyas[0], ruta_json=str(Path(cobertura_dir) / f"cobertura_{n}.json"),
                                                   estricto=True, plataformas=_sin_ceros(plataformas[n]),
                                                   incidencias=suyas[1], busquedas=suyas[2]))
    escribir()
    malos = {f"{n} {d}": x for n, ds in estado.items() for d, x in ds.items() if x["estado"] != "completo"}
    for k, x in malos.items():
        print(f"  {x['estado']}: {k} | {'; '.join(x['motivos'])[:160]}")
    if recortes_dir:
        print(f"\nRecortes: {dict(recortes)}")
    print(f"\nImágenes: {imagenes.cuenta()}\nVolcán-día completos: {len(estado) * len(dias) - len(malos)} de "
          f"{len(estado) * len(dias)}")
    if malos:
        print(f"::warning::{len(malos)} volcán-día sin completar; están en {Path(resumen).name}")
    return 1 if hubo_error else 3 if malos or codigo else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", required=True, help=f"sólo {PREFIJO}*: nunca la serie que se publica")
    ap.add_argument("--volcanes", required=True, help="separados por coma")
    ap.add_argument("--tramos", required=True, help="AAAA-MM-DD:AAAA-MM-DD separados por espacio")
    ap.add_argument("--resumen", required=True)
    ap.add_argument("--cobertura-dir", required=True)
    ap.add_argument("--minimo", type=float, default=1.0, help="C-vía mínima por volcán, día y sensor")
    ap.add_argument("--minutos-max", type=float, default=None, help="se detiene solo y deja escrito lo que faltó")
    ap.add_argument("--recortes-dir", default=None, help="deja aquí el recorte de cada pasada, para medir de nuevo sin NASA")
    a = ap.parse_args(argv)
    if not a.profile.startswith(PREFIJO):
        ap.error(f"el perfil {a.profile!r} no empieza por {PREFIJO!r}")
    os.environ["VRP_PROFILE"] = a.profile        # pipeline/profile.py lo lee al importarse, dentro de correr()
    from pipeline import profile
    if profile.PROFILE_NAME != a.profile or profile.DATA_SUBDIR != a.profile:
        ap.error(f"el perfil cargado es {profile.PROFILE_NAME} y escribe en {profile.DATA_SUBDIR}")
    from scripts.run_pipeline import date_range
    dias = sorted({d for t in a.tramos.split() for d in
                   date_range(*(datetime.strptime(x, "%Y-%m-%d") for x in t.split(":")))})
    volcanes = [v.strip() for v in a.volcanes.split(",") if v.strip()]
    try:
        return correr(volcanes, dias, a.resumen, a.cobertura_dir, minimo=a.minimo, minutos_max=a.minutos_max,
                      recortes_dir=a.recortes_dir)
    except ValueError as e:
        ap.error(str(e))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.exit(main())
