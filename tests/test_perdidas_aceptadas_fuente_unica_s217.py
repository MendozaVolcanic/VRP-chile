# -*- coding: utf-8 -*-
"""S217: las pérdidas de alertas de MIROVA que Nicolás aceptó una por una viven en un solo lugar, leído por las
vigilancias y por el audit semanal.

EL PROBLEMA. Hasta S216 había dos registros de la misma decisión: las pasadas juzgadas de las vigilancias (los JSON
`sombra_pasadas_juzgadas*.json` de la sombra de K, de la guardia MODIS y de la guardia VIIRS) y `PERDIDAS_ACEPTADAS` de
scripts/auto_audit_weekly.py, escrita a mano. El 2026-12-09 hubo que escribir Chillán dos veces (#1216 y #1232), y la
lección de S207 fue que una anotación llegó a uno y no al otro. Si alguien agrega a uno y olvida el otro, una vigilancia
vuelve a avisar lo ya decidido o, peor, una deja de avisar algo que el otro registro no aceptó.

LO QUE SE MIDIÓ ANTES DE UNIR (D:/vrp-trabajo/temporales/s217/perdidas/antes.json): el audit aceptaba 6 pasadas y la
unión de los tres JSON tenía las mismas 6, con el mismo VRP aceptado, ninguna en dos archivos. La semántica del audit no
cambia: una clave aceptada deja de valer si MIROVA hoy dice más VRP que el aceptado (`perdida_aceptada_vigente`); la de
las vigilancias (`vigilancia_sombra.juzgada`) agrega que una no protegida que pasa a protegida reabre, lo que en el audit
ya cubre el VRP (sólo mira protegidas).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el registro viejo? Sí: el módulo `perdidas_aceptadas` no existía, y
la prueba de que no haya una lista literal en el audit atrapa la vuelta de la segunda lista. (2) ¿Puede dar distinto de
cero? Las mutaciones sobre copias de los JSON (quitar una entrada, cambiar su sensor, agregar una) cambian a la vez lo
que aceptan el audit y la vigilancia; si uno de los dos dejara de leer la fuente, la prueba lo ve.
"""
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

try:  # con el registro viejo el módulo no existe: las pruebas fallan una por una, no en la colección
    import perdidas_aceptadas as pa  # noqa: E402
except ModuleNotFoundError:
    pa = None
import scripts.auto_audit_weekly as aw  # noqa: E402
import vigilancia_guardia_modis as vgm  # noqa: E402
import vigilancia_guardia_viirs as vgv  # noqa: E402
import vigilancia_sombra as vs  # noqa: E402

# Lo que el audit aceptaba antes de unir (antes.json): clave y VRP aceptado.
ACEPTADAS_S216 = {
    ("PuyehueCordonCaulle", "VIIRS750", "2026-10-10 05:54"): 1.19,
    ("Chaiten", "MODIS", "2026-11-19 02:30"): 1.07,
    ("NevadosDeChillan", "MODIS", "2026-11-13 12:55"): 10.26,
    ("NevadosDeChillan", "MODIS", "2026-11-29 21:50"): 3.46,
    ("NevadosDeChillan", "MODIS", "2026-11-30 20:50"): 8.17,
    ("NevadosDeChillan", "MODIS", "2026-12-06 21:20"): 8.14,
}
CHILLAN = ("NevadosDeChillan", "MODIS", "2026-12-06 21:20")


def test_las_vigilancias_leen_los_archivos_del_modulo():
    """Las rutas se declaran una vez: si una vigilancia apuntara a otro archivo, el audit no vería sus juzgadas."""
    assert vs.JUZGADAS == pa.JUZGADAS_SOMBRA_K
    assert vgm.JUZGADAS == pa.JUZGADAS_GUARDIA_MODIS
    assert vgv.JUZGADAS == pa.JUZGADAS_GUARDIA_VIIRS
    assert set(pa.FUENTES) == {pa.JUZGADAS_SOMBRA_K, pa.JUZGADAS_GUARDIA_MODIS, pa.JUZGADAS_GUARDIA_VIIRS}


def test_el_audit_acepta_lo_mismo_que_antes():
    assert aw.PERDIDAS_ACEPTADAS_VRP == ACEPTADAS_S216
    assert set(aw.PERDIDAS_ACEPTADAS) == set(ACEPTADAS_S216)


def test_el_audit_acepta_exactamente_las_juzgadas():
    union = {}
    for ruta in pa.FUENTES:
        for k, j in vs.leer_juzgadas(ruta).items():
            assert k not in union, f"{k} juzgada en dos archivos"
            union[k] = j["vrp_mirova_mw"]
    assert aw.PERDIDAS_ACEPTADAS_VRP == union


def test_cada_perdida_aceptada_tiene_motivo_con_su_issue():
    for k, motivo in aw.PERDIDAS_ACEPTADAS.items():
        assert re.search(r"#\d{3,}", motivo), (k, motivo)


def test_el_audit_no_tiene_una_lista_propia():
    """Volver a escribir la lista a mano en el audit es justo lo que esta prueba impide (frontera de línea, A92)."""
    fuente = (ROOT / "scripts" / "auto_audit_weekly.py").read_text(encoding="utf-8")
    assert not re.search(r"^PERDIDAS_ACEPTADAS(?:_VRP)?\s*=\s*\{", fuente, re.M)
    assert not re.search(r'^\s*\("[A-Za-z]+", "(?:MODIS|VIIRS375|VIIRS750)", "\d{4}-\d{2}-\d{2} \d{2}:\d{2}"\)\s*:',
                         fuente, re.M)


# ── Mutaciones sobre copias de los JSON: una sola edición llega a los dos lectores.
@pytest.fixture
def copias(tmp_path):
    rutas = []
    for i, r in enumerate(pa.FUENTES):
        dst = tmp_path / f"{i}_{Path(r).name}"
        shutil.copy(r, dst)
        rutas.append(str(dst))
    return rutas


def _editar(ruta, f):
    d = json.loads(Path(ruta).read_text(encoding="utf-8"))
    f(d["pasadas"])
    Path(ruta).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


def _ambos(rutas):
    motivos, vrp = pa.aceptadas(rutas)
    vig = {}
    for r in rutas:
        vig.update(vs.leer_juzgadas(r))
    assert set(motivos) == set(vrp)
    return vrp, {k: j["vrp_mirova_mw"] for k, j in vig.items()}


def test_copias_sin_mutar_dan_lo_de_hoy(copias):
    audit, vig = _ambos(copias)
    assert audit == vig == ACEPTADAS_S216


def test_quitar_una_entrada_la_saca_de_los_dos(copias):
    modis = copias[pa.FUENTES.index(pa.JUZGADAS_GUARDIA_MODIS)]
    _editar(modis, lambda ps: ps.remove(next(p for p in ps if (p["volcano"], p["sensor"], p["fecha_utc"]) == CHILLAN)))
    audit, vig = _ambos(copias)
    assert CHILLAN not in audit and CHILLAN not in vig
    assert audit == vig == {k: v for k, v in ACEPTADAS_S216.items() if k != CHILLAN}


def test_cambiar_el_sensor_cambia_la_clave_en_los_dos(copias):
    modis = copias[pa.FUENTES.index(pa.JUZGADAS_GUARDIA_MODIS)]

    def a_viirs(ps):
        next(p for p in ps if (p["volcano"], p["sensor"], p["fecha_utc"]) == CHILLAN)["sensor"] = "VIIRS375"
    _editar(modis, a_viirs)
    audit, vig = _ambos(copias)
    otro = ("NevadosDeChillan", "VIIRS375", "2026-12-06 21:20")
    assert CHILLAN not in audit and otro in audit
    assert audit == vig


def test_agregar_una_entrada_la_acepta_en_los_dos(copias):
    viirs = copias[pa.FUENTES.index(pa.JUZGADAS_GUARDIA_VIIRS)]
    nueva = {"volcano": "Villarrica", "sensor": "VIIRS375", "fecha_utc": "2026-12-01 06:00", "vrp_mirova_mw": 2.5,
             "protegida": True, "decision": "prueba", "quien": "prueba", "fecha_decision": "2026-12-10",
             "evidencia": "issue #9999"}
    _editar(viirs, lambda ps: ps.append(nueva))
    audit, vig = _ambos(copias)
    k = ("Villarrica", "VIIRS375", "2026-12-01 06:00")
    assert audit[k] == vig[k] == 2.5
    motivos, _ = pa.aceptadas(copias)
    assert "#9999" in motivos[k]


def test_cambiar_el_vrp_aceptado_llega_al_audit(copias):
    modis = copias[pa.FUENTES.index(pa.JUZGADAS_GUARDIA_MODIS)]

    def menos(ps):
        next(p for p in ps if (p["volcano"], p["sensor"], p["fecha_utc"]) == CHILLAN)["vrp_mirova_mw"] = 5.0
    _editar(modis, menos)
    audit, vig = _ambos(copias)
    assert audit[CHILLAN] == vig[CHILLAN] == 5.0


def test_una_entrada_mal_escrita_hace_caer_al_audit(copias):
    """Igual que la vigilancia (leer_juzgadas): una aceptada que no calza con ninguna pasada no se ignora en silencio."""
    modis = copias[pa.FUENTES.index(pa.JUZGADAS_GUARDIA_MODIS)]

    def mala(ps):
        ps[0]["fecha_utc"] = "2026-11-19T02:30"
    _editar(modis, mala)
    with pytest.raises(ValueError):
        pa.aceptadas(copias)
