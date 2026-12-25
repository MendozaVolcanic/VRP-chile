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
# S237: las cuatro VIIRS diurnas de Chillán, límite aceptado (D39; tests/test_juzgadas_chillan_viirs_dia_s237.py).
ACEPTADAS_S237 = {
    ("NevadosDeChillan", "VIIRS750", "2026-10-24 18:12"): 8.41,
    ("NevadosDeChillan", "VIIRS375", "2026-11-04 18:48"): 4.4,
    ("NevadosDeChillan", "VIIRS750", "2026-11-18 18:42"): 3.36,
    ("NevadosDeChillan", "VIIRS375", "2026-11-28 18:54"): 3.58,
}
ACEPTADAS = {**ACEPTADAS_S216, **ACEPTADAS_S237}
CHILLAN = ("NevadosDeChillan", "MODIS", "2026-12-06 21:20")


def test_las_vigilancias_leen_los_archivos_del_modulo():
    """Las rutas se declaran una vez: si una vigilancia apuntara a otro archivo, el audit no vería sus juzgadas."""
    assert vs.JUZGADAS == pa.JUZGADAS_SOMBRA_K
    assert vgm.JUZGADAS == pa.JUZGADAS_GUARDIA_MODIS
    assert vgv.JUZGADAS == pa.JUZGADAS_GUARDIA_VIIRS
    assert set(pa.FUENTES) == {pa.JUZGADAS_SOMBRA_K, pa.JUZGADAS_GUARDIA_MODIS, pa.JUZGADAS_GUARDIA_VIIRS}


def test_el_audit_acepta_lo_mismo_que_antes():
    assert aw.PERDIDAS_ACEPTADAS_VRP == ACEPTADAS
    assert set(aw.PERDIDAS_ACEPTADAS) == set(ACEPTADAS)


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
    assert audit == vig == ACEPTADAS


def test_quitar_una_entrada_la_saca_de_los_dos(copias):
    modis = copias[pa.FUENTES.index(pa.JUZGADAS_GUARDIA_MODIS)]
    _editar(modis, lambda ps: ps.remove(next(p for p in ps if (p["volcano"], p["sensor"], p["fecha_utc"]) == CHILLAN)))
    audit, vig = _ambos(copias)
    assert CHILLAN not in audit and CHILLAN not in vig
    assert audit == vig == {k: v for k, v in ACEPTADAS.items() if k != CHILLAN}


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


# ── Verificador de #1269 (gravedad 2). auto_audit_weekly llama a pa.aceptadas() AL IMPORTARSE y las tres vigilancias
# lo importan: si el registro lanzara una excepción, una errata en un JSON apagaría el audit y las tres vigilancias a la
# vez. El registro nunca lanza: lo que no puede aceptar con seguridad NO se acepta (vuelve a ser flag, lo conservador)
# y deja un aviso que el audit imprime como ::warning:: en su corrida. La vigilancia dueña del archivo sigue cayendo
# con su propio lector estricto (vigilancia_sombra.leer_juzgadas), que es su aviso de siempre.
# ⚠️ S219 (A113; decisión 11 del bloque S219, Nicolás, 2026-12-11): la vigilancia YA NO CAE ante una entrada mal
# escrita o ambigua. Caer la dejaba ciega para todos los volcanes por una errata; ahora la salta con aviso
# (`juzgadas_saltadas`, issue «juzgada mal escrita» del workflow) y, como el audit, NO la acepta. Las pruebas de la
# vigilancia de abajo cambian de `pytest.raises(ValueError)` a «no se acepta y avisa»: lo que vigilan (una entrada mala
# nunca se acepta, con la misma regla que el audit) no se afloja. Detalle: tests/test_juzgadas_saltan_con_aviso_s219.py.
def _fila(volcano, sensor, fecha, vrp, motivo="x #1"):
    return {"volcano": volcano, "sensor": sensor, "fecha_utc": fecha, "vrp_mirova_mw": vrp, "protegida": True,
            "decision": "d", "quien": "q", "fecha_decision": "2026-12-10", "evidencia": "e", "motivo_audit": motivo}


def _archivo(tmp_path, nombre, pasadas):
    p = tmp_path / nombre
    p.write_text(json.dumps({"pasadas": pasadas}, ensure_ascii=False), encoding="utf-8")
    return str(p)


PCC = ("PuyehueCordonCaulle", "VIIRS750", "2026-10-10 05:54")


def test_una_entrada_mal_escrita_no_se_acepta_ni_hace_caer(copias):
    """Una aceptada que no calza con ninguna pasada no se ignora en silencio, pero tampoco tumba a nadie."""
    modis = copias[pa.FUENTES.index(pa.JUZGADAS_GUARDIA_MODIS)]

    def mala(ps):
        ps[0]["fecha_utc"] = "2026-11-19T02:30"
    _editar(modis, mala)
    motivos, vrp, avisos = pa.aceptadas_con_avisos(copias)
    assert ("Chaiten", "MODIS", "2026-11-19 02:30") not in vrp and len(vrp) == len(ACEPTADAS) - 1
    assert len(avisos) == 1 and "2026-11-19T02:30" in avisos[0]


@pytest.mark.parametrize("campo,valor", [("sensor", "VIIRS"), ("vrp_mirova_mw", True), ("vrp_mirova_mw", "1.19"),
                                         ("volcano", "")], ids=["sensor", "vrp_bool", "vrp_texto", "sin_volcan"])
def test_campos_invalidos_no_se_aceptan(tmp_path, campo, valor):
    f = _archivo(tmp_path, "a.json", [dict(_fila(*PCC, 1.19), **{campo: valor})])
    motivos, vrp, avisos = pa.aceptadas_con_avisos([f])
    assert vrp == {} and motivos == {} and len(avisos) == 1


# S217 (seguimiento del verificador de #1269): el JSON de Python escribe y lee Infinity y NaN. Una pérdida aceptada con
# VRP infinito taparía para siempre esa pasada (`vrp_hoy <= inf` es siempre verdadero): por grande que fuera lo que MIROVA
# dijera después, la vigilancia dejaría de avisar. NaN y negativos no taparían nada, pero tampoco son un VRP: se tratan
# igual, como entrada mal escrita (no se acepta y avisa).
@pytest.mark.parametrize("valor", [float("inf"), float("-inf"), float("nan"), -0.5],
                         ids=["infinito", "menos_infinito", "nan", "negativo"])
def test_vrp_no_finito_o_negativo_no_se_acepta_y_avisa(tmp_path, valor):
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, valor)])
    assert ("Infinity" in open(f, encoding="utf-8").read()) == (valor in (float("inf"), float("-inf")))
    motivos, vrp, avisos = pa.aceptadas_con_avisos([f])
    assert vrp == {} and motivos == {} and len(avisos) == 1 and "finito" in avisos[0]


def test_vrp_infinito_no_tapa_al_duplicado_finito(tmp_path):
    """Con el infinito fuera, la otra anotación de la misma pasada queda sola y sin aviso de duplicado."""
    a = _archivo(tmp_path, "a.json", [_fila(*PCC, float("inf"))])
    b = _archivo(tmp_path, "b.json", [_fila(*PCC, 1.19)])
    motivos, vrp, avisos = pa.aceptadas_con_avisos([a, b])
    assert vrp == {PCC: 1.19} and len(avisos) == 1 and "dos veces" not in avisos[0]


# Verificador de #1273. (a) Un entero JSON de 400 dígitos pasa el isinstance y `math.isfinite` lanzaba OverflowError,
# fuera de todo try: rompía el «nunca lanza» y, al importarse, apagaba el audit y las tres vigilancias. (b) 1e308 se
# aceptaba y en la práctica equivale a infinito. Tope físico VRP_MAX_MW = 1e6: el mayor VRP del consolidado de MIROVA
# (51.549 filas en origin/main el 2026-12-10) es 347,13 MW; un millón de MW sólo puede ser una errata.
@pytest.mark.parametrize("valor", [10 ** 400, 1e308, 2e6], ids=["entero_400_digitos", "1e308", "sobre_el_tope"])
def test_vrp_desbordado_o_sobre_el_tope_no_se_acepta_ni_hace_caer(tmp_path, valor):
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, valor)])
    motivos, vrp, avisos = pa.aceptadas_con_avisos([f])
    assert vrp == {} and motivos == {} and len(avisos) == 1


def test_vrp_en_el_tope_se_acepta(tmp_path):
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, pa.VRP_MAX_MW)])
    assert pa.aceptadas_con_avisos([f])[1] == {PCC: 1e6}


# Verificador de #1273, gravedad 3: el lector estricto de las vigilancias (vigilancia_sombra.leer_juzgadas, que usan
# las tres) aceptaba Infinity y NaN; `juzgada()` compara `vrp_hoy > vrp_juzgado + 1e-6`, falso con los dos, así que una
# pasada de 500 MW quedaba como juzgada y la vigilancia callaba. Ahora valida con la misma función que el audit
# (pa.vrp_valido) y, como ante toda entrada mal escrita, cae: el workflow abre el issue «el script falló».
# ⚠️ S219 (A113, decisión 11): ya no cae; la entrada se salta con aviso y no se acepta. Texto anterior de la prueba:
# `with pytest.raises(ValueError, match="vrp_mirova_mw"): vs.leer_juzgadas(f)`.
@pytest.mark.parametrize("valor", [float("inf"), float("nan"), -1.0, 10 ** 400, 2e6],
                         ids=["infinito", "nan", "negativo", "entero_400_digitos", "sobre_el_tope"])
def test_la_vigilancia_no_acepta_un_vrp_juzgado_invalido_y_avisa(tmp_path, valor):
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, valor)])
    saltadas = []
    assert vs.leer_juzgadas(f, saltadas) == {}
    assert len(saltadas) == 1 and "vrp_mirova_mw" in saltadas[0] and "no se acepta" in saltadas[0]


def test_la_vigilancia_lee_un_vrp_juzgado_valido_y_avisa_si_sube(tmp_path):
    """Control: una juzgada válida se lee y una pasada de 500 MW deja de estar cubierta."""
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.19)])
    juz = vs.leer_juzgadas(f)
    assert PCC in juz
    pasada = {"volcano": PCC[0], "sensor": PCC[1], "fecha_utc": PCC[2], "vrp_mirova_mw": 500.0, "protegida": True}
    assert vs.juzgada(dict(pasada, vrp_mirova_mw=1.0), juz) and not vs.juzgada(pasada, juz)


def test_los_dos_lectores_usan_la_misma_validacion(tmp_path, monkeypatch):
    """Una sola regla: si pa.vrp_valido rechaza, rechazan el audit y la vigilancia."""
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.19)])
    monkeypatch.setattr(pa, "vrp_valido", lambda v: None)
    assert pa.aceptadas_con_avisos([f])[1] == {}
    assert vs.leer_juzgadas(f, []) == {}      # S219: antes pytest.raises(ValueError); ahora no se acepta y avisa


def test_vrp_cero_se_acepta(tmp_path):
    """El borde: 0 MW es un VRP válido (cualquier VRP positivo de MIROVA vuelve a ser flag)."""
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, 0)])
    assert pa.aceptadas_con_avisos([f]) == ({PCC: "x #1"}, {PCC: 0.0}, [])


def test_duplicado_identico_se_acepta_una_vez_sin_aviso(tmp_path):
    a = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.19)])
    b = _archivo(tmp_path, "b.json", [_fila(*PCC, 1.19)])
    motivos, vrp, avisos = pa.aceptadas_con_avisos([a, b])
    assert vrp == {PCC: 1.19} and motivos == {PCC: "x #1"} and avisos == []


# R14FAB-101 (ronda 14 de Codex; acta aprobada por Nicolás el 2026-12-10, decisión 2). Hasta aquí una pasada anotada
# dos veces con VRP distinto se resolvía distinto en cada lector: el audit aceptaba el MENOR y avisaba, la vigilancia
# (un dict) se quedaba con la ÚLTIMA. Con 1 y 50 MW el audit volvía a dar flag a 10 MW y la vigilancia callaba
# (repro del verificador: D:/vrp-trabajo/temporales/s217/verif_r14/repro_p5.py). Ahora una sola regla
# (pa.misma_decision): una pasada repetida con VRP, motivo o «protegida» distintos es una entrada ambigua, como una mal
# escrita. El audit no la acepta (ninguna de sus anotaciones) y avisa; la vigilancia cae. Una anotación idéntica
# repetida se acepta una vez, sin aviso, en los dos. Reemplaza la regla «se acepta el VRP menor» del verificador de
# #1269. ⚠️ S219 (A113, decisión 11): la vigilancia ya no cae; tampoco acepta ninguna anotación de la pasada ambigua y
# avisa, igual que el audit.
@pytest.mark.parametrize("orden", ["menor_primero", "mayor_primero"])
def test_duplicado_con_vrp_distinto_no_se_acepta_y_avisa(tmp_path, orden):
    filas = [_fila(*PCC, 1.0), _fila(*PCC, 50.0)]
    if orden == "mayor_primero":
        filas.reverse()
    a = _archivo(tmp_path, "a.json", [filas[0]])
    b = _archivo(tmp_path, "b.json", [filas[1]])
    motivos, vrp, avisos = pa.aceptadas_con_avisos([a, b])
    assert vrp == {} and motivos == {}
    assert len(avisos) == 1 and "dos veces" in avisos[0] and "no se acepta" in avisos[0]


def test_duplicado_con_vrp_distinto_en_el_mismo_archivo_no_se_acepta(tmp_path):
    a = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.0), _fila(*PCC, 50.0)])
    motivos, vrp, avisos = pa.aceptadas_con_avisos([a])
    assert vrp == {} and len(avisos) == 1


def test_duplicado_con_motivo_distinto_no_se_acepta_y_avisa(tmp_path):
    a = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.19, "uno #1")])
    b = _archivo(tmp_path, "b.json", [_fila(*PCC, 1.19, "otro #2")])
    motivos, vrp, avisos = pa.aceptadas_con_avisos([a, b])
    assert vrp == {} and motivos == {} and len(avisos) == 1


@pytest.mark.parametrize("tercera", [1.0, 50.0, 7.0], ids=["igual_a_la_primera", "igual_a_la_segunda", "otra"])
def test_una_tercera_anotacion_no_rehabilita_el_conflicto_ni_hace_caer(tmp_path, tercera):
    rutas = [_archivo(tmp_path, f"{n}.json", [_fila(*PCC, v)]) for n, v in (("a", 1.0), ("b", 50.0), ("c", tercera))]
    motivos, vrp, avisos = pa.aceptadas_con_avisos(rutas)
    assert vrp == {} and motivos == {} and len(avisos) == 1


def test_el_conflicto_no_toca_a_otras_pasadas(tmp_path):
    chaiten = ("Chaiten", "MODIS", "2026-11-19 02:30")
    a = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.0), _fila(*chaiten, 1.07)])
    b = _archivo(tmp_path, "b.json", [_fila(*PCC, 50.0)])
    assert pa.aceptadas_con_avisos([a, b])[1] == {chaiten: 1.07}


def test_la_vigilancia_no_acepta_una_pasada_repetida_con_vrp_distinto(tmp_path):
    """El caso de Codex: 1 y 50 MW. Antes la vigilancia leía 50 (la última) y el audit 1 (la menor). S219: antes
    `pytest.raises(ValueError, match="dos veces")`; ahora ninguna de las dos se acepta y queda el aviso."""
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.0), _fila(*PCC, 50.0)])
    saltadas = []
    assert vs.leer_juzgadas(f, saltadas) == {}
    assert len(saltadas) == 1 and "dos veces" in saltadas[0]


@pytest.mark.parametrize("campo,valor", [("motivo_audit", "otro #2"), ("protegida", False)],
                         ids=["motivo", "protegida"])
def test_la_vigilancia_no_acepta_una_pasada_repetida_que_discrepa(tmp_path, campo, valor):
    # S219: antes `pytest.raises(ValueError, match="dos veces")`
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.19), dict(_fila(*PCC, 1.19), **{campo: valor})])
    saltadas = []
    assert vs.leer_juzgadas(f, saltadas) == {}
    assert len(saltadas) == 1 and "dos veces" in saltadas[0]


def test_la_vigilancia_lee_una_vez_un_duplicado_identico(tmp_path):
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.19), _fila(*PCC, 1.19)])
    juz = vs.leer_juzgadas(f)
    assert list(juz) == [PCC] and juz[PCC]["vrp_mirova_mw"] == 1.19


def test_los_dos_lectores_usan_la_misma_regla_de_duplicado(tmp_path, monkeypatch):
    """Una sola regla: si pa.misma_decision dice que dos anotaciones discrepan, discrepan para el audit y la vigilancia."""
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.19), _fila(*PCC, 1.19)])
    monkeypatch.setattr(pa, "misma_decision", lambda p, q: False)
    assert pa.aceptadas_con_avisos([f])[1] == {}
    assert vs.leer_juzgadas(f, []) == {}      # S219: antes pytest.raises(ValueError); ahora no se acepta y avisa


# R14FAB-103 (ronda 14 de Codex; acta aprobada por Nicolás el 2026-12-10, decisión 5). El formato se validaba sólo con
# una expresión regular: «2026-99-99 88:77» pasaba como aceptada sin aviso. Nunca calza con una pasada real (la alerta
# seguía como flag), pero el registro daba por aplicada una aceptación que no se aplicaba y nadie se enteraba de la
# errata. Ahora una sola regla (pa.fecha_valida, con el calendario de datetime.strptime): el audit no la acepta y
# avisa, la vigilancia cae. ⚠️ S219 (A113, decisión 11): la vigilancia ya no cae; tampoco la acepta y avisa.
FECHAS_IMPOSIBLES = ["2026-99-99 88:77", "2026-13-01 00:00", "2026-02-30 10:00", "2025-02-29 03:00",
                     "2026-12-10 24:00", "2026-12-10 12:60"]


@pytest.mark.parametrize("fecha", FECHAS_IMPOSIBLES)
def test_fecha_imposible_no_se_acepta_y_avisa(tmp_path, fecha):
    f = _archivo(tmp_path, "a.json", [_fila(PCC[0], PCC[1], fecha, 1.0)])
    motivos, vrp, avisos = pa.aceptadas_con_avisos([f])
    assert vrp == {} and motivos == {} and len(avisos) == 1 and fecha in avisos[0]


@pytest.mark.parametrize("fecha", FECHAS_IMPOSIBLES)
def test_la_vigilancia_no_acepta_una_fecha_imposible_y_avisa(tmp_path, fecha):
    # S219: antes `pytest.raises(ValueError, match="fecha_utc")`
    f = _archivo(tmp_path, "a.json", [_fila(PCC[0], PCC[1], fecha, 1.0)])
    saltadas = []
    assert vs.leer_juzgadas(f, saltadas) == {}
    assert len(saltadas) == 1 and "fecha_utc" in saltadas[0] and fecha in saltadas[0]


@pytest.mark.parametrize("fecha", ["2028-02-29 23:59", "2026-12-31 00:00", "2026-01-01 23:59"])
def test_control_fechas_validas_en_el_borde_se_aceptan(tmp_path, fecha):
    f = _archivo(tmp_path, "a.json", [_fila(PCC[0], PCC[1], fecha, 1.0)])
    clave = (PCC[0], PCC[1], fecha)
    assert pa.aceptadas_con_avisos([f]) == ({clave: "x #1"}, {clave: 1.0}, [])
    assert list(vs.leer_juzgadas(f)) == [clave]


@pytest.mark.parametrize("fecha", ["2026-1-05 03:04", "2026-01-05 3:04", "2026-01-05T03:04", "2026-01-05 03:04:00"])
def test_el_formato_sigue_siendo_estricto(tmp_path, fecha):
    """strptime acepta un dígito donde se esperan dos; el formato estricto de antes no se afloja."""
    f = _archivo(tmp_path, "a.json", [_fila(PCC[0], PCC[1], fecha, 1.0)])
    assert pa.aceptadas_con_avisos([f])[1] == {}
    saltadas = []                             # S219: antes pytest.raises(ValueError); ahora no se acepta y avisa
    assert vs.leer_juzgadas(f, saltadas) == {} and len(saltadas) == 1


def test_los_dos_lectores_usan_la_misma_regla_de_fecha(tmp_path, monkeypatch):
    f = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.19)])
    monkeypatch.setattr(pa, "fecha_valida", lambda s: False)
    assert pa.aceptadas_con_avisos([f])[1] == {}
    assert vs.leer_juzgadas(f, []) == {}      # S219: antes pytest.raises(ValueError); ahora no se acepta y avisa


def test_archivo_ausente_no_aporta_nada_y_avisa(copias, tmp_path):
    """Lo conservador: sin el archivo sus pérdidas vuelven a ser flag (más avisos, no menos) y nada se cae."""
    falta = str(tmp_path / "no_existe.json")
    rutas = [falta if r == copias[pa.FUENTES.index(pa.JUZGADAS_GUARDIA_MODIS)] else r for r in copias]
    motivos, vrp, avisos = pa.aceptadas_con_avisos(rutas)
    assert vrp == {PCC: 1.19, **ACEPTADAS_S237}
    assert len(avisos) == 1 and "no_existe.json" in avisos[0]


def test_archivo_ilegible_no_aporta_nada_y_avisa(tmp_path):
    malo = tmp_path / "malo.json"
    malo.write_text("{ no es json", encoding="utf-8")
    bueno = _archivo(tmp_path, "b.json", [_fila(*PCC, 1.19)])
    motivos, vrp, avisos = pa.aceptadas_con_avisos([str(malo), bueno])
    assert vrp == {PCC: 1.19} and len(avisos) == 1 and "malo.json" in avisos[0]


def test_aceptadas_devuelve_lo_mismo_sin_los_avisos(tmp_path):
    a = _archivo(tmp_path, "a.json", [_fila(*PCC, 1.19), dict(_fila(*PCC, 1.19), sensor="X")])
    assert pa.aceptadas([a]) == pa.aceptadas_con_avisos([a])[:2]


def test_el_audit_usa_la_lectura_que_no_cae_e_imprime_los_avisos():
    assert aw.AVISOS_PERDIDAS_ACEPTADAS == []   # hoy los archivos reales no dejan avisos
    fuente = (ROOT / "scripts" / "auto_audit_weekly.py").read_text(encoding="utf-8")
    assert re.search(r"^PERDIDAS_ACEPTADAS, PERDIDAS_ACEPTADAS_VRP, AVISOS_PERDIDAS_ACEPTADAS = "
                     r"pa\.aceptadas_con_avisos\(\)$", fuente, re.M)
    cuerpo_main = fuente[fuente.index("\ndef main():"):]
    assert "AVISOS_PERDIDAS_ACEPTADAS" in cuerpo_main and "::warning::" in cuerpo_main
