# -*- coding: utf-8 -*-
"""S223, parte 7 de #1337 (opción 3, aprobada por Nicolás el 2026-12-13): en una pasada VIIRS 375 con muestras I04
saturadas que entraron con el tope de escala del canal, el tablero muestra sólo la cifra publicada con un rótulo, y la
cifra con el valor del archivo pasa al globo como el mínimo seguro.

POR QUÉ. Un foco muy caliente satura el canal I4 (3,74 µm): el detector llega a su cuenta máxima y el calor real queda
sin medir. El archivo de NASA guarda la cuenta saturada (unos 357 K): la potencia con ese valor es lo único seguro, un
mínimo. Producción usa en esas muestras el tope de la escala informada (4,65933), que no es medición ni cota pero
reproduce la cifra de MIROVA (D38). Hasta aquí el tablero mostraba las dos cifras a la vista («publicada 116.74 MW con
el techo del sensor (no es una medición); con el valor del archivo, 43.66 MW ...»), lo que confundía. Ahora: a la vista,
la cifra publicada con «sensor saturado: cifra con el tope de escala, como MIROVA; no es una medición y puede quedar sobre
o bajo el calor real»; en el globo, en cuántos píxeles saturó, que el calor fue al menos la cifra del archivo, que la
mostrada usa el tope de escala, lo que publicó MIROVA para esa pasada (sólo donde la vista ya empareja la referencia: la
página principal) y los topes de cada sensor según D38, D21 y D24. Sólo display: no cambia ninguna cifra publicada.

QUÉ FIJA, con node sobre frontend/crater_no_medido.js y funciones reales de index.html, mosaico.html y diario.html:
(1) el texto visible es el rótulo exacto y no lleva la cifra del archivo; el globo lleva el mínimo, el tope, los topes de
    los sensores y la cifra de MIROVA sólo si el record la trae emparejada;
(2) los casos 0,0 (sin alerta con el valor del archivo), null (no se pudo calcular) y sin el campo tienen texto propio;
(3) la saturada sin tope (record anterior a #1279) sigue diciendo que la potencia es un mínimo;
(4) index guarda la cifra de MIROVA de la misma pasada (±120 s, la misma regla de la columna MIROVA) y la tarjeta, el
    mosaico y el diario dejan de mostrar la cifra del archivo;
(5) el modal «Acerca de» explica los topes con las cifras del catálogo;
(6) sin guion largo ni medio, sin voseo, sin la palabra vetada y sin comillas dobles en los textos (van en atributos).

DATOS. Nevados de Chillán 2026-12-03 19:42 UTC VIIRS NOAA-21: vrp_mw 116,736 MW con el tope, 43,663 con el valor del
archivo, 2 píxeles saturados en el cráter; MIROVA 113,55 (D38 de docs/MIROVA_DIVERGENCES.md y data/mirova/ publicado).
Los casos 0,0, null, sin campo y sin MIROVA son sintéticos sobre el mismo record.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra a91b32ece (la cifra del archivo a la vista,
sin MIROVA ni topes en el globo) fallan todas las de (1), (4) y (5). (2) ¿Y si la carga muriera? `_node` exige
returncode 0 y cada función se extrae del texto real: si no está, la prueba cae.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
INDEX = FRONT / "index.html"
MOSAICO = FRONT / "mosaico.html"
DIARIO = FRONT / "diario.html"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="se prueba con node")

ROTULO = ("sensor saturado: cifra con el tope de escala, como MIROVA; no es una medición y puede quedar sobre o bajo el "
          "calor real")


def _fuente(src, nombre):
    m = re.search(r"(?<![A-Za-z0-9_.])function\s+" + re.escape(nombre) + r"\s*\(", src)
    if not m:
        raise AssertionError("no encontré la función " + nombre)
    i = src.index("{", m.end())
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def _req(nombre, var):
    return "const " + var + " = require(" + json.dumps(str(FRONT / nombre)) + ");\n"


def _node(js, datos=None):
    r = subprocess.run(["node", "-e", "'use strict';\nconst DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
                        + _req("crater_no_medido.js", "C") + js],
                       input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


D0 = {"motivo_vacio": None, "roi": "c13_crater", "crater_sin_posicion": False, "px_mir_invalido_crater": 0,
      "px_saturados_crater": 0, "px_bowtie_crater": 0, "px_mir_hueco_crater": 0, "px_tir_hueco_crater": 0,
      "px_saturados_al_techo": 0, "px_saturados_radio_km": 3.447}


def _chillan(mirova=113.55, **diag):
    r = {"sensor": "VIIRS_NOAA21", "datetime_utc": "2026-12-03 19:42", "via_codigo_mirova": True, "vrp_mw": 116.736,
         "distance_class": "summit", "_diurna": True,
         "diag_codigo_mirova": dict(D0, px_saturados_crater=2, px_saturados_al_techo=2, **diag)}
    if mirova is not None:
        r["_mirova_confirmed"] = True
        r["_mirova_vrp_mw"] = mirova
    return r


REAL = _chillan(vrp_mw_valor_archivo=43.663)
SIN_MIROVA = _chillan(mirova=None, vrp_mw_valor_archivo=43.663)
NO_CONFIRMADA = dict(_chillan(vrp_mw_valor_archivo=43.663), _mirova_confirmed=False)
CERO = _chillan(vrp_mw_valor_archivo=0.0)
NULO = _chillan(vrp_mw_valor_archivo=None)
SIN_CAMPO = _chillan()
UNO = dict(_chillan(vrp_mw_valor_archivo=20.0), diag_codigo_mirova=dict(D0, px_saturados_crater=1,
                                                                         px_saturados_al_techo=1,
                                                                         vrp_mw_valor_archivo=20.0))
SIN_TOPE = dict(REAL, diag_codigo_mirova={k: v for k, v in REAL["diag_codigo_mirova"].items()
                                          if k not in ("px_saturados_al_techo", "vrp_mw_valor_archivo")})
HUECO_Y_TOPE = _chillan(vrp_mw_valor_archivo=43.663, px_mir_hueco_crater=1)

MODULO = """
const out = {};
for (const k of Object.keys(DATOS)) {
  const m = C.craterNoMedido(DATOS[k]);
  out[k] = {texto: C.textoCrater(m), title: C.tituloCrater(m), st: C.textoCrater(C.saturadaAlTecho(m)),
            stTitle: C.tituloCrater(C.saturadaAlTecho(m))};
}
process.stdout.write(JSON.stringify(out));"""


def _modulo():
    return _node(MODULO, {"real": REAL, "sinMirova": SIN_MIROVA, "noConf": NO_CONFIRMADA, "cero": CERO, "nulo": NULO,
                          "sinCampo": SIN_CAMPO, "uno": UNO, "sinTope": SIN_TOPE, "hueco": HUECO_Y_TOPE})


# ── (1) texto visible y globo ─────────────────────────────────────────────────────────────────────────────────────

def test_visible_es_el_rotulo_sin_la_cifra_del_archivo():
    o = _modulo()
    for k in ("real", "sinMirova", "noConf", "cero", "nulo", "sinCampo", "uno"):
        assert o[k]["texto"] == ROTULO, k
        assert o[k]["st"] == ROTULO, k                     # saturadaAlTecho (máximo de día) dice lo mismo
        assert "valor del archivo" not in o[k]["texto"] and "43.66" not in o[k]["texto"], k
    assert o["hueco"]["texto"] == "cráter no medido: MIR sin dato en 1 píxel; " + ROTULO


def test_globo_dice_pixeles_minimo_tope_y_mirova():
    t = _modulo()["real"]["title"]
    assert "se saturó en 2 píxeles del cráter" in t
    assert "al menos 43.66 MW" in t and "valor que guarda el archivo" in t and "mínimo seguro" in t
    assert "La cifra mostrada, 116.74 MW," in t and "tope de la escala" in t
    assert "no es una medición y puede quedar sobre o bajo el calor real" in t
    assert "MIROVA publicó 113.55 MW para esta pasada" in t
    assert t.index("al menos 43.66 MW") < t.index("La cifra mostrada")   # primero lo seguro
    u = _modulo()["uno"]["title"]
    assert "se saturó en 1 píxel del cráter" in u and "al menos 20.00 MW" in u and "ese píxel" in u


def test_globo_explica_los_topes_de_los_sensores_con_cifras_del_catalogo():
    t = _modulo()["real"]["title"]
    for s in ("357 K", "4,65933", "605,77", "banda 22", "banda 21", "500 K", "sin dato", "convención",
              "2026-12-09 19:30", "32,30", "31,57"):
        assert s in t, s


def test_mirova_solo_si_la_vista_la_trae_emparejada():
    o = _modulo()
    assert "MIROVA publicó" not in o["sinMirova"]["title"]
    assert "MIROVA publicó" not in o["noConf"]["title"]          # sin confirmación no se usa la cifra
    assert "MIROVA publicó 113.55 MW" in o["real"]["stTitle"]   # saturadaAlTecho la conserva


# ── (2) cero, null y sin el campo ────────────────────────────────────────────────────────────────────────────────

def test_cero_null_y_sin_campo():
    o = _modulo()
    assert "sin alerta" in o["cero"]["title"] and "al menos" not in o["cero"]["title"]
    assert "no dice que no haya calor" in o["cero"]["title"]
    assert "no se pudo calcular" in o["nulo"]["title"] and "al menos" not in o["nulo"]["title"]
    assert "al menos" not in o["sinCampo"]["title"] and "mínimo seguro" in o["sinCampo"]["title"]
    assert "La cifra mostrada usa" in o["sinCampo"]["title"]          # sin la cifra publicada que no se conoce


# ── (3) saturada sin tope ──────────────────────────────────────────────────────────────────────────────────────

def test_saturada_sin_tope_sigue_siendo_un_minimo():
    o = _modulo()["sinTope"]
    assert o["texto"] == "MIR saturada en 2 píxeles del cráter: la potencia puede ser mayor"
    assert "es un mínimo" in o["title"] and "tope de la escala" not in o["title"]
    assert "MIROVA publicó" not in o["title"]


# ── (4) vistas ───────────────────────────────────────────────────────────────────────────────────────────────────

def _previo_pareo():
    src = INDEX.read_text(encoding="utf-8")
    consts = "\n".join(re.findall(r"^const MIROVA_\w+\s*=[^;]+;", src, re.M))
    return consts + "\n" + "\n".join(_fuente(src, f) for f in ("parseUtcMs", "sensorGroup", "ourSensorBucket",
                                                               "mirovaSensorBucket",
                                                               "enrichWithMirovaConfirmation")) + "\n"


def test_index_guarda_la_cifra_de_mirova_de_la_misma_pasada():
    mir = [{"datetime_utc": "2026-12-03 19:42", "sensor": "VIIRS375", "VRP_MW": 113.55, "clasificacion": "Alto"},
           {"datetime_utc": "2026-12-03 18:00", "sensor": "VIIRS375", "VRP_MW": 2.5, "clasificacion": "Bajo"}]
    o = _node(_previo_pareo() + """
const recs = DATOS.recs.map(r => Object.assign({}, r));
enrichWithMirovaConfirmation(recs, DATOS.mir);
process.stdout.write(JSON.stringify(recs.map(r => [r._mirova_confirmed, r._mirova_vrp_mw])));""",
              {"recs": [{"datetime_utc": "2026-12-03 19:42", "sensor": "VIIRS_NOAA21"},
                        {"datetime_utc": "2026-12-03 19:00", "sensor": "VIIRS_NOAA20"},
                        {"datetime_utc": "2026-12-03 19:43", "sensor": "VIIRS_NOAA21_750"}], "mir": mir})
    assert o == [[True, 113.55], [False, None], [False, None]]   # otra pasada y otro sensor: sin cifra


def test_tarjeta_de_index_sin_la_cifra_del_archivo():
    src = INDEX.read_text(encoding="utf-8")
    previo = (_req("diurno.js", "DiurnoTablero") + "const CraterNoMedido = C;\n" + _req("etiqueta_sensor.js", "EtiquetaSensor")
              + "const Periodo = { filtrar: r => r, rotuloCorto: () => '30 d' };\n"
              + "const currentPeriodo = { dias: 30 };\nconst includeFarDistance = false;\n"
              + "const ETIQUETA_SENSOR = { MODIS: 'MODIS', VIIRS375: 'VIIRS 375', VIIRS750: 'VIIRS 750' };\n"
              + "function isThermalArtifact() { return false; }\nfunction isSensorVisible() { return true; }\n"
              + "function mirovaEqVrpDisplay(r) { return r.vrp_mw; }\n"
              + "function fmtLocalCL(s) { return String(s).slice(0, 16) + ' (Chile)'; }\n"
              + "\n".join(_fuente(src, f) for f in ("sensorGroup", "nombreSensor", "lineaMaxDiaTarjeta")) + "\n")
    o = _node(previo + "process.stdout.write(JSON.stringify(lineaMaxDiaTarjeta(DATOS, 5, null, null)));", [REAL])
    assert o["texto"] == "☀ máx. de día · 30 d: 116.74 MW el 2026-12-03 · ⊘ " + ROTULO
    assert "al menos 43.66 MW" in o["title"] and "MIROVA publicó 113.55 MW" in o["title"]
    assert "reflejo solar" in o["title"]


def test_mosaico_y_diario_sin_la_cifra_del_archivo_ni_la_de_mirova():
    mos, dia = MOSAICO.read_text(encoding="utf-8"), DIARIO.read_text(encoding="utf-8")
    previo = (_req("diurno.js", "DiurnoTablero") + "const CraterNoMedido = C;\n" + _req("etiqueta_sensor.js", "EtiquetaSensor")
              + "function esValorCensurado() { return false; }\n"
              + "\n".join(_fuente(mos, f) for f in ("fmtVRP", "fmtLocalCL", "etiquetaSensorMosaico", "nombreSensor",
                                                    "textoMaxDiaMosaico"))
              + "\n" + _fuente(dia, "textoMaxDiaDiario").replace("nombreSensor(", "EtiquetaSensor.nombre(") + "\n")
    rec = SIN_MIROVA   # mosaico y diario no emparejan la referencia: el record no trae _mirova_vrp_mw
    o = _node(previo + """
const m = textoMaxDiaMosaico({rec: DATOS, v: DATOS.vrp_mw}, null, null);
const d = textoMaxDiaDiario({rec: DATOS, v: DATOS.vrp_mw});
process.stdout.write(JSON.stringify({m, d}));""", rec)
    assert o["m"]["texto"].endswith(" · ⊘ " + ROTULO) and "43.66" not in o["m"]["texto"]
    assert o["d"]["texto"] == "☀ máx. de día: 116.74 MW · ⊘ " + ROTULO
    for x in (o["m"], o["d"]):
        assert "al menos 43.66 MW" in x["title"] and "MIROVA publicó" not in x["title"]
    # el minigráfico: la barra nocturna dice el rótulo y, en su globo, el mínimo
    assert "CraterNoMedido.textoMinimo(" in mos


# ── (5) Acerca de ──────────────────────────────────────────────────────────────────────────────────────────────────

def test_acerca_de_explica_los_topes():
    src = INDEX.read_text(encoding="utf-8")
    i = src.index('id="about-modal"')
    modal = src[i:src.index('id="about-desempeno"', i)]   # del inicio del modal a las métricas en vivo
    assert "Cuando el sensor se satura" in modal
    for s in ("357 K", "4,65933", "605,77", "banda 22", "banda 21", "500 K", "sin dato", "convención", "32,30",
              "31,57", "116,74", "43,66", "113,55"):
        assert s in modal, s


# ── (6) estilo ─────────────────────────────────────────────────────────────────────────────────────────────────────

def test_estilo_de_los_textos():
    o = _modulo()
    textos = [v for k in o for v in o[k].values()]
    src = (FRONT / "crater_no_medido.js").read_text(encoding="utf-8")
    for t in textos + [src]:
        assert "—" not in t and "–" not in t
        assert not re.search(r"\b(vos|tenés|podés|querés|sabés|mirá|fijate|probá)\b", t, re.I)
        assert not re.search(r"\bpico\b", t, re.I)
    for t in textos:
        assert '"' not in t
