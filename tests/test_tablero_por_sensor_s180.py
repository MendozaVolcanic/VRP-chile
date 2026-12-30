# -*- coding: utf-8 -*-
"""S180: el tablero por sensor (tarjeta mínima y página del volcán con pestañas MODIS, VIIRS 375, VIIRS 750 y
Combinado) cambia cómo se muestra, nunca qué se publica.

POR QUÉ. Tarea del 2026-11-11: que el tablero se pareciera al visualizador de MIROVA: una serie por sensor,
sin separar satélites, y una tarjeta con lo que decide. Es un cambio de presentación sobre un SDA en producción
(Resolución CPLT N°372): si al reorganizar la página se tocara un predicado de publicación, el operador vería otro
volcán sin que nada lo avise. Estas pruebas fijan que eso no pasó y que lo que se movió no se perdió.

QUÉ MIDE, y qué no:
- SÍ: que el cuerpo de cada predicado de publicación de las tres vistas es el mismo que en el tag
  `pre-s180-visualizador` (punta de main antes del rediseño), sin contar comentarios ni espacios. Si un cambio
  futuro toca un predicado A PROPÓSITO, se mueve el tag de referencia de esta prueba con su razón escrita.
- SÍ: que unir satélites no cambia ningún máximo diario (propiedad de toDailyMax, probada con node sobre el código
  real) y que las series se llaman como las busca cambio_detector.js.
- SÍ: que las líneas que salieron de la tarjeta siguen en la página del volcán, y que el enlace a MIROVA usa el GVP
  de volcanoes.yaml.
- NO: cómo se ve. Eso se verificó en navegador real (capturas en el PR).

Las dos preguntas del instrumento: (1) si un predicado cambiara, ¿fallaría? Sí, `test_control_un_cambio_se_nota`
mete un cambio y exige que la comparación lo vea. (2) ¿Y si la extracción estuviera muerta? Cada cuerpo extraído
tiene que existir y no estar vacío, y se exigen los predicados centrales en las tres vistas.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
TAG = "pre-s180-visualizador"
VISTAS = ["index.html", "diario.html", "mosaico.html"]
# Lo que decide qué se publica y cuánto vale (lista del encargo de S180 y sus auxiliares). latestDetection (index) y
# latestVRP (mosaico) sí cambiaron, sólo para devolver además el sensor: se vigilan aparte, por sus guardas.
PREDICADOS = ["mirovaEqVrp", "mirovaEqVrpCore", "mirovaEqVrpDisplay", "eqVrpDisplay", "f5CoreMagnitude",
              "isValidDetection", "isSummitDetection", "isThermalArtifact", "isCirrusArtifact",
              "isDiffuseFieldArtifact", "toDailyMax", "esAnclaHonesta", "esValorCensurado", "pixelesDelMarcador"]
# Cambios deliberados posteriores al tag, con su razón: el texto exacto (normalizado) que se agregó al cuerpo. La
# comparación lo quita antes de comparar y exige que siga ahí; cualquier otro cambio en el predicado sigue fallando.
# S180 (decisión de Nicolás, 2026-11-11): la vía «código MIROVA» queda fuera del Núcleo F5', que se hizo para el
# halo frío de K y recortaría la suma de todos los píxeles que hace MIROVA. Guard: tests/test_f5_no_recorta_via_s180.py
CAMBIOS_AUTORIZADOS = {
    "f5CoreMagnitude": 'if (r && typeof CambioDetector !== "undefined" && CambioDetector.esViaCodigoMirova(r)) return null;',
}
# S190 (H01, auditoría de Codex): el tope de 50.000 MW deja pasar el record que store.py conservó y marcó
# (`vrp_exceeds_sanity_cap`, BT creíble), para no mostrar en cero una erupción grande. No es un texto agregado sino una
# condición dentro de una línea existente: se declara como sustitución (texto del tag, texto de hoy), que la comparación
# aplica al cuerpo del tag antes de comparar. Si el cambio se pierde, el cuerpo de hoy deja de coincidir y falla.
# Guard: tests/test_tope_publicacion_s190.py
_MARCA = " && r.vrp_exceeds_sanity_cap !== true"
# S214 (auditoría S213): G-910, la potencia nunca negativa (`Math.max(0, ...)`) en las tres vistas; A-309, diario con el
# mismo orden y el mismo camino sin cúmulo que index y mosaico. Se aplican después de las de S190 (en orden).
# Guard: tests/test_predicado_diario_y_negativo_s214.py
_FB = "vfb > 50000" + _MARCA + " ? 0 : "
_CL = "vmw > 50000" + _MARCA + " ? 0 : "
SUSTITUCIONES_AUTORIZADAS = {
    "mirovaEqVrp": [("vfb > 50000 ? 0 : vfb", "vfb > 50000" + _MARCA + " ? 0 : vfb"),
                    ("vmw > 50000 ? 0 : vmw", "vmw > 50000" + _MARCA + " ? 0 : vmw"),
                    ("if (vmw > 50000) return 0;", "if (vmw > 50000" + _MARCA + ") return 0;"),
                    (_FB + "vfb", _FB + "Math.max(0, vfb)"),
                    (_CL + "vmw", _CL + "Math.max(0, vmw)"),
                    ('if (r.distance_class && r.distance_class !== "summit" && !includeFarDistance) return 0; '
                     "const pc = r.primary_cluster; if (!pc) return r.vrp_mw ?? 0;",
                     "if (!r.primary_cluster) { const vfb = r.vrp_mw ?? r.vrp_mir_mw ?? 0; return " + _FB +
                     'Math.max(0, vfb); } if (r.distance_class && r.distance_class !== "summit" && !includeFarDistance) '
                     "return 0; const pc = r.primary_cluster;"),
                    ("if (vmw > 50000" + _MARCA + ") return 0; return vmw;", "return " + _CL + "Math.max(0, vmw);")],
    "mirovaEqVrpCore": [("core > 50000 ? 0 : core", "core > 50000" + _MARCA + " ? 0 : core")],
}


def _fuente_tag(vista):
    r = subprocess.run(["git", "show", f"{TAG}:frontend/{vista}"], cwd=RAIZ, capture_output=True, text=True,
                       encoding="utf-8")
    if r.returncode != 0:
        pytest.skip(f"sin el tag {TAG} en este checkout")
    return r.stdout


def _cuerpo(src, nombre):
    """Cuerpo de `function nombre(...) {...}` (frontera de palabra, A92), sin comentarios `//` ni espacios de más."""
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    if not m:
        return None
    i = src.index("{", m.end())
    prof = 0
    for j in range(i, len(src)):
        if src[j] == "{":
            prof += 1
        elif src[j] == "}":
            prof -= 1
            if prof == 0:
                # comentario `//` sólo si no viene de un esquema de URL ni de un string ("https://...")
                cuerpo = re.sub(r"(?<![:\"'])//[^\n]*", "", src[i + 1:j])
                return re.sub(r"\s+", " ", cuerpo).strip()
    return None


def _diferencias(antes, ahora):
    """Predicados que existían en `antes` y en `ahora` desaparecieron o cambiaron de cuerpo; y los que se compararon."""
    malos, vistos = [], set()
    for nombre in PREDICADOS:
        c0 = _cuerpo(antes, nombre)
        if c0 is None:
            continue
        c1 = _cuerpo(ahora, nombre)
        for viejo, nuevo in SUSTITUCIONES_AUTORIZADAS.get(nombre, []):
            c0 = c0.replace(viejo, nuevo)
        extra = CAMBIOS_AUTORIZADOS.get(nombre)
        if c1 and extra and extra not in c0:
            if extra not in c1:
                malos.append(nombre + " perdió su cambio autorizado")
            c1 = re.sub(r"\s+", " ", c1.replace(extra, "", 1)).strip()
        if not c1:
            malos.append(nombre + " desapareció")
        elif c0 != c1:
            malos.append(nombre + " cambió")
        vistos.add(nombre)
    return malos, vistos


@pytest.mark.parametrize("vista", VISTAS)
def test_los_predicados_de_publicacion_no_cambiaron(vista):
    malos, vistos = _diferencias(_fuente_tag(vista), (RAIZ / "frontend" / vista).read_text(encoding="utf-8"))
    assert not malos, f"{vista}: {malos}"
    assert "isValidDetection" in vistos and "isThermalArtifact" in vistos, (vista, vistos)


@pytest.mark.parametrize("vista", VISTAS)
def test_control_un_cambio_se_nota(vista):
    """La misma comparación que arriba, contra el tag, sobre una copia con un predicado cambiado: tiene que fallar."""
    antes = _fuente_tag(vista)
    ahora = (RAIZ / "frontend" / vista).read_text(encoding="utf-8")
    mutado = re.sub(r"(function isValidDetection\([^{]*\{)", r"\1 if (Math.random() < 0) return false;", ahora,
                    count=1)
    assert mutado != ahora
    malos, _ = _diferencias(antes, mutado)
    assert malos == ["isValidDetection cambió"], malos


def _guardas(src, nombre):
    """Las líneas que deciden qué record entra (los `continue` y el valor), sin comentarios."""
    c = _cuerpo(src, nombre) or ""
    return [g.strip() for g in re.findall(r"if \([^;]*?\) continue;|const v = [^;]*;", c)]


# S193 (pasadas MODIS de día, issue #813): la última detección de la tarjeta elige el turno, nocturno por defecto, para
# que una lectura diurna (puede ser reflejo solar) no titule sin marca; la diurna se pide aparte (`diurnas = true`). Es
# una guarda agregada a propósito: se quita antes de comparar con el tag y se exige que siga ahí.
# Guard: tests/test_tablero_diurno_s193.py
GUARDA_TURNO_S193 = "if ((r._diurna === true) !== diurnas) continue;"


@pytest.mark.parametrize("vista,nombre", [("index.html", "latestDetection"), ("mosaico.html", "latestVRP")])
def test_la_ultima_deteccion_se_elige_igual(vista, nombre):
    # S253: el mosaico cuenta día y noche, así que su guarda de turno sólo aparta la noche cuando se pide el día.
    turno = "if (diurnas && r._diurna !== true) continue;" if vista == "mosaico.html" else GUARDA_TURNO_S193
    g0 = _guardas(_fuente_tag(vista), nombre)
    g1 = _guardas((RAIZ / "frontend" / vista).read_text(encoding="utf-8"), nombre)
    assert g1.count(turno) == 1, g1
    g1 = [g for g in g1 if g != turno]
    assert len(g0) >= 4 and g0 == g1, (g0, g1)


EQVRP = "isThermalArtifact(rec, innerKm) ? 0 : mirovaEqVrpDisplay(rec, innerKm, includeFarDistance)"


def test_eqvrp_de_la_pagina_y_del_minigrafico_son_el_mismo():
    """El minigráfico de la tarjeta usa una copia de la expresión de eqVrp de renderDetail (A102: vigilada aquí). S222: y
    la línea del máximo de día de la tarjeta (lineaMaxDiaTarjeta), que tiene que dar el mismo valor que las barras."""
    src = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")
    assert src.count("const eqVrp = (rec) => " + EQVRP + ";") == 3, "renderDetail, datosMiniGrafico y lineaMaxDiaTarjeta"
    assert "const eqVrp = (rec) => " + EQVRP + ";" in (_cuerpo(src, "lineaMaxDiaTarjeta") or "")
    assert EQVRP in _fuente_tag("index.html")
    assert "toDailyMax(" in (_cuerpo(src, "datosMiniGrafico") or "")


def test_series_una_por_sensor_con_el_nombre_que_busca_cambio_detector():
    cuerpo = _cuerpo((RAIZ / "frontend" / "index.html").read_text(encoding="utf-8"), "buildDatasets")
    etiquetas = re.findall(r'label:"([^"]+)"', cuerpo)
    propias = [e for e in etiquetas if not e.startswith("MIROVA")]
    assert propias == ["MODIS", "VIIRS 750m", "VIIRS 375m"], propias
    assert re.match(r"^MODIS", propias[0])
    assert re.match(r"^VIIRS\b.*750", propias[1]) and re.match(r"^VIIRS\b.*375", propias[2])
    assert not any(re.search(r"Terra|Aqua|SNPP|NOAA", e) for e in etiquetas), etiquetas
    js = (RAIZ / "frontend" / "cambio_detector.js").read_text(encoding="utf-8")
    assert "serie: /^MODIS/" in js and r"serie: /^VIIRS\b.*375/" in js and r"serie: /^VIIRS\b.*750/" in js


@pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")
def test_unir_satelites_no_cambia_ningun_maximo_diario(tmp_path):
    """Con el toDailyMax real de index.html: el máximo diario de la unión es el máximo de los máximos por satélite."""
    src = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")
    m = re.search(r"function toDailyMax\(", src)
    i = src.index("{", m.end())
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            break
    fn = src[m.start():j + 1]
    recs = []
    import random
    rnd = random.Random(180)
    for _ in range(400):
        d = f"2026-10-{rnd.randint(1, 28):02d} {rnd.randint(0, 23):02d}:{rnd.randint(0, 59):02d}"
        recs.append({"datetime_utc": d, "sensor": rnd.choice(["VIIRS_SNPP", "VIIRS_NOAA20", "VIIRS_NOAA21"]),
                     "v": rnd.choice([0, 0, rnd.random() * 50])})
    js = fn + """
const recs = %s; const g = r => r.v;
const union = new Map(toDailyMax(recs, g).map(p => [p.x, p.y]));
const porSat = new Map();
for (const s of ["VIIRS_SNPP", "VIIRS_NOAA20", "VIIRS_NOAA21"])
  for (const p of toDailyMax(recs.filter(r => r.sensor === s), g)) porSat.set(p.x, Math.max(porSat.get(p.x) ?? -1, p.y));
let malos = 0; for (const [x, y] of union) if (porSat.get(x) !== y) malos++;
process.stdout.write(JSON.stringify([union.size, porSat.size, malos]));
""" % json.dumps(recs)
    f = tmp_path / "t.js"
    f.write_text(js, encoding="utf-8")
    n_union, n_sat, malos = json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True,
                                                      check=True).stdout)
    assert n_union == n_sat > 20 and malos == 0


def test_lo_que_salio_de_la_tarjeta_sigue_en_la_pagina_del_volcan():
    src = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")
    tarjeta, plegado = _cuerpo(src, "buildCards"), _cuerpo(src, "filasUltimaLectura")
    # S215 (PR #1224): la fila «¿MIROVA publicó?» se arma en filaMirovaTarjeta, que filasUltimaLectura llama.
    plegado += _cuerpo(src, "filaMirovaTarjeta") if "filaMirovaTarjeta(det)" in plegado else ""
    for cls in ("vc-thermal", "vc-mirova", "vc-corr", "vc-distance"):
        assert f'"{cls}' not in tarjeta, f"{cls} sigue en la tarjeta"
        assert f'"{cls}' in plegado, f"{cls} se perdió: no está en filasUltimaLectura"
    assert '"vc-anom' not in tarjeta and '"vc-anom' in _cuerpo(src, "renderDetail")   # S241 (A3): al comienzo de la página del volcán
    assert "filasUltimaLectura(v, d)" in _cuerpo(src, "renderDetail")
    for f in ("datosMiniGrafico(", "monitoringFreshness(", "deteccionTitular("):
        assert f in tarjeta, f


def test_la_url_dice_el_volcan_abierto():
    src = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "escribirVolcanEnURL();" in _cuerpo(src, "renderDetail")
    assert 'q.set("volcano", currentVolcano.name)' in _cuerpo(src, "escribirVolcanEnURL")


def test_enlace_a_mirova_con_el_gvp_de_volcanoes_yaml():
    src = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")
    bloque = re.search(r"const MIROVA_VOLCANO_ID = \{(.*?)\};", src, re.S).group(1)
    ids = {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", bloque)}
    data = yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))
    vs = data["volcanoes"] if isinstance(data, dict) else data
    tier_a = {v["name"]: v["gvp_id"] for v in vs if v.get("mirova_monitored")}
    assert len(tier_a) == 11 and ids == tier_a
    # páginas comprobadas en mirovaweb.it el 2026-11-11: MOD, VIR (750), VIR375 y MIR (combinada)
    codigos = re.findall(r'mirova: "(\w+)"', src)
    assert codigos == ["MOD", "VIR375", "VIR", "MIR"], codigos
    assert '"https://www.mirovaweb.it/NRT/volcanoDetails_" + t.mirova + ".php?volcano_id=" + id' in src
