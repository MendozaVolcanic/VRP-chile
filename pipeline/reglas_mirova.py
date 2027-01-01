# ════════════════════════════════════════════════════════════════════
# FICHA SDA · reglas_mirova.py · SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Decir qué reglas de MIROVA agregadas en S250 rigen para una pasada (los tres sensores) y con qué
#                 nombre quedan escritas en su record. Producción enciende las que cumplieron su prueba; la
#                 caja de 7 km de VIIRS 375, las del reflejo solar y, en VIIRS 750, el recorte al cuadro (D48) siguen apagadas.
# Lógica        : lee los interruptores del perfil y las cajas de pipeline/grillas_mirova.yaml (cajas_sensibles). La vía
#                 (mirova_v750_codigo.py) aplica lo que aquí rige y escribe la lista; el reemplazo de la historia
#                 (experiments/_s249_historia/aplicar_historia.py) calcula la misma lista y la exige.
# Modelo/método : Reglas deterministas, sin ML (punto 5.5 Res.372).
# Datos entrada : Perfil activo y grillas_mirova.yaml. SIN datos personales.
# Limitaciones  : Las reglas se hallaron mirando pasadas de 2025 y 2026; su adopción depende de una prueba sellada en
#                 pasadas no vistas. En Cordón Caulle el borde norte del rectángulo (8375 m) lo fija una sola pasada (S255).
#                 En los volcanes sin MIROVA las de S251 rigen igual si se encienden, sin que nadie las haya medido ahí.
# Refs/datos    : D42 a D49 en docs/MIROVA_DIVERGENCES.md; tests/test_reglas_mirova_s250.py, test_recorte_cuadro_s251.py,
#                 test_encender_recorte_s251.py. Ficha:
#                 docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""Reglas de MIROVA de S250: interruptores, cajas y la marca que dejan en el record.

POR QUÉ una sola función para aplicar, marcar y comprobar. La historia se rehace por partes y convive con lo que escribe el
monitoreo en vivo. Si el record no dijera con qué reglas se midió, uno escrito con el método de ayer pasaría por «ya al día»
y la serie quedaría con escalones que no son del volcán. La caja va con su geometría en el nombre por lo mismo: si mañana un
volcán recibe otra caja, sus records viejos dejan de pasar por nuevos.

Sin numpy a propósito: lo importa también el guion que reemplaza la historia."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

_GRILLAS_YAML = Path(__file__).resolve().parent / "grillas_mirova.yaml"
VARIANTES_B32 = ("apagada", "hibrida", "paper")
MEDIA_GRILLA_M = 25000

# Atributo de pipeline.profile -> clave de `thresholds:` en el perfil.
CLAVES = {
    "ENABLE_V375_SATURADAS_AL_TECHO": "enable_v375_saturadas_al_techo",   # no es de S250: sin él no hay techo que elegir
    "ENABLE_V375_TECHO_367K": "enable_v375_techo_367k",
    "ENABLE_V375_CAJA_CENTRO": "enable_v375_caja_centro",
    "ENABLE_V375_CAJA_7KM": "enable_v375_caja_7km",
    "ENABLE_V375_CAJA_CAULLE": "enable_v375_caja_caulle",
    "ENABLE_V375_DIA_20_15": "enable_v375_dia_20_15",
    "ENABLE_V375_PISO_DIA_004": "enable_v375_piso_dia_004",
    "ENABLE_V375_SIN_CORTE_REFLEJO": "enable_v375_sin_corte_reflejo",
    "ENABLE_VIIRS_FONDO_DESDE_SUR": "enable_viirs_fondo_desde_sur",
    "MODIS_BANDA32_NOCHE": "modis_banda32_noche",
    "MODIS_BANDA32_DIA": "modis_banda32_dia",
    "ENABLE_MODIS_CAJA_PROPIA": "enable_modis_caja_propia",
    "ENABLE_MODIS_SIN_CORTE_REFLEJO": "enable_modis_sin_corte_reflejo",
    "ENABLE_MODIS_RECORTE_CUADRO": "enable_modis_recorte_cuadro",
    "ENABLE_V375_RECORTE_CUADRO": "enable_v375_recorte_cuadro",
    "ENABLE_V750_RECORTE_CUADRO": "enable_v750_recorte_cuadro",
    "ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA": "enable_modis_sin_corte_media_escena",
    "ENABLE_MODIS_FONDO_NULO_POR_VECINAS": "enable_modis_fondo_nulo_por_vecinas",
    "ENABLE_MODIS_FILAS_GRADOS_FONDO": "enable_modis_filas_grados_fondo",   # no es de S251: sin él no hay fondo de vecinas que mirar
}
_ATRIBUTO = {c: a for a, c in CLAVES.items()}


def variante_b32(t: dict, clave: str) -> str:
    """El valor de modis_banda32_noche o _dia. Uno desconocido es error: tomarlo por apagado sería un nulo silencioso (A87)."""
    v = t.get(clave, "apagada")
    if v not in VARIANTES_B32:
        raise ValueError(f"{clave}={v!r}; válidos {VARIANTES_B32}")
    return v


def de_thresholds(t: dict) -> SimpleNamespace:
    """Los interruptores de un perfil ya resuelto, con los mismos nombres que en pipeline.profile."""
    return SimpleNamespace(**{k: variante_b32(t, c) if "banda32" in c else bool(t.get(c, False)) for k, c in CLAVES.items()})


@lru_cache(maxsize=1)
def cajas() -> dict:
    """La sección cajas_sensibles de grillas_mirova.yaml: {familia: {interruptor: {volcán o por_defecto: caja}}}."""
    import yaml
    return yaml.safe_load(_GRILLAS_YAML.read_text(encoding="utf-8"))["cajas_sensibles"]


def _entero(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _validar(c, donde) -> dict:
    r = c.get("rectangulo_m") if isinstance(c, dict) else None
    if not (isinstance(c, dict) and set(c) <= {"semiancho_m", "rectangulo_m"} and _entero(c.get("semiancho_m"))
            and 0 < c["semiancho_m"] < MEDIA_GRILLA_M
            and (r is None or (isinstance(r, list) and len(r) == 4 and all(map(_entero, r)) and r[0] < r[1] and r[2] < r[3]
                               and max(map(abs, r)) < MEDIA_GRILLA_M))):
        raise ValueError(f"cajas_sensibles {donde}: {c!r}; va semiancho_m y, si hay, rectangulo_m [x oeste, x este, y sur, y norte], "
                         "en metros enteros")
    return c


def caja(p, familia, volcan):
    """La caja sensible propia de este volcán según los interruptores encendidos, en metros, o None: la de siempre."""
    out = None
    for clave, por_volcan in cajas().get(familia, {}).items():
        if getattr(p, _ATRIBUTO[clave]):
            c = por_volcan[volcan] if volcan in por_volcan else por_volcan.get("por_defecto")
            out = _validar(c, f"{familia} {clave} {volcan}") if c is not None else out
    return out


def nombre_caja(c) -> str:
    return f"caja_{c['semiancho_m']}m" + "".join(f"_{'r' if i == 0 else ''}{x}" for i, x in enumerate(c.get("rectangulo_m") or []))


def banda32(p, familia, dayflag):
    """«hibrida», «paper» o None (la 31 en todo) para esta pasada. Sin saber si es de noche o de día no rige ninguna."""
    if familia != "MODIS" or dayflag not in (0, 1):
        return None
    v = p.MODIS_BANDA32_NOCHE if dayflag == 0 else p.MODIS_BANDA32_DIA
    return None if v == "apagada" else v


def sin_corte_reflejo(p, familia, dayflag) -> bool:
    """Sólo de día (de noche no hay reflejo) y nunca en VIIRS 750: ahí el corte está en el código publicado de MIROVA."""
    return dayflag == 1 and bool({"MODIS": p.ENABLE_MODIS_SIN_CORTE_REFLEJO,
                                  "VIIRS375": p.ENABLE_V375_SIN_CORTE_REFLEJO}.get(familia, False))


def vigentes(p, familia, volcan, dayflag) -> list[str]:
    """Nombres, en orden, de las reglas de S250 y S251 que rigen para una pasada. p: pipeline.profile o lo que da de_thresholds.

    «Rige» no es «cambió la cifra»: una pasada sin saturadas medida con el techo nuevo lleva la marca igual."""
    out, c = [], caja(p, familia, volcan)
    if c:
        out.append(("modis_" if familia == "MODIS" else "v375_") + nombre_caja(c))
    if familia in ("VIIRS375", "VIIRS750") and p.ENABLE_VIIRS_FONDO_DESDE_SUR:
        out.append("viirs_fondo_desde_sur")
    if familia == "VIIRS375":
        if p.ENABLE_V375_SATURADAS_AL_TECHO and p.ENABLE_V375_TECHO_367K:
            out.append("v375_techo_367k")
        if p.ENABLE_V375_DIA_20_15 and dayflag == 1:
            out.append("v375_dia_20_15")
        if p.ENABLE_V375_PISO_DIA_004 and dayflag == 1:
            out.append("v375_piso_dia_004")
        if sin_corte_reflejo(p, familia, dayflag):
            out.append("v375_sin_corte_reflejo")
    elif familia == "MODIS":
        if banda32(p, familia, dayflag):
            out.append(f"modis_banda32_{banda32(p, familia, dayflag)}")
        if sin_corte_reflejo(p, familia, dayflag):
            out.append("modis_sin_corte_reflejo")
        # S251 (D49). Rigen en toda pasada MODIS, de día y de noche: qué celdas se vieron no depende de la luz.
        if p.ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA:
            out.append("modis_sin_corte_media_escena")
        if p.ENABLE_MODIS_FONDO_NULO_POR_VECINAS and p.ENABLE_MODIS_FILAS_GRADOS_FONDO:
            out.append("modis_fondo_nulo_por_vecinas")
    # S251 (D48). De día y de noche: es sobre qué suelo entra, antes de mirar bandas o luz. POR QUÉ un interruptor por sensor: su
    # prueba sellada dio SIN DAÑO en MODIS y VIIRS 375 y NO CUMPLE en VIIRS 750, donde enciende una pasada que MIROVA deja en 0.
    if {"MODIS": p.ENABLE_MODIS_RECORTE_CUADRO, "VIIRS375": p.ENABLE_V375_RECORTE_CUADRO, "VIIRS750": p.ENABLE_V750_RECORTE_CUADRO}.get(familia):
        out.append("recorte_cuadro_grilla")
    return sorted(out)
