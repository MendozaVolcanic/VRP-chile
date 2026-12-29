# ════════════════════════════════════════════════════════════════════
# FICHA SDA · reglas_mirova.py · SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Decir qué reglas de MIROVA agregadas en S250 rigen para una pasada (VIIRS 375 y MODIS) y con qué
#                 nombre quedan escritas en su record. EN PRUEBA: apagadas en producción; las enciende sólo el perfil de
#                 reproceso _s172_retro_s250.
# Lógica        : lee los interruptores del perfil y las cajas de pipeline/grillas_mirova.yaml (cajas_sensibles). La vía
#                 (mirova_v750_codigo.py) aplica lo que aquí rige y escribe la lista; el reemplazo de la historia
#                 (experiments/_s249_historia/aplicar_historia.py) calcula la misma lista y la exige.
# Modelo/método : Reglas deterministas, sin ML (punto 5.5 Res.372).
# Datos entrada : Perfil activo y grillas_mirova.yaml. SIN datos personales.
# Limitaciones  : Las reglas se hallaron mirando pasadas de 2025 y 2026; su adopción depende de una prueba sellada en
#                 pasadas no vistas. Cajas de Cordón Caulle y Tupungatito en VIIRS 375: la de MIROVA no se conoce.
# Refs/datos    : D42 a D46 en docs/MIROVA_DIVERGENCES.md; tests/test_reglas_mirova_s250.py. Ficha:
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
N_V375, N_MODIS = 134, 51          # celdas por lado de cada grilla (regla GEO)

# Atributo de pipeline.profile -> clave de `thresholds:` en el perfil.
CLAVES = {
    "ENABLE_V375_SATURADAS_AL_TECHO": "enable_v375_saturadas_al_techo",   # no es de S250: sin él no hay techo que elegir
    "ENABLE_V375_TECHO_367K": "enable_v375_techo_367k",
    "ENABLE_V375_CAJA_PROPIA": "enable_v375_caja_propia",
    "ENABLE_V375_DIA_20_15": "enable_v375_dia_20_15",
    "ENABLE_V375_SIN_CORTE_REFLEJO": "enable_v375_sin_corte_reflejo",
    "MODIS_BANDA32_NOCHE": "modis_banda32_noche",
    "MODIS_BANDA32_DIA": "modis_banda32_dia",
    "ENABLE_MODIS_CAJA_PROPIA": "enable_modis_caja_propia",
    "ENABLE_MODIS_SIN_CORTE_REFLEJO": "enable_modis_sin_corte_reflejo",
}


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
    """La sección cajas_sensibles de grillas_mirova.yaml: {familia: {volcán o por_defecto: caja}}."""
    import yaml
    return yaml.safe_load(_GRILLAS_YAML.read_text(encoding="utf-8"))["cajas_sensibles"]


def _de(familia, volcan):
    d = cajas()[familia]
    return d[volcan] if volcan in d else d.get("por_defecto")


def _entero(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def caja_v375(volcan):
    """(fila norte, columna oeste, lado) de la caja sensible de VIIRS 375, o None: la de siempre, 13 x 13 en el cráter."""
    c = _de("VIIRS375", volcan)
    if c is None:
        return None
    if not (isinstance(c, (list, tuple)) and len(c) == 3 and all(map(_entero, c)) and c[2] > 0 and min(c[:2]) >= 0
            and max(c[:2]) + c[2] <= N_V375):
        raise ValueError(f"cajas_sensibles.VIIRS375 de {volcan}: {c!r}; va [fila, columna, lado] dentro de {N_V375} x {N_V375}")
    return tuple(c)


def lado_modis(volcan):
    """Lado en celdas (impar) de la caja sensible de MODIS al centro de la grilla, o None: la de siempre, 5."""
    x = _de("MODIS", volcan)
    if x is None:
        return None
    if not (_entero(x) and 0 < x < N_MODIS and x % 2):
        raise ValueError(f"cajas_sensibles.MODIS de {volcan}: {x!r}; va un lado impar menor que {N_MODIS}")
    return x


def nombre_caja(c) -> str:
    return "caja_f{}_c{}_l{}".format(*c)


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
    """Nombres, en orden, de las reglas de S250 que rigen para una pasada. p: pipeline.profile o lo que da de_thresholds.

    «Rige» no es «cambió la cifra»: una pasada sin saturadas medida con el techo nuevo lleva la marca igual."""
    out = []
    if familia == "VIIRS375":
        if p.ENABLE_V375_SATURADAS_AL_TECHO and p.ENABLE_V375_TECHO_367K:
            out.append("v375_techo_367k")
        if p.ENABLE_V375_CAJA_PROPIA and caja_v375(volcan):
            out.append("v375_" + nombre_caja(caja_v375(volcan)))
        if p.ENABLE_V375_DIA_20_15 and dayflag == 1:
            out.append("v375_dia_20_15")
        if sin_corte_reflejo(p, familia, dayflag):
            out.append("v375_sin_corte_reflejo")
    elif familia == "MODIS":
        if banda32(p, familia, dayflag):
            out.append(f"modis_banda32_{banda32(p, familia, dayflag)}")
        if p.ENABLE_MODIS_CAJA_PROPIA and lado_modis(volcan):
            out.append(f"modis_caja_{lado_modis(volcan)}")
        if sin_corte_reflejo(p, familia, dayflag):
            out.append("modis_sin_corte_reflejo")
    return sorted(out)
