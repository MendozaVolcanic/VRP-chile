# -*- coding: utf-8 -*-
"""S243: seis fallas de lectura del tablero (H1, H2, H4, H5, H6 y H7 de la auditoría del sitio). Sólo display.

POR QUÉ.
  * H1. Un volcán preliminar abierto por enlace decía «3 detecciones» arriba y «0 pasadas» en el mapa. El mapa se arma en un
    temporizador que buscaba su recuadro por id: si la historia llegaba entre un dibujo y su temporizador, el mapa del
    dibujo viejo (sin historia) ocupaba el recuadro del nuevo, y el nuevo encontraba el recuadro ocupado y se iba.
  * H2. En mosaico.html?dias=0 quedaban tarjetas en «Cargando la historia…». La tarjeta se rehace mientras la historia baja
    (llegan los preliminares, las marcas); la nueva veía «cargando» y no se anotaba a la espera, y la que esperaba ya no está.
  * H4 y H5. La clase cumbre o lejana de los 11 se mide desde el centro de la grilla de MIROVA en toda la serie publicada, y
    la distancia al cráter es otra cosa: en Cordón Caulle difieren 7,5 km. Cada distancia dice desde dónde se mide. Los
    preliminares miden todo desde las coordenadas del volcán.
  * H6. 0,004 MW es calor detectado; «0,00 MW» se lee como que no hubo.
  * H7. La tarjeta de un preliminar no tiene la historia (se baja al abrirlo): sin decirlo, el vacío se lee como un año tranquilo.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_mosaico_alertas_s222 as M  # noqa: E402

pytestmark = M.pytestmark
FRONT = M.FRONT


def _t(nombre):
    return (FRONT / nombre).read_text(encoding="utf-8")


IDX, MOS, DIA = _t("index.html"), _t("mosaico.html"), _t("diario.html")
_f, _node = M._fuente, M._node


# ── H1 ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_h1_cada_mapa_ocupa_el_recuadro_de_su_dibujo():
    """Dos dibujos seguidos (el segundo, con la historia) antes de que corra el temporizador del primero."""
    ini = IDX.index('const mapDiv = el("div", "map-container");')
    crear = re.search(r"const map = L\.map\([^\n]*\n", IDX[ini:])
    bloque = IDX[ini:ini + crear.end()]
    # sólo el recuadro y el arranque del temporizador: lo de en medio (galería) no participa
    bloque = bloque[:bloque.index("// ── S77 F30 P3")] + bloque[bloque.index("setTimeout(async () => {"):]
    o = _node("""
let vivo = null; const mapas = [], cola = [];
const setTimeout = f => cola.push(f);
const document = { getElementById: () => vivo };
const el = () => ({ isConnected: true });
const L = { map: d => { d._leaflet_id = 1; return { setView: () => { mapas.push([d.n, conHistoria]); } }; } };
const AguaTablero = { cargarCapa: async () => null }, v = { name: "X", lat: 0, lon: 0 };
let conHistoria = null;
function dibujar(n, filtradas) {
  if (vivo) vivo.isConnected = false;
  const mapaHost = { appendChild: d => { d.n = n; vivo = d; } };
""" + bloque.replace("const map = L.map(", "conHistoria = filtradas; const map = L.map(") + """
  });
}
dibujar(1, "sin historia"); dibujar(2, "con historia");
(async () => { for (const f of cola) await f(); process.stdout.write(JSON.stringify(mapas)); })();
""")
    assert o == [[2, "con historia"]], o


# ── H2 ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_h2_la_tarjeta_rehecha_tambien_espera_la_historia():
    o = _node("""
let soltarRed; const red = new Promise(r => { soltarRed = r; }); let pedidos = 0;
const nodo = () => ({ classList: { add() {}, toggle() {} }, addEventListener() {}, replaceChildren() {}, textContent: "" });
const el = () => nodo();
const TARJETAS = { propio: {}, ocultos: {} }, series = {}, allData = { X: { records: [] } };
const Periodo = { esRango: () => false, rotuloCorto: () => "" };
const periodoDe = () => ({ dias: 0 }), necesitaSerie = () => true, esPreliminar = () => true, nombreSensor = s => s;
const recordsDeTarjeta = () => [], buildSparklineData = () => ({ pasadas: [], observado: [] });
const renderSparkline = () => ({ destroy() {} }), numeroDeTarjeta = () => null;
const BASE_PATH = "", PLAZO_HISTORIA_MS = 1, window = {}, derivarClaseSombra = () => {};
const leerJSON = async () => { pedidos++; await red; return DATOS.falla ? { falla: "sin red" } : { datos: { records: [] } }; };
""" + _f(MOS, "soltar") + "\nasync " + _f(MOS, "cargarSerie") + "\n" + _f(MOS, "armarGrafico") + """
const v = { name: "X", inner_radius_km: 5 };
const g1 = armarGrafico(v, false, () => {}); g1.dibujar(); soltar(g1);
const g2 = armarGrafico(v, false, () => {}); g2.dibujar(); g2.dibujar();
const antes = g2.partes[2].textContent; let veces = 0; const d = g2.dibujar; g2.dibujar = () => { veces++; d(); };
soltarRed();
setTimeout(() => process.stdout.write(JSON.stringify({ antes, despues: g2.partes[2].textContent, veces, pedidos })), 30);
""", {"falla": False})
    assert o["antes"] == "Cargando la historia…"
    assert o["despues"] == "" and o["pedidos"] == 1 and o["veces"] == 1, o


# ── H4 y H5 ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_h4_la_nota_no_dice_que_antes_se_media_desde_el_crater():
    assert "antes, el cráter" not in IDX
    n = IDX[IDX.index("La distancia de cada pasada "):][:500]
    assert "el centro de la grilla de MIROVA" in n and "las coordenadas del volcán" in n and "diciembre de 2026" not in n


DIST = "\n".join(_f(IDX, f) for f in ("distanciaDePasada", "origenClaseDePasada", "distanciaClaseDePasada", "rotuloDistOrigen",
                                       "textoDistTarjeta"))
CAULLE = {"origen_dist_clase": "centro_grilla_x0y0", "final_hotspot_dist_km": 0.398, "final_hotspot_source": "codigo_mirova",
          "primary_cluster": {"centroid_dist_km": 7.916}}
PRELIM = {"_clase_derivada": True, "final_hotspot_dist_km": 16.82, "final_hotspot_source": "codigo_mirova",
          "primary_cluster": {"centroid_dist_km": 16.82}}


def test_h5_cada_distancia_dice_su_origen_en_la_pagina_del_volcan():
    o = _node('const ORIGEN_CENTRO_MIROVA = "centro_grilla_x0y0", esAnclaHonesta = () => true;\n' + DIST + """
const r = x => rotuloDistOrigen(distanciaClaseDePasada(x), origenClaseDePasada(x));
process.stdout.write(JSON.stringify([r(DATOS[0]), r(DATOS[1]), textoDistTarjeta({ dist: 0.398, rec: DATOS[0] }),
  textoDistTarjeta({ dist: 16.82, rec: DATOS[1] }), textoDistTarjeta({ dist: 0, rec: DATOS[1] })]));""", [CAULLE, PRELIM])
    assert o == ["7,9 km del centro de MIROVA", "16,8 km del volcán", "7,9 km del centro de MIROVA (0,4 km del cráter)",
                 "16,8 km del volcán", "0,0 km del volcán"], o


def test_h5_el_globo_de_la_evolucion_da_las_dos_distancias():
    """«7,9 km del centro de MIROVA · en el cráter», sola, parece una contradicción."""
    assert "distCrater: distanciaDePasada(r)" in IDX
    g = IDX[IDX.index('"  distancia " + (p.dist != null'):][:420]
    assert 'p.origenDist === "centro" && p.distCrater != null' in g and '" km del " + (p.crater || "cráter") + ")"' in g   # S246: «cráter Nicanor» en Chillán


def test_h5_el_mosaico_dice_crater_o_volcan():
    pre = M._previo_sparkline(MOS)
    o = _node(pre + """
const p = d => etiquetaPasadaSparkline({ v: 1, dist: 0.398, desde: d, rec: { datetime_utc: "2026-12-23 05:24" } });
process.stdout.write(JSON.stringify([p("del cráter"), p("del volcán")]));""")
    assert "a 0,4 km del cráter" in o[0] and "del volcán" not in o[0] and "a 0,4 km del volcán" in o[1], o
    assert 'const desde = esPreliminar(v) ? "del volcán" : v.crater_activo ? "del " + v.crater_activo.nombre : "del cráter";' in _f(MOS, "armarGrafico")
    assert "for (const p of datos.pasadas) p.desde = desde;" in _f(MOS, "armarGrafico")
    T = json.dumps(str(FRONT / "tarjeta_grafico.js"))
    r = _node("const T = require(" + T + """);
const p = { t: 1, v: 2, dist: 0.398, desde: "del cráter" }, q = { t: 2, v: 1, dist: 3, desde: "del cráter" };
process.stdout.write(JSON.stringify(T.rotulos([p, q], String, { t: 2, v: 1 }).map(x => x.texto)));""")
    assert r == ["MÁX.: 2 MW · 0,4 km del cráter", "ÚLTIMA · 3,0 km del cráter"], r


# ── H6 ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
VALORES = [0.004, 0.00499, 0.005, 0.006, 0.12, 25.5]
DEBIL = ["<0,01", "<0,01", "0,01", "0,01", "0,12"]


def test_h6_una_deteccion_debil_no_se_escribe_cero():
    for src, f in ((IDX, "mwEvol"), (MOS, "fmtVRP"), (DIA, "mwDiario")):
        o = _node("const esValorCensurado = () => false;\n" + _f(src, f) + "\nprocess.stdout.write(JSON.stringify(DATOS.map(" + f + ")));",
                  VALORES)
        assert o[:5] == DEBIL and o[5].startswith("25,5"), (f, o)
    assert _node(_f(IDX, "mwEvol") + "\nprocess.stdout.write(JSON.stringify([mwEvol(0)]));") == ["0,00"], "un cero sí es cero"


def test_h6_en_los_modulos():
    o = _node("const E = require(" + json.dumps(str(FRONT / "evol_lectura.js")) + "), T = require(" +
              json.dumps(str(FRONT / "tarjeta_grafico.js")) + """);
const fuera = E.rotulos(T, [{ t: 1, y: 0.004, enCrater: true }], { fecha: () => "f" }).map(x => x.texto);
process.stdout.write(JSON.stringify(fuera));""")
    assert o == ["MÁX. Y ÚLTIMA DE NOCHE <0,01 MW"], o
    vk = _t("comparacion_via_k.js")
    num = re.search(r"const num = x => .*;", vk).group(0)
    o = _node(num + "\nprocess.stdout.write(JSON.stringify([num(null), num(0), num(0.004), num(0.87)]));")
    assert o == ["sin dato", "0,00", "<0,01", "0,87"], o


def test_h6_ningun_vrp_de_la_portada_queda_sin_el_ayudante():
    """toFixed(2) sobre una potencia, fuera del ayudante, es la forma de volver a escribir «0,00 MW»."""
    malos = [l.strip()[:120] for l in (IDX + DIA).splitlines()
             if re.search(r"(vrp|Vrp|VRP|max_us|median_us|maxDia\.v)\.toFixed\(2\)", l)]
    assert malos == [], malos


# ── H7 ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_h7_la_tarjeta_preliminar_dice_que_le_falta_la_historia():
    o = _node("""
const esPreliminar = v => v.fuente === "sombra_34", diaCortoCL = () => "3 nov";
let estado = null, t0 = -Infinity, currentPeriodo = {};
const Historia34 = { primerRecordMs: r => (r.length ? r[0] : Infinity), necesita: (d, p) => Number.isFinite(p) && d < p, estado: () => estado };
const Periodo = { intervalo: () => [t0, Infinity] };
""" + _f(IDX, "notaSinHistoria") + """
const S = { name: "S", fuente: "sombra_34" }, L = { name: "L" }, R = [Date.UTC(2026, 10, 3)], out = {};
out.todo = notaSinHistoria(S, R, true); out.sinBarras = notaSinHistoria(S, R, false); out.once = notaSinHistoria(L, R); out.vacio = notaSinHistoria(S, []);
estado = "cargando"; out.cargando = notaSinHistoria(S, R, true);
estado = "lista"; out.lista = notaSinHistoria(S, R); estado = "sin_historia"; out.nada = notaSinHistoria(S, R);
estado = null; out.unida = notaSinHistoria(S, [Date.UTC(2025, 1, 15)]); t0 = Date.UTC(2026, 10, 4); out.mes = notaSinHistoria(S, R);
process.stdout.write(JSON.stringify(out));""")
    assert o["todo"] == "Gráfico sólo desde el 3 nov; lo anterior, en la página del volcán" == o["cargando"], o
    assert o["sinBarras"] == "Sin detecciones desde el 3 nov; lo anterior, en la página del volcán", o
    assert not any(o[k] for k in ("once", "vacio", "lista", "nada", "mes", "unida")), o
    b = _f(IDX, "buildCards")
    assert b.count("avisoHistoria()") == 2, "con barras y sin ellas"
    css = _t("vista_volcan.css")
    assert "vc-sin-historia" in b and not re.search(r"vc-sin-historia[^{]*\{[^}]*display:\s*none", css)


def test_comparacion_y_archivo_escriben_el_menor_que_una_sola_vez():
    """El globo de la comparación pasa por esc(): si num() ya venía escapado se leía «&lt;0,01» (S243)."""
    t = _t("comparacion_via_k.js")
    assert "&lt;0,01" not in t and '"<0,01"' in t
    assert 'r.VRP < 5000 ? "<0,01"' in _t("archivo.html")
