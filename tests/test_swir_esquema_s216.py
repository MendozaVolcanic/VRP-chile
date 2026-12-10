"""El esquema versionado (`docs/SWIR_ESQUEMA.md`) y el código que escribe `data/swir/` no se separan (S216).

POR QUÉ. La página `frontend/swir.html` se escribe contra el documento, y el registro lo escribe el código. Si el
detector agrega o renombra un campo o una advertencia sin tocar el documento, la página lo muestra mal (por ejemplo
un «sin dato» como cero). Esta prueba arma un registro real con `swir/correr.procesar` sobre una escena sintética y
exige que cada campo esté en el documento, y que el vocabulario de advertencias del piso B sea el mismo en el código y
en el documento.
"""
from pathlib import Path
import re

from swir import correr as C

ROOT = Path(__file__).resolve().parents[1]
DOC = (ROOT / "docs" / "SWIR_ESQUEMA.md").read_text(encoding="utf-8")


def _seccion(titulo):
    m = re.search(rf"^##+ {re.escape(titulo)}.*?(?=^## |\Z)", DOC, flags=re.M | re.S)
    assert m, titulo
    return m.group(0)


def _campos_documentados(texto):
    """Nombres entre comillas invertidas de la primera columna de cada fila de tabla."""
    campos = set()
    for linea in texto.splitlines():
        if linea.startswith("| `"):
            campos |= set(re.findall(r"`([a-z0-9_]+)`", linea.split("|")[1]))
    return campos


def _registro(sensor="MSI"):
    from test_swir_correr_s216 import _escena, VOLCAN, S2_ID, L8_T1  # escena sintética de la prueba del orquestador
    return C.procesar(_escena(S2_ID if sensor == "MSI" else L8_T1, sensor=sensor), VOLCAN)


def test_campos_de_la_escena_documentados():
    reg = _registro()
    doc = _campos_documentados(_seccion("Escena"))
    assert set(reg) <= doc, set(reg) - doc


def test_campos_del_piso_a_documentados():
    a = _registro()["piso_a"]
    doc = _campos_documentados(_seccion("Bloque `piso_a`"))
    assert set(a) <= doc, set(a) - doc


def test_campos_del_piso_b_documentados():
    b = _registro()["piso_b"]
    doc = _campos_documentados(_seccion("Bloque `piso_b`"))
    assert set(b) <= doc, set(b) - doc


def test_vocabulario_de_advertencias_igual_en_codigo_y_documento():
    codigo = (ROOT / "swir" / "detector_piso_b.py").read_text(encoding="utf-8")
    en_codigo = set(re.findall(r'advertencias\.add\("([a-z0-9_]+)"', codigo))
    for m in re.finditer(r'advertencias\.add\(\s*"([a-z0-9_]+)"\s+if .*? else\s+"([a-z0-9_]+)"\s*\)', codigo):
        en_codigo |= {m.group(1), m.group(2)}
    assert len(en_codigo) >= 10, en_codigo  # control: el patrón encuentra el vocabulario
    tabla = _seccion("Vocabulario de advertencias del piso B")
    en_doc = set(re.findall(r"^\| `([a-z0-9_]+)`", tabla, flags=re.M))
    assert en_codigo == en_doc, (en_codigo - en_doc, en_doc - en_codigo)


def _fila(seccion, campo):
    filas = [l for l in _seccion(seccion).splitlines() if l.startswith("| `") and f"`{campo}`" in l.split("|")[1]]
    assert len(filas) == 1, (seccion, campo, filas)
    return filas[0]


def test_campos_del_piso_b_que_pueden_ser_null_lo_dicen():
    # S217, R14FAB-111 (decisión 5 del acta de la ronda 14): `n_pix_dudosos_planck` sale null cuando las bandas SWIR
    # no se midieron y la fila no lo decía; la página lee el documento y un null leído como 0 sería «se midió y no hay
    # reflejo». Cada campo que el código deja en null en un registro real tiene que decir `null` en su fila.
    from test_swir_correr_s216 import _escena, VOLCAN, S2_ID
    sin_rad = _escena(S2_ID)
    sin_rad.rad_nir = None  # el lector no entregó radiancia: el piso B no se mide
    sin_fondo = _escena(S2_ID)
    sin_fondo.valido[:] = False
    sin_fondo.valido[10, 10] = True  # sólo el candidato es válido: no hay fondo para μ y σ
    nulos = set()
    for esc in (sin_rad, sin_fondo):
        b = C.procesar(esc, VOLCAN)["piso_b"]
        assert b is not None
        nulos |= {k for k, v in b.items() if v is None}
    assert "n_pix_dudosos_planck" in nulos, "control: el instrumento tiene que producir el null que se busca"
    for campo in sorted(nulos):
        assert "`null`" in _fila("Bloque `piso_b`", campo), campo


def test_fila_de_calidad_dice_redondeo_hacia_arriba_y_cirro():
    # S217, R14FAB-104 y R14FAB-105 (decisiones 3 y 4 del acta de la ronda 14).
    fila = _fila("Escena", "calidad")
    assert "hacia arriba" in fila and "cirro" in fila and "bit 2" in fila
