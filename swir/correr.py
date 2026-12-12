"""Orquestador de la capa SWIR: busca escenas nuevas, las lee, corre el piso A y el piso B y las registra.

FICHA (transparencia algorítmica, Resolución CPLT N°372; GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md)
- Qué hace: por cada volcán Tier A y cada escena diurna de Sentinel-2 L1C o Landsat 8/9 nivel 1 que cubre su caja
  de 10 km, aplica el piso A (réplica de Massimetti et al. 2020, `swir/detector_piso_a.py`) y el piso B
  (experimental, Layana et al. 2020 adaptado, `swir/detector_piso_b.py`) y guarda el resultado en
  `data/swir/<Volcan>/escenas.json` (`swir/registro.py`). No decide nada propio sobre calor.
- Quién lo usa: `.github/workflows/swir-diario.yml` (una vez al día) y, para la historia, el computador de Nicolás.
- Qué NO hace: no toca `pipeline/` ni los datos de la vista clon de MIROVA (`data/mirova_equivalent/`).
- Uso: `python -m swir.correr --sensor s2|landsat [--dias 10 | --desde AAAA-MM-DD --hasta AAAA-MM-DD] [--volcan X]`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys

import numpy as np

from swir import detector_piso_a, detector_piso_b, registro

_URL = re.compile(r"https?://\S+")


def _limpio(exc: BaseException) -> str:
    """Mensaje de error publicable.

    POR QUÉ: los mensajes de las bibliotecas de red traen la URL pedida, y las de descarga de USGS van firmadas.
    El error se imprime en el log público de Actions: se quita toda URL y se acorta.
    """
    return f"{type(exc).__name__}: {_URL.sub('<url>', str(exc))}"[:300]


def ventana(dias: int, hoy: str | None = None) -> tuple[str, str]:
    """(desde, hasta) en AAAA-MM-DD: los últimos `dias` días hasta hoy (UTC), ambos inclusive."""
    if dias < 1:
        raise ValueError("dias debe ser >= 1")
    fin = dt.date.fromisoformat(hoy) if hoy else dt.datetime.now(dt.timezone.utc).date()
    return (fin - dt.timedelta(days=dias)).isoformat(), fin.isoformat()


def _calidad(esc) -> dict:
    valido = np.asarray(esc.valido, bool)
    sat = np.zeros_like(valido)
    for m in (esc.saturado_nir, esc.saturado_swir1, esc.saturado_swir2):
        if m is not None:
            sat |= np.asarray(m, bool)
    nube = getattr(esc, "nube", None)
    # POR QUÉ (R14FAB-105, decisión 4 del acta de la ronda 14; decisión de Nicolás del 2026-12-10: el cirro cuenta como nube):
    # el rótulo de la caja usa `nube_rotulo` si el lector la entrega (Landsat: nube o cirro del QA_PIXEL). El piso B
    # sigue midiendo con `nube` y no la lee: cambiar qué píxeles mide es otra decisión.
    rotulo = getattr(esc, "nube_rotulo", None)
    if rotulo is None:
        rotulo = nube
    frac = None
    if rotulo is not None and valido.any():
        # POR QUÉ (R14FAB-104, decisión 3 del acta de la ronda 14): redondear a 4 decimales dejaba en 0 una caja con 1
        # a 12 píxeles nublados de 251.001, y la página la rotulaba despejada: «miramos y no hay calor» cuando la
        # verdad era «no se pudo descartar». Se redondea hacia arriba, en enteros para no arrastrar error de coma
        # flotante: una caja con nube nunca dice menos nube de la que tiene, y sin nube da 0 exacto.
        n_nube = int((np.asarray(rotulo, bool) & valido).sum())
        frac = -(-n_nube * 10000 // int(valido.sum())) / 10000
    return {"pix_total": int(valido.size), "pix_validos": int(valido.sum()), "pix_saturados": int((sat & valido).sum()),
            "frac_nube_caja": frac, "metodo_nube": (esc.meta or {}).get("metodo_nube") if rotulo is not None else None}


def procesar(esc, volcan: dict) -> dict:
    """Arma el registro swir-escenas-v1 de una escena ya leída y recortada."""
    reg = {
        "id_escena": esc.id_escena, "plataforma": esc.plataforma, "sensor": esc.sensor, "fuente": esc.fuente,
        "nivel": esc.nivel, "categoria": esc.categoria, "fecha_utc": esc.fecha_utc, "pixel_m": esc.pixel_m,
        "caja": {"crs": esc.crs, "semilado_km": volcan["semilado_km"], "centro_lat": volcan["lat"],
                 "centro_lon": volcan["lon"]},
        "calidad": _calidad(esc), "piso_a": None, "piso_b": None, "error": None,
    }
    a = detector_piso_a.detectar(esc, volcan["lat"], volcan["lon"])
    if a is None:
        # POR QUÉ (A7): una caja sin ningún píxel con dato (fuera de la franja, relleno) es «no se miró», no «frío».
        reg["error"] = "sin píxeles válidos en la caja"
        return reg
    reg["piso_a"] = a
    # POR QUÉ: Layana et al. 2020 elige a mano los píxeles anómalos; aquí los candidatos del piso B son los píxeles
    # que el piso A deja al final del paso 3 (divergencia propia declarada en swir/detector_piso_b.py).
    mascara = detector_piso_a.ejecutar(esc.nir, esc.swir1, esc.swir2, esc.valido).caliente
    reg["piso_b"] = detector_piso_b.medir(esc, mascara, origen_mascara="piso_a")
    return reg


_PLATAFORMA_LANDSAT = {"LC08": "Landsat-8", "LC09": "Landsat-9"}
DIAS_MINIMOS_ALARMA_VACIA = 5


def registro_falla(item: dict, volcan: dict, exc: BaseException) -> dict:
    """Registro «sin dato» de una escena que no se pudo leer.

    POR QUÉ (verificador de #1265, H9): si la escena que falla no se registra, al salir de la ventana desaparece sin
    rastro y la página la trata como si no hubiera pasado el satélite. Registrada como sin dato (piso_a null y el motivo
    sin URLs), la página la muestra como «no se miró» y el registro la deja reintentarse mientras siga en la ventana
    (`registro.ya_registrada` devuelve False para una escena sin dato).
    """
    iid = item["id_escena"]
    s2 = iid.startswith("S2")
    fecha, aviso = item.get("fecha_utc"), ""
    if not fecha and s2:
        f = iid.split("_")[2]  # inicio de la toma, en el nombre del producto: AAAAMMDDTHHMMSS
        fecha = f"{f[:4]}-{f[4:6]}-{f[6:8]}T{f[9:11]}:{f[11:13]}:{f[13:15]}Z"
    elif not fecha:
        f = item.get("fecha") or iid.split("_")[3]
        fecha, aviso = f"{f[:4]}-{f[4:6]}-{f[6:8]}T00:00:00Z", " (sólo se conoce la fecha, no la hora)"
    return {
        "id_escena": iid,
        "plataforma": item.get("plataforma") or (f"Sentinel-2{iid[2]}" if s2 else _PLATAFORMA_LANDSAT.get(iid[:4], iid[:4])),
        "sensor": item.get("sensor") or ("MSI" if s2 else "OLI"),
        "fuente": "earth-search" if s2 else "usgs-m2m",
        "nivel": item.get("nivel") or ("L1C" if s2 else iid.split("_")[1]),
        "categoria": None if s2 else (item.get("categoria") or iid.rsplit("_", 1)[-1]),
        "fecha_utc": fecha, "pixel_m": 20 if s2 else 30,
        "caja": {"crs": None, "semilado_km": volcan["semilado_km"], "centro_lat": volcan["lat"],
                 "centro_lon": volcan["lon"]},
        "calidad": {"pix_total": None, "pix_validos": None, "pix_saturados": None, "frac_nube_caja": None,
                    "metodo_nube": None},
        "piso_a": None, "piso_b": None,
        "error": f"no se pudo leer la escena: {_limpio(exc)}{aviso}",
    }


def correr(lector, volcanes: list[dict], desde: str, hasta: str, base=registro.BASE, ahora: str | None = None) -> dict:
    """Procesa lo que falta en la ventana. Devuelve {"nuevas", "fallas", "mensajes"}."""
    ahora = ahora or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    res = {"nuevas": 0, "fallas": 0, "avisos": 0, "mensajes": []}

    def anotar(texto):
        res["mensajes"].append(texto)
        print(texto, flush=True)

    buscados, encontradas = 0, 0
    for v in volcanes:
        try:
            items = lector.buscar(v, desde, hasta)
        except Exception as exc:  # POR QUÉ: un volcán sin catálogo no detiene a los demás; se cuenta como falla
            res["fallas"] += 1
            anotar(f"{v['nombre']}: falla la búsqueda ({_limpio(exc)})")
            continue
        buscados += 1
        encontradas += len(items)
        try:
            # POR QUÉ (verificador de #1265, H3): un registro dañado de un volcán no detiene a los demás ni se pisa.
            doc = registro.cargar(v["nombre"], base=base)
        except Exception as exc:
            res["fallas"] += 1
            anotar(f"{v['nombre']}: no se pudo leer su registro ({_limpio(exc)}); no se toca")
            continue
        cambio = False
        # POR QUÉ (S220): con la caja de hoy, una escena registrada con otra caja (la vieja de Cordón Caulle) se vuelve
        # a procesar dentro de la ventana; las que ya tienen esta caja se saltan como siempre.
        caja = {"centro_lat": v["lat"], "centro_lon": v["lon"], "semilado_km": v["semilado_km"]}
        for item in items:
            if registro.ya_registrada(doc, item["id_escena"], caja=caja):
                continue
            # Sin la caja de hoy se habría saltado: es sólo una relectura porque la caja cambió, y ya hay dato.
            por_caja = registro.ya_registrada(doc, item["id_escena"])
            previa = registro.guardada(doc, item["id_escena"]) if por_caja else None
            try:
                reg = procesar(lector.leer(item, v), v)
            except Exception as exc:
                if por_caja:
                    # POR QUÉ (verificador de #1311, g1): si el proveedor ya no entrega la escena, contarla como falla
                    # dejaría el workflow en rojo cada día hasta que salga de la ventana (35 días en Landsat). La
                    # escena ya tiene dato con la caja anterior y lo conserva: es un aviso del resumen, no una falla.
                    res["avisos"] += 1
                    anotar(f"{v['nombre']} {item['id_escena']}: aviso, no se pudo releer con la caja de hoy "
                           f"({_limpio(exc)}); queda con la caja anterior")
                    continue
                # POR QUÉ: la falla cuenta (el workflow termina en rojo) y queda registrada como sin dato.
                res["fallas"] += 1
                anotar(f"{v['nombre']} {item['id_escena']}: falla ({_limpio(exc)})")
                reg = registro_falla(item, v, exc)
            if previa is not None and reg["piso_a"] is not None:
                antes, ahora_f = registro.fraccion_valida(previa), registro.fraccion_valida(reg)
                if antes is not None and ahora_f is not None and ahora_f < antes:
                    # POR QUÉ (verificador de #1311, g3): el reemplazo va igual (la caja anterior es la equivocada),
                    # pero una caja nueva con menos dato que la vieja se dice, no se esconde.
                    res["avisos"] += 1
                    anotar(f"{v['nombre']} {reg['id_escena']}: aviso, con la caja de hoy la cobertura baja de "
                           f"{antes:.0%} a {ahora_f:.0%} de píxeles con dato")
            if registro.agregar(doc, reg):
                cambio = True
                if reg["piso_a"] is not None:
                    res["nuevas"] += 1
                n = reg["piso_a"]["n_pix_alerta"] if reg["piso_a"] else "sin dato"
                anotar(f"{v['nombre']} {reg['id_escena']}: piso A {n}")
        if cambio:
            try:
                registro.guardar(doc, base=base, generado_utc=ahora)
            except Exception as exc:
                res["fallas"] += 1
                anotar(f"{v['nombre']}: no se pudo guardar su registro ({_limpio(exc)})")
    dias = (dt.date.fromisoformat(hasta) - dt.date.fromisoformat(desde)).days
    if buscados and encontradas == 0 and dias >= DIAS_MINIMOS_ALARMA_VACIA:
        # POR QUÉ (verificador de #1265, H5): con revisita de pocos días, una ventana así sin ninguna escena en ningún
        # volcán es un catálogo caído o una búsqueda rota; el flujo no puede quedar verde.
        res["fallas"] += 1
        anotar(f"ninguna escena en {dias} días para ningún volcán: revisar el catálogo del proveedor")
    anotar(f"resumen: {res['nuevas']} escenas nuevas, {res['fallas']} fallas, {res['avisos']} avisos")
    return res


class _LectorS2:
    def __init__(self):
        from swir import lector_s2
        self._m = lector_s2

    def buscar(self, volcan, desde, hasta):
        return self._m.buscar(volcan, desde, hasta)

    def leer(self, item, volcan):
        return self._m.leer(item, volcan)


class _LectorLandsat:
    """Una sola sesión M2M para todos los volcanes (credenciales de USGS_USERNAME y USGS_M2M_TOKEN)."""

    def __init__(self):
        from swir import lector_landsat
        self._m = lector_landsat
        self._cli = lector_landsat.ClienteM2M()  # falla en voz alta (SystemExit) si las credenciales vienen vacías
        self._cli.entrar()

    def buscar(self, volcan, desde, hasta):
        return self._m.buscar(volcan, desde, hasta, cliente=self._cli)

    def leer(self, item, volcan):
        return self._m.leer(item, volcan, cliente=self._cli)

    def cerrar(self):
        self._cli.salir()


def _lector(sensor: str):
    return _LectorS2() if sensor == "s2" else _LectorLandsat()


def _volcanes(nombre: str | None = None) -> list[dict]:
    from swir import volcanes
    vs = volcanes.tier_a()
    return [v for v in vs if v["nombre"] == nombre] if nombre else vs


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--sensor", choices=["s2", "landsat"], required=True)
    p.add_argument("--dias", type=int, default=10)
    p.add_argument("--desde")
    p.add_argument("--hasta")
    p.add_argument("--volcan")
    p.add_argument("--base", default=str(registro.BASE))
    a = p.parse_args(argv)
    desde, hasta = (a.desde, a.hasta) if a.desde and a.hasta else ventana(a.dias)
    vols = _volcanes(a.volcan)
    if not vols:
        print(f"volcán desconocido: {a.volcan}", file=sys.stderr)
        return 2
    lector = _lector(a.sensor)
    try:
        res = correr(lector, vols, desde, hasta, base=a.base)
    finally:
        if hasattr(lector, "cerrar"):
            lector.cerrar()
    return 1 if res["fallas"] else 0


if __name__ == "__main__":
    sys.exit(main())
