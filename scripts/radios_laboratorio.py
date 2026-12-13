# -*- coding: utf-8 -*-
"""S220: radio del edificio volcánico (flanco) por volcán, entre la pestaña Laboratorio y config/areas_laboratorio.yaml.

POR QUÉ. El laboratorio por áreas parte cada volcán en cráter, agua, flanco y resto (config/areas_laboratorio.yaml,
#1092); el flanco termina en el borde del edificio, que el geólogo fija por volcán mirando el mapa (decisión D-H,
2026-11-23). El sitio (GitHub Pages) es estático y no publica config/, así que el camino tiene dos tramos:
  - hacia la página: `exportar` copia los radios vigentes a frontend/experimental/radios/vigentes.json, que lee
    frontend/experimental/radios.html;
  - de vuelta al repo: la página arma un YAML con sólo números y la fecha (frontend/experimental/radios/yaml_radios.js)
    y `aplicar` lo mete al config cambiando sólo esas líneas, con todos los comentarios intactos, y rehace el JSON en
    el mismo paso. Lo que no sea un radio válido se rechaza sin escribir nada.
El YAML pegado se lee con yaml.safe_load, que descarta sus comentarios: ningún texto libre llega al config (el repo es
público). La partición (experiments/_s194_areas/particion.py) sólo lee radio_flanco_km y agua; la clave nueva
radio_flanco_fijado_el (fecha) marca que el radio ya no es el provisional. Nada de esto toca la detección.

Uso:
  python scripts/radios_laboratorio.py exportar            # config -> frontend/experimental/radios/vigentes.json
  python scripts/radios_laboratorio.py aplicar ARCHIVO     # YAML de la página -> config + vigentes.json ('-' = stdin)
  python scripts/radios_laboratorio.py calor               # visor S196 -> calor.json, fondos.json y relieves
Prueba: tests/test_lab_radios_s220.py.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import re
import shutil
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
CONFIG = Path("config") / "areas_laboratorio.yaml"
CARPETA = Path("frontend") / "experimental" / "radios"
VISOR_S196 = Path("experiments") / "_s196_visor_radios"
# POR QUÉ 0,5 a 30 km: el mismo rango del deslizador del visor en los Tier A; la grilla de MIROVA mide 51 × 51 km, así
# que un radio mayor ya no separa flanco de resto.
RADIO_MIN, RADIO_MAX = 0.5, 30.0


def _inner(volcanes_texto: str) -> dict:
    vols = yaml.safe_load(volcanes_texto)["volcanoes"]
    return {v["name"]: v.get("inner_radius_km") for v in vols}


def en_pestana(conf: dict) -> list:
    """Volcanes cuyo radio se fija en la pestaña: todos los de la partición."""
    return list(conf["volcanes"])


def crater_lab(conf: dict, inner: dict, nombre: str):
    """Radio del cráter del laboratorio: radio_crater_km del volcán si lo trae (S221: Cordón Caulle, Lastarria,
    Chillán), si no el radio interno de MIROVA. POR QUÉ: es el borde interior real del flanco en la partición; validar
    contra el radio interno de MIROVA rechazaría radios válidos (Lastarria 2,5 km) y aceptaría otros que dejan el flanco
    dentro del cráter. Sólo del laboratorio: no cambia inner_radius_km ni nada publicado."""
    c = conf["volcanes"][nombre].get("radio_crater_km")
    return float(c) if c is not None else inner.get(nombre)


def vigentes(conf_texto: str, volcanes_texto: str) -> dict:
    """Lo que publica la página: radio vigente por volcán, si ya se fijó, y el radio interno de MIROVA."""
    conf = yaml.safe_load(conf_texto)
    inner = _inner(volcanes_texto)
    out = []
    for nombre in en_pestana(conf):
        c = conf["volcanes"][nombre]
        r = c.get("radio_flanco_km", conf["radio_flanco_km_defecto"])
        f = c.get("radio_flanco_fijado_el")
        out.append({"nombre": nombre, "radio_flanco_km": float(r), "fijado_el": str(f) if f else None,
                    "inner_radius_km": inner.get(nombre), "radio_crater_km": crater_lab(conf, inner, nombre)})
    return {"fuente": CONFIG.as_posix(), "radio_flanco_km_defecto": float(conf["radio_flanco_km_defecto"]),
            "volcanes": out}


def _validar(pegado_texto: str, conf: dict, inner: dict):
    try:
        d = yaml.safe_load(pegado_texto)
    except yaml.YAMLError as e:
        raise ValueError(f"el texto pegado no es YAML: {e}") from None
    if not isinstance(d, dict):
        raise ValueError("el texto pegado no es el YAML de radios de la pestaña Laboratorio")
    extra = set(d) - {"exportado", "radios_flanco_km"}
    if extra:
        raise ValueError(f"claves que no son de radios: {sorted(extra)}")
    fecha = d.get("exportado")
    if isinstance(fecha, dt.date):
        fecha = fecha.isoformat()
    if not isinstance(fecha, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha):
        raise ValueError("falta la fecha «exportado» (AAAA-MM-DD)")
    dt.date.fromisoformat(fecha)
    radios = d.get("radios_flanco_km")
    if not isinstance(radios, dict) or not radios:
        raise ValueError("no hay radios: guarda al menos uno en la página antes de copiar el YAML")
    limpio = {}
    for nombre, r in radios.items():
        if nombre not in conf["volcanes"]:
            raise ValueError(f"{nombre} no está en la partición del laboratorio ({CONFIG.as_posix()})")
        if isinstance(r, bool) or not isinstance(r, (int, float)):
            raise ValueError(f"{nombre}: el radio tiene que ser un número de km, no {r!r}")
        r = float(r)
        if not RADIO_MIN <= r <= RADIO_MAX:
            raise ValueError(f"{nombre}: {r} km fuera de {RADIO_MIN} a {RADIO_MAX} km")
        ri = crater_lab(conf, inner, nombre)
        if ri is None or r <= float(ri):
            raise ValueError(f"{nombre}: {r} km no pasa del cráter del laboratorio ({ri} km); el flanco quedaría vacío")
        limpio[nombre] = r
    return fecha, limpio


def aplicar(conf_texto: str, pegado_texto: str, volcanes_texto: str) -> str:
    """Devuelve el config con los radios pegados; sólo cambian sus líneas radio_flanco_km y radio_flanco_fijado_el."""
    conf = yaml.safe_load(conf_texto)
    fecha, radios = _validar(pegado_texto, conf, _inner(volcanes_texto))
    lineas = conf_texto.splitlines(keepends=True)
    fin = "\n" if not lineas or lineas[0].endswith("\n") and not lineas[0].endswith("\r\n") else "\r\n"
    for nombre, r in radios.items():
        cab = [i for i, ln in enumerate(lineas) if ln.rstrip("\r\n") == f"  {nombre}:"]
        if len(cab) != 1:
            raise ValueError(f"no encuentro el bloque de {nombre} en {CONFIG.as_posix()}")
        i = cab[0] + 1
        bloque = []
        while i < len(lineas) and lineas[i].startswith("    "):
            bloque.append(i)
            i += 1
        radio_i = [j for j in bloque if re.match(r"    radio_flanco_km:", lineas[j])]
        if len(radio_i) != 1:
            raise ValueError(f"{nombre}: el bloque no tiene una sola línea radio_flanco_km")
        lineas[radio_i[0]] = f"    radio_flanco_km: {r}{fin}"
        fijado = f'    radio_flanco_fijado_el: "{fecha}"{fin}'
        previo = [j for j in bloque if re.match(r"    radio_flanco_fijado_el:", lineas[j])]
        if previo:
            lineas[previo[0]] = fijado
        else:
            lineas.insert(radio_i[0] + 1, fijado)
    nuevo = "".join(lineas)
    # Control: el resultado parsea y es exactamente el config de antes con esos radios cambiados.
    esperado = yaml.safe_load(conf_texto)
    for nombre, r in radios.items():
        esperado["volcanes"][nombre]["radio_flanco_km"] = r
        esperado["volcanes"][nombre]["radio_flanco_fijado_el"] = fecha
    if yaml.safe_load(nuevo) != esperado:
        raise ValueError("el config editado no coincide con lo pedido; no se escribe nada")
    return nuevo


def _escribir_json(ruta: Path, obj) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def exportar(raiz: Path) -> Path:
    destino = raiz / CARPETA / "vigentes.json"
    _escribir_json(destino, vigentes((raiz / CONFIG).read_text(encoding="utf-8"),
                                     (raiz / "volcanoes.yaml").read_text(encoding="utf-8")))
    return destino


def calor(raiz: Path) -> None:
    """Recorta los datos del visor S196 (calor nocturno por casilla de 1 km y agua; fondos de relieve) a los volcanes
    de la partición. POR QUÉ un recorte: los otros 45 volcanes no tienen radio en el config (Cordón Caulle tiene cráter
    propio desde S221, D-D, y los de la sombra no tienen radio interno), así que la página no puede fijarles uno todavía."""
    vols = en_pestana(yaml.safe_load((raiz / CONFIG).read_text(encoding="utf-8")))
    datos = json.loads((raiz / VISOR_S196 / "datos_visor.json").read_text(encoding="utf-8"))
    fondos = json.loads((raiz / VISOR_S196 / "fondos.json").read_text(encoding="utf-8"))
    datos["volcanes"] = [v for v in datos["volcanes"] if v["nombre"] in vols]
    for v in datos["volcanes"]:
        v.pop("radio_actual_km", None)      # el vigente sale de vigentes.json, no de esta foto
    faltan = set(vols) - {v["nombre"] for v in datos["volcanes"]}
    if faltan:
        raise SystemExit(f"datos_visor.json no trae {sorted(faltan)}")
    datos["fuente_visor"] = (VISOR_S196 / "datos_visor.json").as_posix()
    dest = raiz / CARPETA
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "calor.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")) + "\n",
                                     encoding="utf-8", newline="\n")
    _escribir_json(dest / "fondos.json", {v: fondos[v] for v in vols})
    (dest / "fondos").mkdir(exist_ok=True)
    for v in vols:
        shutil.copyfile(raiz / VISOR_S196 / "fondos" / f"{v}_relieve.jpg", dest / "fondos" / f"{v}_relieve.jpg")
    print("calor.json:", len(datos["volcanes"]), "volcanes; ventana", datos["desde"], "a",
          max(v["ultima_pasada_utc"] for v in datos["volcanes"]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("accion", choices=["exportar", "aplicar", "calor"])
    ap.add_argument("archivo", nargs="?", help="YAML copiado de la página (para aplicar); '-' lee de stdin")
    ap.add_argument("--raiz", default=str(RAIZ))
    a = ap.parse_args(argv)
    raiz = Path(a.raiz)
    if a.accion == "exportar":
        print("escrito", exportar(raiz))
        return 0
    if a.accion == "calor":
        calor(raiz)
        return 0
    if not a.archivo:
        ap.error("aplicar necesita el archivo con el YAML copiado de la página")
    pegado = sys.stdin.read() if a.archivo == "-" else Path(a.archivo).read_text(encoding="utf-8")
    ruta = raiz / CONFIG
    antes = ruta.read_bytes().decode("utf-8")       # sin traducir fines de línea: se respeta CRLF o LF
    try:
        nuevo = aplicar(antes, pegado, (raiz / "volcanoes.yaml").read_text(encoding="utf-8"))
    except ValueError as e:
        print("NO APLICADO:", e, file=sys.stderr)
        return 1
    ruta.write_text(nuevo, encoding="utf-8", newline="")
    a_conf, d_conf = yaml.safe_load(antes)["volcanes"], yaml.safe_load(nuevo)["volcanes"]
    for v in d_conf:
        if a_conf[v] != d_conf[v]:
            print(f"{v}: {a_conf[v]['radio_flanco_km']} -> {d_conf[v]['radio_flanco_km']} km")
    print("escrito", ruta, "y", exportar(raiz))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")
    sys.exit(main())
