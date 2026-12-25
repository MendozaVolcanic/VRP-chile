"""S237 (auditoría del tablero S235, T3): línea «Anoche» en index.html y mosaico.html.

POR QUÉ. La tarjeta mira 48 h: el 2026-12-24 Nevados de Chillán mostraba 10,21 MW del 23, y que anoche no se vio nada bajo
100 % de nube había que armarlo a mano. La línea dice qué volcanes tuvieron calor la última noche, cuáles tapó la nube y
cuáles no se pudieron mirar.

QUÉ EXIGE. La línea decide con las funciones de la tarjeta (última detección y rotuloVolcan) sobre las pasadas de esa
noche, que caben en las 48 h de la tarjeta: nunca cuenta «sin anomalía» un volcán cuya tarjeta dice cubierto, cráter no
medido o sin datos. Corre las páginas reales con el arnés de test_tablero_falla_de_carga_r4fef.py.
"""
import json
import shutil
import subprocess

import pytest

import test_tablero_falla_de_carga_r4fef as arnes
import test_tablero_sin_datos_detalle_mapa_s214 as mapa
import test_tarjeta_bajo_nube_s236 as nube

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el tablero se prueba con node")
AHORA = "2026-11-25T14:00:00Z"   # 11 h de Chile: la última noche es la del 24 al 25-nov

# Records por volcán: [[sensor, horas atrás, campos extra], ...]; `actualizado`: horas desde la última escritura.
REC = "records: estado.recs ? estado.recs.map(([s, h]) => record(s, h)) : " + mapa.REC_LLAIMA[len("records: "):]
REC_POR_VOLCAN = "records: (estado.por && estado.por[/([^/]+?)(_recent)?\\.json/.exec(u)[1]] || [['VIIRS_NOAA20', 8, {}]]).map(([s, h, x]) => Object.assign(record(s, h), x)) });"
ACT = "return JSON.stringify({ updated: hace(1)"
ACT_POR_VOLCAN = "return JSON.stringify({ updated: hace((estado.act && estado.act[/([^/]+?)(_recent)?\\.json/.exec(u)[1]]) || 1)"
FIN = "  return out;\n}\n(async () => {"
CON_LINEA = """  {
    const linea = () => { const h = P.doc.getElementById('anoche'); return { t: h.textContent, oculta: h.hidden, titulo: h.title,
      frase: (buscar(h, clase('anoche-frase'))[0] || {}).textContent, listas: buscar(h, clase('anoche-lista')).map(x => x.textContent) }; };
    await flush(); out.linea = linea();
    out.rotulos = JSON.parse(P.ev(`JSON.stringify(Object.fromEntries(VOLCANOES.filter(v => allData[v.name]).map(v => {
      const rs = allData[v.name].records, d = typeof latestDetection === 'function' ? latestDetection(rs, includeFarDistance, v.inner_radius_km ?? 10) : null;
      const w = d ? d.vrp : typeof latestVRP === 'function' ? Number(latestVRP(rs, v.inner_radius_km).max ?? 0) : 0;
      return [v.display, rotuloVolcan(getLevel(w), rs, v.name)]; })))`));
    if (caso.luego) { estado.nubes = caso.luego; estado.ahora += 31 * 60000;
      P.intervalos.find(x => x.ms === 31 * 60 * 1000).f(); await flush(); out.despues = linea(); }
    if (caso.sondeo) { estado.ahora = Date.parse(caso.sondeo); await P.intervalos.find(x => x.ms === 5 * 60 * 1000).f(); await flush(); out.despues = linea(); }
    if (caso.apagar) { P.ev('alternarSeries("' + caso.apagar + '")'); await flush(); out.despues = linea(); }
    if (caso.lejanas) { P.ev('includeFarDistance = true; buildCards();'); await flush(); out.despues = linea(); }
  }
""" + FIN


def _correr(casos):
    h = arnes.HARNESS
    for viejo, nuevo in ((nube.CUERPO, nube.CON_NUBES), (mapa.REC_ORIGINAL, REC_POR_VOLCAN), (ACT, ACT_POR_VOLCAN), (FIN, CON_LINEA),
                         (mapa.ESTADO_ORIGINAL, "search: caso.search, nubes: caso.nubes, por: caso.por, act: caso.act };")):
        assert h.count(viejo) == 1, "el arnés cambió: " + viejo[:60]
        h = h.replace(viejo, nuevo)
    r = subprocess.run(["node", "-e", h], input=json.dumps({"front": str(arnes.FRONT), "ahora": AHORA, "casos": casos}),
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


CALOR = {"vrp_mw": 0.56, "n_anomalous_pixels": 1, "distance_class": "summit", "primary_cluster": {"vrp_mw": 0.56, "n_pixels": 1, "centroid_dist_km": 0.5}}
# Pasada lejana con otro píxel alertado en la cumbre de Lastarria (radio 3 km): la tarjeta lo avisa.
CUMBRE = dict(CALOR, distance_class="far", primary_cluster={"vrp_mw": 0.56, "n_pixels": 1, "centroid_dist_km": 15},
              via_codigo_mirova=True, anomaly_pixels=[{"lat": -25.168, "lon": -68.507, "vrp_mw": 0.1, "dist_km": 0.1}])
HUECO = {"diag_codigo_mirova": {"px_mir_hueco_crater": 2}}
LEJOS = dict(CALOR, distance_class="far", primary_cluster={"vrp_mw": 0.56, "n_pixels": 1, "centroid_dist_km": 15})
VACIA = {"diag_codigo_mirova": {"motivo_vacio": "escena_invalida"}}
V20 = "VIIRS_NOAA20"
POR = {
    "Lascar": [[V20, 8, CALOR]],                                   # calor anoche
    "Copahue": [[V20, 32, CALOR], [V20, 8, {}]],                   # calor la noche anterior; anoche nada
    "Isluga": [[V20, 8, VACIA]],                                   # escena sin datos: no se pudo mirar
    "Lastarria": [[V20, 32, {}]],                                  # sin pasada anoche; la tarjeta dice «Sin anomalía»
    "Antuco": [[V20, 30, {}]],                                     # preliminar aún sin procesar (act 20 h)
    "Tupungatito": [["MODIS_AQUA", 18, CALOR], [V20, 8, {}]],        # calor sólo de día (17 h de Chile)
}


@pytest.fixture(scope="module")
def p():
    v = nube._lat("Villarrica")
    nubes = {"otros": 95, v: 20}
    mos = dict(pagina="mosaico.html", grid="mosaico", mirar=[])
    falla = [{"patron": arnes.LLAIMA_PROPIO, "modo": "cortado"}]
    cob = {"Villarrica": [{"fecha": "2026-11-25", "plataforma": "VIIRS_NOAA21", "motivo": "pasadas_no_medidas",
                           "pasadas": [{"minuto": "2026-11-25 05:10", "etapa": "descarga"}]}],
           "Lonquimay": [{"fecha": "2026-11-23", "plataforma": "VIIRS_NOAA21", "motivo": "pasadas_no_medidas",
                          "pasadas": [{"minuto": "2026-11-23 05:10", "etapa": "descarga"}]}]}
    comun = dict(por=POR, act={"Antuco": 20}, cobertura=cob)
    return _correr({
        "index": arnes._index(nubes=nubes, fallas=falla, **comun), "mosaico": dict(mos, nubes=nubes, fallas=falla, **comun),
        "sin_nube": arnes._index(**comun), "once": dict(mos, nubes=nubes, search="?volcanes=11", **comun),
        "se_despeja": arnes._index(nubes={"otros": 95}, luego={"otros": 5}),
        # La tarjeta no cambia de rótulo (hay una pasada despejada hace 30 h) y la noche sí: la línea se repinta igual.
        "solo_la_noche": arnes._index(nubes={"otros": [90, 5, 5]}, luego={"otros": [90, 5, 95]},
                                      por={n: [[V20, 30, {}], [V20, 8, {}]] for n in _nombres()}),
        "cambia_la_noche": arnes._index(sondeo="2026-11-26T11:01:00Z"),
        "cumbre": arnes._index(nubes={"otros": 95}, por={"Lastarria": [[V20, 8, CUMBRE]]}), "cumbre_mos": dict(mos, nubes={"otros": 95}, por={"Lastarria": [[V20, 8, CUMBRE]]}),
        "hueco": arnes._index(nubes={"otros": 5}, por={"Llaima": [[V20, 8, HUECO], ["MODIS_AQUA", 9, {}]]}),
        "sensor": arnes._index(por={"Lascar": [[V20, 8, CALOR]]}, apagar="VIIRS375"),
        "tarde": arnes._index(por={n: [["MODIS_AQUA", 18, {}]] for n in _nombres()}, act={n: 5 for n in _nombres()}),
        "busqueda": arnes._index(cobertura={"Villarrica": [{"fecha": f, "plataforma": "VIIRS_NOAA21", "motivo": "busqueda_fallida"}
                                                           for f in ("2026-11-24", "2026-11-25")]}),
        "lejana": arnes._index(por={"Lascar": [[V20, 8, LEJOS]]}, lejanas=True),
        "cobertura_ilegible": arnes._index(fallas=[{"patron": r"cobertura/Villarrica\.json", "modo": "cortado"}]),
    })


def _nombres():
    js = "global.window = undefined; " + (arnes.FRONT / "volcanes.js").read_text(encoding="utf-8")
    r = subprocess.run(["node", "-e", js + "\nprocess.stdout.write(JSON.stringify(VOLCANOES.map(v => v.name)));"], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _lista(c, comienzo):
    x = [t for t in c["linea"]["listas"] if t.startswith(comienzo)]
    assert len(x) == 1, (comienzo, c["linea"]["listas"])
    return x[0]


@pytest.mark.parametrize("pagina", ["index", "mosaico"])
def test_dice_quien_tuvo_calor_quien_estuvo_cubierto_y_quien_no_se_miro(p, pagina):
    c = p[pagina]
    assert c["rechazo"] is None and not c["errores"], (c["rechazo"], c["errores"])
    f = c["linea"]["frase"]
    assert f.startswith("Anoche (24 al 25 nov): 1 de 53 volcanes con detección"), f
    # S239: en index los nombres abren «Ver cuáles», porque las casillas de abajo ya los muestran; en el mosaico siguen en la frase
    if pagina == "index":
        assert "Láscar" not in f and _lista(c, "Con detección").startswith("Con detección: Láscar 0.56 MW"), f
    else:
        assert "con detección: Láscar 0.56 MW" in f and not [t for t in c["linea"]["listas"] if t.startswith("Con detección")], f
    quienes = f if pagina == "mosaico" else _lista(c, "Con detección")   # S239: donde esta página nombra a los que tuvieron calor
    assert "Copahue" not in quienes and "Tupungatito" not in quienes, "calor de otra noche o de día"
    assert "3 no se pudieron mirar" in f and "1 aún sin procesar" in f, f
    assert "47 cubiertos (nube según modelo)" in f and "1 sin anomalía (1 con pasadas sin medir)" in f, f
    assert not c["linea"]["oculta"]
    no = _lista(c, "No se pudieron mirar, sin pasada medida")
    assert "Isluga" in no and "Lastarria" in no and "Llaima" in _lista(c, "No se pudieron mirar, no se pudo leer su archivo"), no
    assert "Antuco" in _lista(c, "Aún sin procesar") and "Copahue" in _lista(c, "Cubiertos")
    assert "Villarrica (1 pasada sin medir)" in _lista(c, "Sin anomalía")
    assert "Lonquimay" in _lista(c, "Cubiertos") and "Lonquimay (" not in _lista(c, "Cubiertos"), "lo no medido de otra noche"


@pytest.mark.parametrize("pagina", ["index", "mosaico", "sin_nube", "once"])
def test_nunca_mas_tranquila_que_la_tarjeta(p, pagina):
    """Ningún volcán de la lista «Sin anomalía» tiene en su tarjeta cubierto, cráter no medido o sin datos."""
    c = p[pagina]
    lista = [t for t in c["linea"]["listas"] if t.startswith("Sin anomalía")]
    assert lista and len(c["rotulos"]) >= 11
    for nombre, rotulo in c["rotulos"].items():
        if rotulo in (nube.CUBIERTO, "Cráter no medido", "Sin datos"):
            assert nombre not in lista[0].split(": ", 1)[1].split(", "), (nombre, rotulo)


def test_sin_respuesta_del_modelo_dice_que_no_sabe_de_la_nube(p):
    f = p["sin_nube"]["linea"]["frase"]
    assert "cubiertos" not in f and "sin dato de nube" in f, f


def test_el_mosaico_cuenta_los_volcanes_a_la_vista(p):
    f = p["once"]["linea"]["frase"]
    assert " de 11 volcanes" in f and "cargando" not in f, f


def test_se_repinta_cuando_llega_otra_nube(p):
    c = p["se_despeja"]
    assert "53 cubiertos" in c["linea"]["frase"] and "53 sin anomalía" in c["despues"]["frase"], c["despues"]["frase"]
    d = p["solo_la_noche"]
    assert "53 sin anomalía" in d["linea"]["frase"] and "53 cubiertos" in d["despues"]["frase"], (d["linea"]["frase"], d["despues"]["frase"])


def test_sigue_el_boton_de_lejanas(p):
    c = p["lejana"]
    assert "0 de 53 volcanes con detección" in c["linea"]["frase"] and "1 de 53 volcanes con detección" in c["despues"]["frase"], c["despues"]["frase"]
    assert any(t.startswith("Con detección: Láscar 0.56 MW") for t in c["despues"]["listas"]), c["despues"]["listas"]


def test_a_las_11_utc_cambia_la_noche_aunque_no_lleguen_datos(p):
    c = p["cambia_la_noche"]
    assert "(24 al 25 nov)" in c["linea"]["frase"] and "(25 al 26 nov)" in c["despues"]["frase"], c["despues"]["frase"]
    assert "53 aún sin procesar" in c["despues"]["frase"], c["despues"]["frase"]


@pytest.mark.parametrize("caso", ["cumbre", "cumbre_mos"])
def test_calor_en_la_cumbre_de_una_pasada_lejana_no_es_calma(p, caso):
    """Verificador de #1435 (H1): Lastarria, 24-dic, salía «Sin anomalía» y su tarjeta avisaba calor en la cumbre."""
    c = p[caso]
    assert "1 con calor en la cumbre, sin potencia publicada" in c["linea"]["frase"], c["linea"]["frase"]
    assert "Lastarria" in _lista(c, "Calor en la cumbre") and not [t for t in c["linea"]["listas"] if t.startswith(("Sin", "Cub")) and "Lastarria" in t]


def test_una_pasada_que_no_midio_el_crater_se_dice(p):
    c = p["hueco"]
    assert "1 con una pasada que no midió el cráter" in c["linea"]["frase"], c["linea"]["frase"]
    assert "Llaima (cráter no medido en 1 pasada)" in _lista(c, "Sin anomalía")


def test_nombra_el_filtro_que_cambia_la_cuenta(p):
    s, l = p["sensor"], p["lejana"]
    assert "VIIRS 375m apagado" not in s["linea"]["frase"] and "1 de 53 volcanes con detección" in s["linea"]["frase"]
    assert "0 de 53 volcanes con detección" in s["despues"]["frase"] and "VIIRS 375m apagado en la leyenda" in s["despues"]["frase"], s["despues"]["frase"]
    assert "lejanas" not in l["linea"]["frase"] and "Incluye detecciones lejanas" in l["despues"]["frase"], l["despues"]["frase"]


def test_sin_ninguna_pasada_medida_no_dice_cero_detecciones(p):
    f = p["cambia_la_noche"]["despues"]["frase"]
    assert "con detección" not in f and "ningún volcán con pasadas medidas todavía" in f, f


def test_la_pasada_de_la_tarde_no_cuenta_como_noche_procesada(p):
    """MODIS de las 20 UTC (17 h de Chile) cae en la ventana, pero es de día."""
    assert "53 aún sin procesar" in p["tarde"]["linea"]["frase"], p["tarde"]["linea"]["frase"]


def test_la_busqueda_caida_de_la_vispera_no_suma(p):
    assert "Villarrica (1 satélite sin medir (NASA no respondió))" in _lista(p["busqueda"], "Sin anomalía")


def test_cobertura_ilegible_se_dice(p):
    assert "Villarrica (cobertura no disponible)" in _lista(p["cobertura_ilegible"], "Sin anomalía")


def _modulo(cuerpo):
    ruta = json.dumps(str(arnes.FRONT / "anoche.js"))
    r = subprocess.run(["node", "-e", f"const A = require({ruta}); process.stdout.write(JSON.stringify((() => {{{cuerpo}}})()));"],
                       capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_que_noche_es():
    """Hasta las 11 UTC sigue la noche anterior: la que está en curso no ha terminado de llegar."""
    o = _modulo("""const f = s => { const n = A.noche(Date.parse(s)); return [n.fecha, new Date(n.desde).toISOString(), new Date(n.hasta).toISOString()]; };
      return [f('2026-12-24T10:59:00Z'), f('2026-12-24T11:00:00Z'), f('2027-01-01T12:00:00Z'), A.rotuloNoche(A.noche(Date.parse('2027-01-01T12:00:00Z')))];""")
    assert o[0] == ["2026-12-23", "2026-12-22T18:00:00.000Z", "2026-12-23T18:00:00.000Z"]
    assert o[1][0] == "2026-12-24" and o[2][0] == "2027-01-01" and o[3] == "31 dic al 1 ene"


def test_la_noche_cabe_en_las_48_h_de_la_tarjeta():
    """De esto depende que la línea no contradiga a la tarjeta: a cualquier hora, la noche empezó hace menos de 48 h."""
    peor = _modulo("""let m = 0; for (let k = 0; k < 288; k++) { const t = Date.UTC(2026, 11, 24) + k * 300000; m = Math.max(m, t - A.noche(t).desde); } return m / 3600000;""")
    assert 40 < peor < 48


def test_una_pasada_de_la_noche_en_curso_no_entra():
    """A las 10:30 UTC «anoche» es la noche anterior: el calor de las 06 UTC de hoy está en la tarjeta, no aquí."""
    o = _modulo("""const recs = ['2026-12-23 17:59', '2026-12-23 18:00', '2026-12-24 06:00', '2026-12-22 18:00', '2026-12-22 17:59'].map(datetime_utc => ({ datetime_utc })); let vistas;
      A.resumir({ volcanes: [{ name: 'X' }], datosDe: () => ({ records: recs }), detDe: (v, r) => { vistas = r.map(x => x.datetime_utc); return null; },
        rotuloDe: () => 'Sin anomalía', ahoraMs: Date.parse('2026-12-24T10:30:00Z') }); return vistas;""")
    assert o == ["2026-12-23 17:59", "2026-12-22 18:00"]


def test_un_rotulo_desconocido_no_se_cuenta_como_calma():
    o = _modulo("""const t = Date.parse('2026-12-24T14:00:00Z');
      const r = A.resumir({ volcanes: [{ name: 'X', display: 'X' }], datosDe: () => ({ records: [{ datetime_utc: '2026-12-24 05:00' }], updated: '2026-12-24T12:00:00Z' }),
        detDe: () => null, rotuloDe: () => 'Rótulo nuevo', ahoraMs: t }); return [r.sinAnomalia.length, r.noMirados.map(x => x.motivo)];""")
    assert o == [0, ["rótulo nuevo"]]
