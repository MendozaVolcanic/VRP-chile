"""S236 (auditoría del tablero S235, T1). «Sin anomalía» no se dice cuando la nube tapó todas las pasadas de 48 h.

POR QUÉ. El infrarrojo no atraviesa las nubes. El 2026-12-24 Copahue, Llaima, Villarrica y Chaitén decían «SIN ANOMALÍA»
con 100 % de nube, según el modelo, en todas sus pasadas: el turno podía leer calma donde no se pudo ver el cráter.

QUÉ EXIGE. Con nube de 80 % o más en TODAS las pasadas nocturnas de 48 h que midieron el cráter, la tarjeta, el detalle,
el mapa y el mosaico dicen «Nublado, sin detección»; el globo del mapa, además, que lo dice un modelo (S245). Con una
sola pasada menos tapada o con una detección, el rótulo de siempre. Si falta el dato y ninguna otra pasada tuvo el cielo
abierto, «Sin anomalía, nube sin dato» (S245): antes se veía igual que con cielo despejado. Corre las páginas reales con el
arnés de test_tablero_falla_de_carga_r4fef.py.
"""
import json
import shutil
import subprocess

import pytest

import test_tablero_falla_de_carga_r4fef as arnes
import test_tablero_sin_datos_detalle_mapa_s214 as mapa

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el tablero se prueba con node")
CUBIERTO = "Nublado, sin detección"
SIN_DATO = "Sin anomalía, nube sin dato"
MODELO = "Nube según un modelo, no una observación"

# Open-Meteo sintético: `nubes` trae un valor por volcán, o una lista por horas desde el 21-nov a las 00 UTC.
CUERPO = "  if (/data\\/mirova\\/[^/?]+\\.json/.test(u)) return JSON.stringify({ records: [] });\n"
CON_NUBES = CUERPO + """  if (/api\\.open-meteo\\.com/.test(u) && estado.nubes) {
    const q = new URL(u).searchParams, lat = q.get('latitude').split(','), lon = q.get('longitude').split(',');
    const t0 = Date.UTC(2026, 10, 21), horas = [...Array(120).keys()];
    return JSON.stringify(lat.map((x, i) => { const p = estado.nubes[x] === undefined ? estado.nubes.otros : estado.nubes[x];
      return { latitude: +x, longitude: +lon[i], hourly: { time: horas.map(h => new Date(t0 + h * 3600000).toISOString().slice(0, 16)),
        cloud_cover: horas.map(h => (Array.isArray(p) ? (h < p[0] ? p[1] : p[2]) : p)) } }; }));
  }
"""


# Después de pintar, llega otra respuesta del modelo: `luego` reemplaza la nube y se dispara su reloj de 31 minutos.
FIN = "  return out;\n}\n(async () => {"
CON_LUEGO = """  if (caso.luego) {
    const panel = P.doc.getElementById('detail'), nodo = panel.children[0];
    const foto = () => { leer(); return { tarjeta: out.porVolcan.Llaima, detalle: panel.textContent.slice(0, 1500), mismo: panel.children[0] === nodo }; };
    out.f1 = foto();
    estado.nubes = caso.luego; estado.ahora += 31 * 60000;
    P.intervalos.find(x => x.ms === 31 * 60 * 1000).f(); await flush(); out.f2 = foto();
  }
""" + FIN


def _correr(casos):
    h = arnes.HARNESS
    for viejo, nuevo in ((mapa.L_ORIGINAL, mapa.L_CON_POPUPS), (mapa.ANTES_DE_LEER, mapa.CON_POPUPS), (CUERPO, CON_NUBES),
                         (FIN, CON_LUEGO),
                         (mapa.REC_ORIGINAL, "records: estado.recs ? estado.recs.map(([s, h]) => record(s, h)) : " + mapa.REC_LLAIMA[len("records: "):]),
                         (mapa.ESTADO_ORIGINAL, mapa.ESTADO_LLAIMA.replace("search: caso.search,", "search: caso.search, nubes: caso.nubes, recs: caso.recs,"))):
        assert h.count(viejo) == 1, "el arnés cambió: " + viejo[:60]
        h = h.replace(viejo, nuevo)
    datos = {"front": str(arnes.FRONT), "ahora": "2026-11-25T07:00:00Z", "casos": casos}
    r = subprocess.run(["node", "-e", h], input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _lat(nombre):
    js = "global.window = undefined; " + (arnes.FRONT / "volcanes.js").read_text(encoding="utf-8")
    r = subprocess.run(["node", "-e", js + f"\nprocess.stdout.write(VOLCANOES.find(v => v.name === '{nombre}').lat.toFixed(3));"],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


@pytest.fixture(scope="module")
def paginas():
    v = _lat("Villarrica")
    nubes = {"otros": 95, v: 79}
    mos = dict(pagina="mosaico.html", grid="mosaico", mirar=["Llaima", "Villarrica"])
    return _correr({
        "nublado": arnes._index(detalle="Llaima", nubes=nubes),
        "sin_api": arnes._index(detalle="Llaima"),
        "deteccion": arnes._index(detalle="Llaima", nubes=nubes, llaima=mapa.DETECCION),
        "vacia": arnes._index(detalle="Llaima", nubes=nubes, llaima=mapa.ESCENA_SIN_DATOS),
        # Verificador de #1427: la nube llega o se va con el detalle abierto; y una vista de un solo sensor.
        "se_despeja": arnes._index(detalle="Llaima", nubes={"otros": 95}, luego={"otros": 5}),
        "se_corta": arnes._index(detalle="Llaima", nubes={"otros": [90, 100, None]}, luego={"otros": 5}),
        "se_nubla": arnes._index(detalle="Llaima", nubes={"otros": 5}, luego={"otros": 95}),
        "un_sensor": arnes._index(detalle="Llaima", search="?volcano=Llaima&sensor=VIIRS375", nubes={"otros": [90, 5, 95]},
                                  recs=[["VIIRS_NOAA20", 6], ["MODIS_AQUA", 30]]),
        "mosaico": dict(mos, nubes=nubes), "mosaico_sin_api": dict(mos),
    })


def test_las_paginas_montan(paginas):
    for k, c in paginas.items():
        assert c["rechazo"] is None and not c["errores"], (k, c["rechazo"], c["errores"])
        assert c["tarjetas"] == (11 if "mosaico" in k else 53), k


def test_tarjeta_detalle_mapa_y_mosaico_dicen_cubierto(paginas):
    c = paginas["nublado"]
    for texto in (c["porVolcan"]["Llaima"], c["porVolcan"]["Antuco"], mapa._popup(c, "Llaima"), c["detalle"][:400],
                  paginas["mosaico"]["porVolcan"]["Llaima"]):
        assert CUBIERTO in texto and "Sin anomalía" not in texto, texto


def test_bajo_80_por_ciento_sigue_el_rotulo_de_siempre(paginas):
    for texto in (paginas["nublado"]["porVolcan"]["Villarrica"], paginas["mosaico"]["porVolcan"]["Villarrica"]):
        assert "Sin anomalía" in texto and "Nublado" not in texto, texto


def test_el_globo_del_mapa_dice_que_la_nube_es_de_un_modelo(paginas):
    """S245 (Codex, ronda 19, B-03)."""
    assert MODELO in mapa._popup(paginas["nublado"], "Llaima")
    for c, v in (("nublado", "Villarrica"), ("sin_api", "Llaima"), ("deteccion", "Llaima")):
        assert MODELO not in mapa._popup(paginas[c], v), (c, v)


def test_despejado_y_sin_dato_no_se_ven_igual(paginas):
    """S245 (Codex, ronda 19, B-04). Con el dato y cielo abierto, el rótulo va solo; cuando el dato vuelve, se quita."""
    assert SIN_DATO not in paginas["nublado"]["porVolcan"]["Villarrica"]
    f1, f2 = paginas["se_corta"]["f1"], paginas["se_corta"]["f2"]
    assert SIN_DATO in f1["tarjeta"] and SIN_DATO in f1["detalle"]
    for c in (f1["detalle"], paginas["sin_api"]["detalle"]):   # también el recuadro de la última pasada
        assert "sin anomalía, falta el dato de nube" in c
    assert "falta el dato de nube" not in f2["detalle"]
    assert SIN_DATO not in f2["tarjeta"] + f2["detalle"] and "Sin anomalía" in f2["tarjeta"]


def test_sin_respuesta_del_modelo_se_dice(paginas):
    c = paginas["sin_api"]
    for texto in (c["porVolcan"]["Llaima"], c["detalle"][:400], mapa._popup(c, "Llaima"), paginas["mosaico_sin_api"]["porVolcan"]["Llaima"]):
        assert SIN_DATO in texto and "Nublado" not in texto, texto


def test_el_detalle_abierto_cambia_junto_con_la_tarjeta_sin_redibujarse(paginas):
    for caso, antes, despues in (("se_despeja", CUBIERTO, "Sin anomalía"), ("se_nubla", "Sin anomalía", CUBIERTO)):
        f1, f2 = paginas[caso]["f1"], paginas[caso]["f2"]
        assert antes in f1["tarjeta"] and antes in f1["detalle"], (caso, f1)
        assert despues in f2["tarjeta"] and despues in f2["detalle"] and antes not in f2["detalle"], (caso, f2)
        assert f2["mismo"] is True, "se redibujó el detalle entero: el mapa que la persona movió se pierde"


def test_la_vista_de_un_sensor_no_contradice_a_la_tarjeta(paginas):
    """VIIRS tapado hace 6 h y MODIS despejado hace 30 h: hubo una pasada que sí pudo ver el cráter."""
    c = paginas["un_sensor"]
    assert "Sin anomalía" in c["porVolcan"]["Llaima"] and "Sin anomalía" in c["detalle"][:400] and "Nublado" not in c["detalle"][:400]


def test_una_deteccion_y_una_escena_sin_datos_conservan_su_rotulo(paginas):
    d, s = paginas["deteccion"]["porVolcan"]["Llaima"], paginas["vacia"]["porVolcan"]["Llaima"]
    assert "Muy Bajo" in d and "Nublado" not in d, d
    assert "Sin datos" in s and "Nublado" not in s, s


def _modulo(cuerpo):
    ruta = json.dumps(str(arnes.FRONT / "nubes.js"))
    r = subprocess.run(["node", "-e", f"const N = require({ruta});(async () => {{{cuerpo}}})().catch(e => {{ console.error(e); process.exit(1); }});"],
                       capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_tienen_que_estar_tapadas_todas_las_pasadas_de_48_h():
    o = _modulo("""
  const ahora = Date.UTC(2026, 11, 24, 16), t0 = Date.UTC(2026, 11, 21);
  const serie = f => ({ ok: true, json: async () => ({ latitude: 1, longitude: 2, hourly: {
    time: [...Array(96).keys()].map(h => new Date(t0 + h * 3600000).toISOString().slice(0, 16)), cloud_cover: [...Array(96).keys()].map(f) } }) });
  const con = async (f, pasadas) => { N._reiniciar(); await N.cargar([{ nombre: 'X', lat: 1, lon: 2 }], { fetch: async () => serie(f), ahora });
    const c = N.cubiertoEn48('X', pasadas, ahora); return c && [c.n, c.min]; };
  const A = '2026-12-24 06:00', B = '2026-12-23 06:00', VIEJA = '2026-12-22 06:00', h = s => (Date.parse(s.replace(' ', 'T') + 'Z') - t0) / 3600000;
  const out = {
    todas: await con(() => 80, [A, B]), una_despejada: await con(k => k === h(B) ? 79 : 100, [A, B]),
    vieja_despejada: await con(k => k === h(VIEJA) ? 0 : 100, [A, B, VIEJA]), sin_dato: await con(k => k === h(B) ? null : 100, [A, B]),
    sin_pasadas: await con(() => 100, []), solo_viejas: await con(() => 100, [VIEJA]), otro: null };
  await con(() => 100, [A]); out.otro = N.cubiertoEn48('Y', [A], ahora);
  out.rotulos = [N.rotulo('Sin anomalía', 'X', [A], ahora), N.rotulo('Cráter no medido', 'X', [A], ahora), N.rotulo('Bajo', 'X', [A], ahora)];
  out.titulo = N.tituloCubierto('X', [A], ahora);
  // S245: falta el dato de una pasada. Con la otra tapada no se sabe; con la otra despejada, sí hubo cómo verlo.
  const rot = async (f, ps) => { await con(f, ps); return N.rotulo('Sin anomalía', 'X', ps, ahora); };
  out.falta = [await rot(k => k === h(B) ? null : 100, [A, B]), await rot(k => k === h(B) ? null : 10, [A, B]), await rot(() => null, [A]),
               await rot(() => 5, [A]), await rot(() => null, []), await rot(k => k === h(VIEJA) ? null : 5, [A, VIEJA])];
  await con(k => k === h(B) ? null : 100, [A, B]); out.falta_titulo = N.tituloCubierto('X', [A, B], ahora);
  N._reiniciar(); out.sin_serie = N.rotulo('Sin anomalía', 'X', [A], ahora);
  await N.cargar([{ nombre: 'X', lat: 1, lon: 2 }], { fetch: async () => { throw new Error('red'); }, ahora });
  out.tras_falla = [N.rotulo('Sin anomalía', 'X', [A], ahora), N.rotulo('Bajo', 'X', [A], ahora)];
  process.stdout.write(JSON.stringify(out));""")
    assert o["todas"] == [2, 80] and o["vieja_despejada"] == [2, 100]
    assert o["una_despejada"] is o["sin_dato"] is o["sin_pasadas"] is o["solo_viejas"] is o["otro"] is None
    assert o["rotulos"] == [CUBIERTO, "Cráter no medido", "Bajo"] and o["sin_serie"] == "Sin anomalía"
    solo = "Sin anomalía"
    assert o["falta"] == [SIN_DATO, solo, SIN_DATO, solo, solo, solo] and o["tras_falla"] == [SIN_DATO, "Bajo"]
    assert "1 de las 2 pasadas" in o["falta_titulo"] and "no se sabe" in o["falta_titulo"]
    assert "100 % de nube" in o["titulo"], "no dice «100 % o más»"
    for t in ("modelo meteorológico", "no una observación", "80 %", "no dice que el volcán esté tranquilo", "Open-Meteo"):
        assert t in o["titulo"], t


def test_avisa_una_sola_vez_por_respuesta_nueva():
    """La página se redibuja cuando llega la nube, no en cada sondeo con la misma respuesta. S245: y una vez si no llega."""
    o = _modulo("""
  let n = 0; const V = [{ name: 'X', lat: 1, lon: 2 }];
  const f = async () => ({ ok: true, json: async () => ({ latitude: 1, longitude: 2, hourly: { time: ['2026-12-24T00:00'], cloud_cover: [90] } }) });
  await N.alLlegar(V, () => n++, { fetch: f, ahora: 1e12 }); await N.alLlegar(V, () => n++, { fetch: f, ahora: 1e12 + 60000 });
  const uno = n; await N.alLlegar(V, () => n++, { fetch: f, ahora: 1e12 + 31 * 60000 }); const dos = n;
  N._reiniciar(); await N.alLlegar(V, () => n++, { fetch: async () => { throw new Error('red'); }, ahora: 1e12 });
  const tres = n; await N.alLlegar(V, () => n++, { fetch: async () => { throw new Error('red'); }, ahora: 1e12 + 60000 });
  process.stdout.write(JSON.stringify([uno, dos, tres, n]));""")
    assert o == [1, 2, 3, 3]


def test_si_el_modelo_vuelve_por_otra_consulta_tambien_se_redibuja():
    """S245 (verificador de #1502). Una tarjeta rearmada consulta sola; el rótulo «nube sin dato» no puede quedar 31 minutos más."""
    o = _modulo("""
  let n = 0; const V = [{ name: 'X', lat: 1, lon: 2 }], P = [{ nombre: 'X', lat: 1, lon: 2 }];
  const bien = async () => ({ ok: true, json: async () => ({ latitude: 1, longitude: 2, hourly: { time: ['2026-12-24T00:00'], cloud_cover: [90] } }) });
  await N.alLlegar(V, () => n++, { fetch: async () => { throw new Error('red'); }, ahora: 1e12 }); const uno = n;
  await N.cargar(P, { fetch: bien, ahora: 1e12 + 11 * 60000 }); await new Promise(r => setTimeout(r, 5)); const dos = n;
  await N.alLlegar(V, () => n++, { fetch: bien, ahora: 1e12 + 12 * 60000 });
  process.stdout.write(JSON.stringify([uno, dos, n]));""")
    assert o == [1, 2, 2]


def test_el_mosaico_se_redibuja_cuando_llega_la_nube():
    """En el arnés otra carga lo redibuja después y tapa la falta de este aviso; en la red real la nube puede llegar última."""
    mos = (arnes.FRONT / "mosaico.html").read_text(encoding="utf-8")
    assert "NubesTablero.alLlegar(VOLCANOES, renderMosaico)" in mos and "pedirNubes(); setInterval(pedirNubes," in mos
