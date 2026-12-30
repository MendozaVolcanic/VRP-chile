# -*- coding: utf-8 -*-
"""S237: la vista con todas las series de un volcán (frontend/series.html, series.js, series_vista.js, vrp_publicado.js).

POR QUÉ. La página pone una serie sobre otra para que el turno compare fechas. Induciría a error si el VRP no fuera el de
la tarjeta, si una noche cubierta o sin medir se viera como tranquila, si dos magnitudes compartieran eje o si el OCR se
mezclara con la tabla de MIROVA. Cada prueba fija una de esas cosas.
"""
import importlib.util
import json
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"


def _mod(nombre, ruta):
    s = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


M = _mod("mosaico_s221_para_s237", "tests/test_mosaico_53_s221.py")
CASOS = _mod("serie_s229_para_s237", "tests/test_serie_json_s229.py")
SERIE = CASOS.S

FUNCIONES = ("derivarClaseSombra", "mirovaEqVrp", "_havKm", "f5CoreMagnitude", "mirovaEqVrpCore", "isCirrusArtifact",
             "isDiffuseFieldArtifact", "isThermalArtifact", "parseUtcMs", "eqVrpDisplay")
CONSTANTES = ("const RADIO_CUMBRE_SOMBRA_KM = ", "const USE_F5_CORE = ", "const F5_R_CORE_KM = ", "const F5_BT_EXT_K = ")


def _txt(nombre):
    return (FRONT / nombre).read_text(encoding="utf-8")


def _codigo(s):
    """El código sin comentarios de línea ni espacios sobrantes."""
    return "\n".join(x.strip() for x in re.sub(r"(?m)(?<!:)//.*$", "", s).splitlines() if x.strip())


def _js(cuerpo):
    req = "".join(f"const {n} = globalThis.{n} = require({json.dumps(str(FRONT / a))});\n" for n, a in (
        ("CraterNoMedido", "crater_no_medido.js"), ("CambioDetector", "cambio_detector.js"), ("DiurnoTablero", "diurno.js"),
        ("EtiquetaSensor", "etiqueta_sensor.js"), ("TarjetaGrafico", "tarjeta_grafico.js"), ("NubesTablero", "nubes.js"),
        ("NHIX", "experimental/nhi_extra.js"), ("Vrp", "vrp_publicado.js"), ("S", "series.js")))
    ayuda = """
const mod = inner => ({radio: inner, esDia: f => DiurnoTablero.esDiurna(f, -36.86, -71.37), vrp: r => Vrp.eqVrpDisplay(r, inner), familia: TarjetaGrafico.familia, crater: CraterNoMedido, nombre: EtiquetaSensor.nombre});
const sal = x => process.stdout.write(JSON.stringify(x));
const estados = p => Object.fromEntries(p.dias.map(x => [new Date(x.d).toISOString().slice(5, 10), x.e]));
"""
    return M._node(req + ayuda + cuerpo)


# ── El VRP es el de la tarjeta ───────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("f", FUNCIONES)
def test_el_criterio_de_publicacion_es_el_del_mosaico(f):
    assert _codigo(M._fuente(_txt("vrp_publicado.js"), f)) == _codigo(M._fuente(_txt("mosaico.html"), f))


@pytest.mark.parametrize("c", CONSTANTES)
def test_las_constantes_son_las_del_mosaico(c):
    valor = lambda s: re.search(re.escape(c) + r"([^;]+);", s).group(1)
    assert valor(_txt("vrp_publicado.js")) == valor(_txt("mosaico.html"))


def test_los_puntos_son_las_pasadas_del_grafico_de_la_tarjeta():
    # El gráfico de la tarjeta lo arma el propio mosaico.html (buildSparklineData) con los mismos records.
    recortados = [SERIE.liviano(r) for r in CASOS.CASOS]
    # S253: la tarjeta del mosaico suma la pasada de día (9,0); la página de series sigue siendo nocturna.
    tarjeta = sorted([p[0], p[1]] for p in CASOS._grafico(CASOS.CASOS)["pasadas"] if p[1] != 9.0)
    serie = _js("const R = %s; DiurnoTablero.marcar(R, -36.86, -71.37);"
                "sal(S.panelVrp(R, 'VIIRS 375', mod(5), []).puntos.concat(S.panelVrp(R, 'MODIS', mod(5), []).puntos,"
                "S.panelVrp(R, 'VIIRS 750', mod(5), []).puntos).map(p => [p.t, p.v]));" % json.dumps(recortados))
    assert len(tarjeta) == 7
    assert sorted(serie) == tarjeta


# ── No se midió, cubierto, se miró y no había nada ───────────────────────────────────────────────────────────

RECS = [
    {"datetime_utc": "2026-10-01 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 0},
    {"datetime_utc": "2026-10-02 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 0, "diag_codigo_mirova": {"motivo_vacio": "sin_mir"}},
    {"datetime_utc": "2026-10-03 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 0, "via_codigo_mirova": True,
     "diag_codigo_mirova": {"px_mir_hueco_crater": 3}},
    # 4 de octubre: sin record y con la búsqueda caída; 5 de octubre: sin record y sin explicación
    {"datetime_utc": "2026-10-06 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 0},
    {"datetime_utc": "2026-10-06 06:00", "sensor": "VIIRS_NOAA21", "vrp_mw": 0},
    {"datetime_utc": "2026-10-07 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 0},
    {"datetime_utc": "2026-10-07 06:00", "sensor": "VIIRS_NOAA21", "vrp_mw": 0},
    {"datetime_utc": "2026-10-08 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 0},
    {"datetime_utc": "2026-10-09 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 0.5, "distance_class": "summit", "via_codigo_mirova": True,
     "t_max_k": 283.15, "t_bg_k": 263.15, "primary_cluster": {"vrp_mw": 0.5, "centroid_dist_km": 0.4}},
    {"datetime_utc": "2026-10-10 18:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 9, "distance_class": "summit", "via_codigo_mirova": True,
     "t_max_k": 300, "primary_cluster": {"vrp_mw": 9, "centroid_dist_km": 0.4}},
    {"datetime_utc": "2026-10-11 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 7, "distance_class": "far", "via_codigo_mirova": True,
     "t_max_k": 330, "t_bg_k": 270, "primary_cluster": {"vrp_mw": 7, "centroid_dist_km": 18}},
]
FALTAS = [{"fecha": "2026-10-04", "plataforma": "VIIRS_NOAA20", "motivo": "busqueda_fallida"},
          {"fecha": "2026-10-05", "plataforma": "VIIRS_NOAA20_750", "motivo": "busqueda_fallida"},
          {"fecha": "2026-10-01", "plataforma": "VIIRS_NOAA21", "motivo": "busqueda_fallida"}]
PREP = "const R = %s, F = %s; DiurnoTablero.marcar(R, -36.86, -71.37); const p = S.panelVrp(R, 'VIIRS 375', mod(5), F);" % (
    json.dumps(RECS), json.dumps(FALTAS))


def test_cada_noche_dice_si_se_miro():
    e = _js(PREP + "sal(estados(p));")
    assert e["10-01"] == "nada"            # otra plataforma sin medir no borra lo que sí se midió
    assert e["10-02"] == "fallo" and e["10-03"] == "fallo"
    assert e["10-04"] == "fallo"           # NASA no respondió
    assert e["10-05"] == "sin_pasada"      # la falla de ese día es de VIIRS 750, no de 375
    assert e["10-09"] == "calor"
    assert e["10-10"] == "sin_pasada"      # la pasada de día no cuenta como noche mirada
    assert e["10-11"] == "lejos"           # hubo calor, aunque la tarjeta no lo publique


def test_calor_en_la_cumbre_de_una_pasada_lejana():
    lejana = lambda **k: dict({"datetime_utc": "2026-10-01 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 7, "distance_class": "far",
                               "via_codigo_mirova": True, "primary_cluster": {"vrp_mw": 7, "centroid_dist_km": 18}}, **k)
    pix = [{"dist_km": 18.0}, {"dist_km": 6.0, "dist_clase_km": 4.9}]
    entero, sin = lejana(anomaly_pixels=pix), lejana(anomaly_pixels=pix[:1])
    corto = SERIE.liviano(entero)
    assert corto["cumbre_km"] == 4.9 and "anomaly_pixels" not in corto
    assert "cumbre_km" not in SERIE.liviano(dict(entero, distance_class="summit"))
    r = _js("sal(%s.map(x => S.panelVrp([x], 'VIIRS 375', mod(5), []).dias[0].e));" % json.dumps(
        [entero, corto, sin, SERIE.liviano(sin), dict(entero, via_codigo_mirova=False), dict(entero, distance_class=None)]))
    assert r == ["cumbre", "cumbre", "lejos", "lejos", "lejos", "cumbre"]


def test_una_falla_de_las_ultimas_noches_se_ve():
    f = [{"fecha": "2026-10-13", "plataforma": "VIIRS_NOAA20", "motivo": "busqueda_fallida"},
         {"fecha": "2026-10-14", "plataforma": "VIIRS_NOAA20", "motivo": "pasadas_no_medidas", "pasadas": [{"minuto": "2026-10-14 05:00"}]},
         {"fecha": "2026-10-15", "plataforma": "VIIRS_NOAA20", "motivo": "pasadas_no_medidas", "pasadas": [{"minuto": "2026-10-15 18:00"}]}]
    r = _js(PREP + "const f = %s; sal([estados(S.panelVrp(R, 'VIIRS 375', mod(5), f)), estados(S.panelVrp([], 'VIIRS 375', mod(5), f))]);" % json.dumps(f))
    assert r[0]["10-13"] == "fallo" and r[0]["10-14"] == "fallo"
    assert "10-15" not in r[0]                       # la pasada de día no dice nada de la noche
    assert r[1] == {"10-13": "fallo", "10-14": "fallo"}


def test_la_pasada_lejana_de_mirova_manda_sobre_la_de_rutina():
    d = {"records": [], "pasadas_tabla": {"rutina": {"VIIRS": ["2026-10-05 05:00", "2026-10-06 05:00"]}, "fuera_radio": {"VIIRS375": ["2026-10-05 05:00"]}}}
    assert _js("sal(estados(S.panelMirova(%s, 'consolidado', () => false)));" % json.dumps(d)) == {"10-05": "lejos", "10-06": "nada"}


def test_una_cifra_con_reparo_lo_dice():
    b = {"datetime_utc": "2026-10-01 05:00", "sensor": "VIIRS_NOAA20", "vrp_mw": 29, "distance_class": "summit", "via_codigo_mirova": True, "t_max_k": 360,
         "t_bg_k": 270, "n_anomalous_pixels": 3, "primary_cluster": {"vrp_mw": 29, "centroid_dist_km": 0.4}}
    dg = [{"px_saturados_crater": 1, "px_saturados_al_techo": 1}, {"px_saturados_crater": 1}, {"alertados_sin_fondo": 1}, {"px_mir_hueco_crater": 1}, {"alertados_sin_fondo": 0}]
    r = _js("const l = %s; sal(l.map(x => [S.panelVrp([x], 'VIIRS 375', mod(5), []).puntos[0].aviso, S.panelTemperatura([x], mod(5)).puntos[0].aviso]));"
            % json.dumps([SERIE.liviano(dict(b, diag_codigo_mirova=dict({"motivo_vacio": None, "L_bk": 0.4}, **x))) for x in dg]))
    assert [x[0] for x in r] == ["sensor saturado: no es una medición", "sensor saturado: puede ser mayor", "fondo sin estimar: puede estar inflada", "parte del cráter sin medir", ""]
    assert all(a == b for a, b in r)
    t = _js("const p = {puntos: [{t: 0, v: 29, quien: 'X', aviso: 'sensor saturado: no es una medición'}], dias: [], desde: 0, ultima: 0}; sal(S.lectura({eje: 'mw', unidad: 'MW'}, p, 0).detalle);")
    assert t == "X, 00:00 UTC. ⊘ sensor saturado: no es una medición"


def test_una_pasada_sin_medir_junto_a_otra_medida_se_menciona():
    r = _js(PREP + "sal(p.dias.slice(0, 1).map(x => [x.e, x.txt]));")
    assert r == [["nada", "otra pasada de esa noche no se midió"]]


def test_cubierto_exige_nube_en_todas_las_pasadas():
    nube = "const N = {'10-01': [95], '10-06': [80, 100], '10-07': [95, 40], '10-08': [null], '10-09': [100]};" \
           "const v = {}; const en = t => { const k = new Date(t).toISOString().slice(5, 10); v[k] = v[k] || 0; const l = N[k]; return l ? l[v[k]++] : null; };"
    e = _js(PREP + nube + "p.dias = S.conNubes(p.dias, en, NubesTablero.UMBRAL_CUBIERTO); sal(estados(p));")
    assert e["10-01"] == "cubierto" and e["10-06"] == "cubierto"
    assert e["10-07"] == "nada"            # una pasada despejada tuvo oportunidad de ver
    assert e["10-08"] == "sin_nube"
    assert e["10-09"] == "calor"           # hubo calor: la nube no lo tapa
    assert e["10-02"] == "fallo"


def test_los_estados_se_ven_distintos():
    est = _js("sal(S.ESTADOS);")
    colores = [v["color"] for k, v in est.items() if k != "calor"]
    assert len(set(colores)) == len(colores)
    html = _txt("series.html")
    for k in est:
        assert f'data-estado="{k}"' in html, k + " sin leyenda"


def test_ningun_punto_se_une_con_el_siguiente():
    # Los trazos del dibujo son rayas verticales (piso a punto), nunca de una fecha a otra.
    v = _txt("series_vista.js")
    puntos = v[v.index("else for (const q of pts)"):v.index("if (def.banda) {")]
    assert re.findall(r"lineTo\(([^,]+),", puntos) == ["x"] and re.findall(r"moveTo\(([^,]+),", puntos) == ["x"]


# ── MIROVA: tabla y OCR separados ────────────────────────────────────────────────────────────────────────────

MIR = {"records": [
    {"datetime_utc": "2026-10-01 05:00", "sensor": "VIIRS375", "VRP_MW": 0.5, "source": "consolidado"},
    {"datetime_utc": "2026-10-01 05:00", "sensor": "VIIRS", "VRP_MW": 0.7, "source": "consolidado"},
    {"datetime_utc": "2026-10-02 05:00", "sensor": "MODIS", "VRP_MW": 9.0, "source": "ocr"},
    {"datetime_utc": "2026-10-03 18:00", "sensor": "MODIS", "VRP_MW": 30.0, "source": "consolidado", "dia": True},
    {"datetime_utc": "2026-10-04 18:00", "sensor": "MODIS", "VRP_MW": 40.0, "source": "consolidado"}],
    "pasadas_tabla": {"rutina": {"MODIS": ["2026-10-02 05:00", "2026-10-04 18:00"]}, "fuera_radio": {"VIIRS375": ["2026-10-05 05:00"]}}}


def test_la_tabla_y_el_ocr_no_se_mezclan():
    r = _js("const D = %s, dia = f => DiurnoTablero.esDiurna(f, -36.86, -71.37);"
            "const t = S.panelMirova(D, 'consolidado', dia), o = S.panelMirova(D, 'ocr', dia);"
            "sal({t: t.puntos.map(p => [p.s, p.v]), o: o.puntos.map(p => [p.s, p.v]), et: estados(t), no: o.dias.length});" % json.dumps(MIR))
    assert r["t"] == [["VIIRS 375", 0.5], ["VIIRS 750", 0.7]]
    assert r["o"] == [["MODIS", 9.0]]
    assert r["et"] == {"10-01": "calor", "10-02": "nada", "10-03": "sin_pasada", "10-04": "sin_pasada", "10-05": "lejos"}
    s = _js("sal(S.panelMirova({records: [{datetime_utc: '2026-10-02 05:00', sensor: 'VIIRS', VRP_MW: 17, distancia_km: null, source: 'ocr'},"
            "{datetime_utc: '2026-10-03 05:00', sensor: 'VIIRS', VRP_MW: 17, distancia_km: 0.7, source: 'ocr'}]}, 'ocr', () => false).puntos.map(p => [p.sinDist, p.quien]));")
    assert s == [[True, "MIROVA VIIRS 750 m, distancia desconocida"], [False, "MIROVA VIIRS 750 m"]]
    assert r["no"] == 0                    # el OCR sólo guarda alertas: no puede decir «se miró»


# ── Laboratorio ──────────────────────────────────────────────────────────────────────────────────────────────

def test_nhi_en_hectareas_y_con_sus_estados():
    t = lambda f, n, s="S2", pm=20.0, **k: dict({"fecha_utc": f"2026-10-{f}T14:30:00Z", "n_total": n, "sensor": s, "pixel_m": pm}, **k)
    s = {"tomas": [t("01", 25), t("02", 4, "L8", 30.0), t("03", 0, frac_area_brillante=0.5), t("04", 0, frac_area_brillante=0.49),
                   t("05", 0, nubes_escena_pct=51), t("06", 3, frac_area_brillante=0.9),
                   t("07", 0, frac_area_brillante=1.0), t("07", 0, "L9", 30.0, frac_area_brillante=0.0)]}
    r = _js("const p = S.panelNhi(%s, [{x: Date.parse('2026-10-08T12:00:00Z'), plataforma: 'Landsat 8', texto: 'x'}, {x: Date.parse('2026-10-01T12:00:00Z'), plataforma: 'Landsat 8', texto: 'x'}]);"
            "sal({p: p.puntos.map(q => [q.s, +q.v.toFixed(4)]), e: estados(p)});" % json.dumps(s))
    assert r["p"] == [["S2", 1.0], ["L", 0.36], ["S2", 0.12]]
    assert r["e"] == {"10-01": "calor", "10-02": "calor", "10-03": "cubierto", "10-04": "parcial", "10-05": "cubierto",
                      "10-06": "calor", "10-07": "nada", "10-08": "fallo"}


def test_la_regla_de_nube_del_nhi_es_la_del_visor():
    a, b = _txt("series.js"), _txt("experimental/nhi.js")
    f = lambda s: _codigo(re.search(r"function esNube\(t\) \{.*?\n\s*\}\n", s, re.S).group(0))
    assert f(a) == f(b)
    g = lambda s: _codigo(re.search(r"function pctTapado\(t\) \{.*?\n\s*\}\n", s, re.S).group(0))
    assert g(a) == g(b)
    linea = "const NUBE_PCT = 50, FRAC_705 = 0.5;"
    assert linea in a and linea in b


def test_luz_nocturna():
    t = lambda d, e, v=0.1: {"fecha_utc": f"2026-10-{d}T03:25:00Z", "plataforma": "landsat-8", "estado": e, "v": v}
    s = {"tomas": [t("01", "luz", 30.5), t("02", "sin_luz"), t("03", "tapado"), t("04", "revisar", 9), t("05", "sin_datos"), t("06", "luz_nube", 2), t("07", "otro")],
         "pendientes": [{"fecha": "2026-10-08"}]}
    r = _js("const p = S.panelNoche(%s); sal({p: p.puntos.map(q => q.v), e: estados(p)});" % json.dumps(s))
    assert r["p"] == [30.5, 2]
    assert r["e"] == {"10-01": "calor", "10-02": "nada", "10-03": "cubierto", "10-04": "fallo", "10-05": "fallo", "10-06": "calor",
                      "10-07": "fallo", "10-08": "fallo"}
    v = _js("const p = S.panelNoche(%s); sal(S.lectura({}, p, Date.parse('2026-10-04T00:00:00Z')).valor);" % json.dumps(s))
    assert v == "hay brillo por revisar"             # la toma se midió: no puede decir «no se midió»


def test_temperatura_solo_de_las_pasadas_que_publican():
    r = _js(PREP + "sal(S.panelTemperatura(R, mod(5)).puntos.map(p => [p.s, +p.v.toFixed(2), +p.v0.toFixed(2)]));")
    assert r == [["VIIRS 375", 10.0, -10.0]]      # ni la lejana (330 K) ni la de día


def test_el_comienzo_de_la_temperatura_es_la_primera_noche_mirada():
    # La primera temperatura es del 9 de octubre; antes se miró y no hubo calor: no es que la serie no existiera.
    assert _js(PREP + "sal(new Date(S.panelTemperatura(R, mod(5)).desde).toISOString().slice(0, 10));") == "2026-10-01"
    assert next(p for p in _catalogo("Villarrica", True)["paneles"] if p["id"] == "mocr")["inicio"] == "la primera alerta leída es del"


def test_la_serie_liviana_trae_el_fondo():
    assert SERIE.liviano(CASOS._r("2026-10-01 05:00"))["t_bg_k"] == 270.0


# ── Paneles, unidades y ejes ─────────────────────────────────────────────────────────────────────────────────

AREAS = [{"id": "a1", "volcan": "PuyehueCordonCaulle", "nombre": "Cordón Caulle, cráter"}, {"id": "a2", "volcan": "PuyehueCordonCaulle", "nombre": "Cordón Caulle, El Azufral"}]


def _catalogo(nombre, mirova):
    return _js("sal(S.catalogo(%s, %s));" % (json.dumps({"name": nombre, "hasMirova": mirova}), json.dumps(AREAS)))


def test_un_panel_por_serie_y_una_unidad_por_panel():
    c = _catalogo("PuyehueCordonCaulle", True)
    assert [p["id"] for p in c["paneles"]] == ["v375", "v750", "modis", "mtabla", "mocr", "temp", "nhi:a1", "nhi:a2", "nubes"]
    unidad = {}
    for p in c["paneles"]:
        assert p["fuente"] and p["unidad"]
        assert unidad.setdefault(p["eje"], p["unidad"]) == p["unidad"]
    assert len(set(unidad.values())) == len(unidad)


def test_laboratorio_rotulado_y_operacional_sin_rotulo():
    lab = {p["id"]: bool(p.get("lab")) for p in _catalogo("Villarrica", True)["paneles"]}
    assert lab == {"v375": False, "v750": False, "modis": False, "mtabla": False, "mocr": False, "temp": True, "noche": True, "nubes": False}
    assert "Laboratorio, no operacional" in _txt("series_vista.js")


def test_lo_que_no_existe_se_dice():
    c = _catalogo("Osorno", False)
    assert [p["id"] for p in c["paneles"]] == ["v375", "v750", "modis", "temp", "nubes"]
    assert "preliminar" in c["paneles"][0]["fuente"]
    t = " ".join(c["faltan"])
    for x in ("MIROVA no publica este volcán", "NHI", "Luz nocturna", "Térmico de Landsat"):
        assert x in t
    assert not any(x.startswith("NHI") for x in _catalogo("PuyehueCordonCaulle", True)["faltan"])


def test_lectura_de_una_fecha():
    r = _js(PREP + "const d = f => S.lectura({eje: 'mw', unidad: 'MW'}, p, Date.parse(f + 'T00:00:00Z'));"
            "const o = {puntos: p.puntos, dias: [], desde: p.desde, ultima: p.ultima};"
            "sal([d('2026-10-09'), d('2026-10-04'), d('2026-09-01'), d('2026-12-01'),"
            "S.lectura({eje: 'mw', unidad: 'MW', sinCelda: 'sin alerta leída'}, o, Date.parse('2026-12-01T00:00:00Z'))].map(x => x.valor + '|' + x.detalle));")
    assert r == ["0,50 MW|VIIRS NOAA-20 375 m, 05:00 UTC", "no se midió|la búsqueda en NASA no respondió",
                 "sin serie|la serie empieza el 1 oct 2026", "todavía sin dato|", "sin alerta leída|"]


def test_un_panel_sin_puntos_no_niega_el_calor_lejano():
    r = _js(PREP + "const T = f => Date.parse('2026-10-' + f + 'T00:00:00Z'), q = (a, b, banda = true) => S.textoQuieto({banda}, p, T(a), T(b));"
            "sal([q('01', '03'), q('10', '12'), q('20', '22'), q('01', '03', false), S.textoQuieto({banda: true}, {desde: null, dias: []}, 0, 1)]);")
    assert r == ["sin calor detectado en este período", "sin potencia publicada en este período", "sin datos en este período",
                 "sin puntos en este período", "sin datos"]


def test_los_paneles_en_mw_comparten_escala():
    r = _js("const e = l => S.ejeY({eje: 'mw'}, [{v: 1}], [1, 800], l, TarjetaGrafico); sal([e(true).max, e(false).max, S.ejeY({eje: 'ha'}, [{v: 2}], [800], true, TarjetaGrafico).max]);")
    assert r[0] >= 800 and r[1] >= 800 and r[2] < 5


@pytest.mark.parametrize("dias,ancho", [(7, 300), (30, 300), (180, 300), (365, 1300), (3650, 300), (3650, 1300)])
def test_marcas_de_fecha_caben_y_son_dias_redondos(dias, ancho):
    r = _js(f"const t1 = Date.parse('2026-12-25T00:00:00Z'); sal(S.marcasX(t1 - {dias} * S.DIA, t1, {ancho}).map(m => m.t));")
    assert 2 <= len(r) <= max(3, ancho // 60)
    assert all(t % 86400000 == 0 for t in r) and r == sorted(r)


# ── La página en marcha: series_vista.js con un navegador de mentira ─────────────────────────────────────────

PAGINA = r"""
const vm = require('vm'), fs = require('fs'), path = require('path');
const nada = new Proxy(function () {}, {get: (t, k) => k === 'measureText' ? () => ({width: 10}) : nada, set: () => true, apply: () => nada});
class El {
  constructor(tag) { Object.assign(this, {tag, hijos: [], style: {}, dataset: {}, textContent: '', clientWidth: 600, oye: {}, hidden: false, parentNode: {}}); }
  append(...x) { this.hijos.push(...x); } replaceChildren(...x) { this.hijos = x; } setAttribute() {} getContext() { return nada; }
  addEventListener(e, f) { this.oye[e] = f; }
}
function pagina(url, red, nubes) {
  const ids = {}, pedidos = [], urls = [], w = {devicePixelRatio: 1, addEventListener() {}, location: {pathname: '/series.html', search: url}};
  const document = {hidden: true, createElement: t => new El(t), getElementById: i => ids[i] || (ids[i] = new El(i)), querySelectorAll: () => [], addEventListener() {}};
  const sup = x => new Date(x).toISOString().slice(0, 16).replace('T', ' ');
  const fetch = async u => { pedidos.push(u); const r = await red(u, sup); if (!r) throw new Error('x'); return r === 404 ? {ok: false, status: 404} : {ok: true, json: async () => r}; };
  Object.assign(w, {window: w, document, fetch, history: {replaceState(a, b, u) { urls.push(u); }}, URLSearchParams, URL, AbortController, setTimeout, clearTimeout, console, Intl, Date});
  const c = vm.createContext(w);
  for (const f of ['volcanes', 'periodo', 'cambio_detector', 'diurno', 'pasada_partida', 'crater_no_medido', 'etiqueta_sensor', 'tarjeta_grafico', 'cobertura', 'nubes', 'experimental/nhi_extra', 'vrp_publicado', 'series'])
    vm.runInContext(fs.readFileSync(path.join(FRONT, f + '.js'), 'utf8'), c);
  w.document = document;
  if (nubes) w.NubesTablero.cargarAnio = nubes;
  vm.runInContext(fs.readFileSync(path.join(FRONT, 'series_vista.js'), 'utf8'), c);
  const texto = e => typeof e === 'string' ? e : e.textContent + e.hijos.map(texto).join('');
  return {ids, pedidos, urls, document, paneles: () => Object.fromEntries(ids.paneles.hijos.map(s => [texto(s.hijos[0].hijos[0].hijos[0]).split(' ').slice(0, 3).join(' '), s.hijos[1].textContent]))};
}
const espera = ms => new Promise(r => setTimeout(r, ms));
const base = (u, sup) => u.includes('indice.json') ? {areas: []} : u.includes('data/serie/') ? {records: [{datetime_utc: sup(Date.now() - 864e5).slice(0, 10) + ' 05:00', sensor: 'VIIRS_NOAA20', vrp_mw: 0}]}
  : u.includes('cobertura') ? {no_medidas: []} : u.includes('data/mirova/') ? {records: []} : 404;
"""


def _pagina(cuerpo):
    return M._node("const FRONT = %s;%s;(async () => {%s})().catch(e => { console.error(e); process.exit(1); });" % (json.dumps(str(FRONT)), PAGINA, cuerpo))


def test_la_falla_de_las_nubes_no_se_borra_cuando_llega_otro_archivo():
    # La cobertura llega después de que Open-Meteo falló: el panel tiene que seguir diciéndolo.
    r = _pagina("""
      const lenta = async (u, s) => { if (u.includes('cobertura')) await espera(80); return base(u, s); };
      const p = pagina('?volcano=Lascar', lenta, async () => null); await espera(400);
      const q = pagina('?volcano=Lascar', base, () => new Promise(() => {})); await espera(250);
      process.stdout.write(JSON.stringify([p.paneles()['Nubes sobre el'], q.paneles()['Nubes sobre el'], q.paneles()['VRP VIIRS 375'], q.ids.notas.textContent]), () => process.exit(0));""")
    assert r[0].startswith("No se pudo leer") and "Open-Meteo no respondió" in r[0]
    assert r[1] == "Leyendo…" and r[2] == ""
    assert "Leyendo las nubes" in r[3]


def test_lo_que_no_llega_se_dice():
    r = _pagina("""
      const p = pagina('?volcano=Lascar', async (u, s) => u.includes('cobertura') ? new Promise(() => {}) : base(u, s), async () => null); await espera(250);
      const q = pagina('?volcano=Osorno', async (u, s) => u.includes('raw.github') ? new Promise(() => {}) : base(u, s), async () => null); await espera(250);
      process.stdout.write(JSON.stringify([p.ids.notas.textContent, q.ids.notas.textContent]), () => process.exit(0));""")
    assert "Leyendo las pasadas que no se midieron" in r[0]
    assert "Leyendo lo más reciente de este volcán" in r[1]


def test_escribir_una_fecha_no_destruye_el_periodo():
    r = _pagina("""
      const p = pagina('?volcano=Lascar&desde=2026-10-01&hasta=2026-10-31', base, async () => null); await espera(200);
      const h = p.ids.hasta, ver = [h.value]; p.document.activeElement = h;
      for (const x of ['0002-11-15', '0020-11-15', '0202-11-15', '2026-11-15']) { h.value = x; h.oye.change(); await espera(20); ver.push(h.value, p.ids.desde.value); }
      const q = pagina('?volcano=Lascar&desde=0002-01-01&hasta=0020-02-29', base, async () => null); await espera(200); ver.push(q.ids.desde.value > '2026');
      process.stdout.write(JSON.stringify(ver), () => process.exit(0));""")
    assert r == ["2026-10-31", "0002-11-15", "2026-10-01", "0020-11-15", "2026-10-01", "0202-11-15", "2026-10-01", "2026-11-15", "2026-10-01", True]


def test_teclear_el_desde_no_pasa_por_anios_absurdos():
    r = _pagina("""
      const p = pagina('?volcano=Lascar&desde=2026-10-01&hasta=2026-12-20', base, async () => null); await espera(200);
      const d = p.ids.desde; p.document.activeElement = d; p.urls.length = 0;
      for (const x of ['0002-11-15', '0020-11-15']) { d.value = x; d.oye.change(); }
      p.ids.escala.oye.click(); await espera(60);            // otra cosa redibuja mientras se escribe
      const aMedias = d.value; d.value = '2026-11-15'; d.oye.change(); await espera(60);
      process.stdout.write(JSON.stringify([aMedias, p.urls]), () => process.exit(0));""")
    assert r[0] == "0020-11-15"
    assert "desde=2026-11-15&hasta=2026-12-20" in r[1][-1] and not any("desde=00" in u for u in r[1])


def test_mirova_sola_tambien_pide_las_nubes():
    r = _pagina("""
      let n = 0; pagina('?volcano=Lascar&ocultos=v375,v750,modis,temp,nubes', base, async () => { n++; return null; }); await espera(200);
      pagina('?volcano=Lascar&ocultos=v375,v750,modis,temp,nubes,mtabla', base, async () => { n += 10; return null; }); await espera(200);
      process.stdout.write(JSON.stringify(n), () => process.exit(0));""")
    assert r == 1


def test_la_tabla_y_el_csv_rotulan_el_laboratorio():
    assert '(d.lab ? " [laboratorio, no operacional]" : "")' in _txt("series_vista.js")


def test_un_panel_oculto_no_pide_sus_datos():
    r = _pagina("""
      const p = pagina('?volcano=Lascar&ocultos=mtabla,mocr', base, async () => null); await espera(200);
      const q = pagina('?volcano=Lascar&ocultos=v375,v750,modis,temp,nubes', base, async () => null); await espera(200);
      process.stdout.write(JSON.stringify([p.pedidos, q.pedidos]), () => process.exit(0));""")
    assert any("data/serie/" in u for u in r[0]) and not any("data/mirova/" in u for u in r[0])
    assert any("data/mirova/" in u for u in r[1]) and not any("data/serie/" in u for u in r[1])


def test_lo_que_llega_tarde_de_otro_volcan_no_se_mezcla():
    r = _pagina("""
      const red = async (u, s) => { if (u.includes('serie/Lascar')) { await espera(150); return 404; } return base(u, s); };
      const p = pagina('?volcano=Lascar', red, async () => null); await espera(50);
      p.ids.volcan.value = 'Villarrica'; p.ids.volcan.oye.change(); await espera(400);
      process.stdout.write(JSON.stringify([p.ids.nombre.textContent, p.paneles()['VRP VIIRS 375']]), () => process.exit(0));""")
    assert r == ["Villarrica", ""]


def test_la_tabla_dice_lo_que_no_se_pudo_leer():
    r = _js(PREP + "const d = [{id: 'a', eje: 'mw', unidad: 'MW'}, {id: 'b'}, {id: 'c'}]; sal(S.filasTabla(d, {a: p}, p.desde, p.desde, {b: 'x'}));")
    assert r == [["2026-10-01", "se miró, sin calor detectado (otra pasada de esa noche no se midió)", "no se pudo leer", "sin leer todavía"]]


# ── La página ────────────────────────────────────────────────────────────────────────────────────────────────

def test_enlace_desde_la_pagina_del_volcan():
    s = _txt("index.html")
    i = s.index('"series.html?volcano=" + encodeURIComponent(v.name)')
    assert s.count("\n", 0, i) + 1 > 1706           # G8: nada se agrega antes de la 1706
    trozo = s[s.rindex("if (v.hasMirova) {", 0, i):i]
    assert "\n  }\n" in trozo                         # fuera de la condición: también en los preliminares


def test_el_menu_de_arriba_lleva_a_las_series():
    # S238 POR QUÉ: el único enlace estaba a mitad de una página muy larga y no se encontraba.
    for pag in ("index.html", "mosaico.html", "diario.html", "archivo.html"):
        cab = _txt(pag)[:_txt(pag).index("Ver estos volcanes en MIROVA")] if pag != "archivo.html" else _txt(pag)
        assert re.search(r'<a href="series\.html"[^>]*>(?:📈 )?Series por volcán</a>', cab), pag
    s = _txt("index.html")
    assert 'const enMenu = document.getElementById("link-series"); if (enMenu) enMenu.href = juntas.href;' in s   # el volcán elegido
    css = _txt("celular_index.css")   # S239: en celular el rótulo se cortaba y quedaba una columna vacía
    assert re.search(r'#link-series \{ white-space: normal', css) and "a:nth-of-type(" not in css


def test_los_recursos_existen_y_no_se_baja_el_archivo_pesado():
    html = _txt("series.html")
    for r in re.findall(r'(?:src|href)="([^"#?:]+\.(?:js|css|html))"', html):
        assert (FRONT / r).is_file(), r
    modulos = [Path(x).name for x in re.findall(r'<script src="([^"]+)"', html)]
    assert modulos == re.findall(r'\["(\w+\.js)", typeof', html)      # el aviso de carga incompleta los mira todos
    v = _txt("series_vista.js")
    assert "mirova_equivalent" not in v and '"data/serie/"' in v
