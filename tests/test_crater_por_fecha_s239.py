# -*- coding: utf-8 -*-
"""S239: pestaña «Cráter por fecha» de series.html, con el visor NHI del Laboratorio incrustado.

POR QUÉ. La serie dice cuánto calor hay; el recorte muestra la forma y el tamaño del foco. El visor existía, pero sólo en
el Laboratorio, y con cientos de recortes no se veía de un vistazo cómo cambió. Se cuida que un mes tapado por nube no se
elija si hubo otra toma con calor, que la pestaña no muestre otro volcán, y que abrirla no cambie las series ni el
Laboratorio."""
import json
import re

import test_lab_nhi_visor_no_mezcla_r18_s235 as V
import test_series_volcan_s237 as P

FRONT = P.FRONT


def _mes(tomas):
    return P.M._node("const N = require(%s); process.stdout.write(JSON.stringify(N.unaPorMes(%s).map(t => t.id)));"
                     % (json.dumps(str(FRONT / "experimental" / "nhi_extra.js")), json.dumps(tomas)))


def _t(i, fecha, n, frac=0.0):
    return {"id": i, "fecha_utc": fecha + "T14:00:00Z", "n_total": n, "frac_area_brillante": frac}


def test_un_recorte_por_mes_es_el_de_mas_pixeles_y_van_en_orden():
    assert _mes([_t("c", "2026-02-03", 1), _t("a", "2026-01-05", 0, 0.9), _t("b", "2026-01-20", 7, 0.6), _t("d", "2026-01-25", 4)]) == ["b", "c"]


def test_entre_ceros_se_muestra_el_menos_tapado_y_un_mes_todo_nublado_no_desaparece():
    assert _mes([_t("a", "2026-01-05", 0, 0.9), _t("b", "2026-01-20", 0, 0.1), _t("c", "2026-02-20", 0, 1.0)]) == ["b", "c"]
    sin_area = [{"id": "x", "fecha_utc": "2026-03-01T14:00:00Z", "n_total": 0, "nubes_escena_pct": 90},
                {"id": "y", "fecha_utc": "2026-03-04T14:00:00Z", "n_total": 0, "nubes_escena_pct": 5}]
    assert _mes(sin_area) == ["y"]


def test_el_mayor_del_mes_va_en_area_y_no_en_pixeles():
    s2, landsat = dict(_t("s2", "2026-01-05", 8), pixel_m=20), dict(_t("l", "2026-01-20", 5), pixel_m=30)   # 0,32 contra 0,45 ha
    assert _mes([s2, landsat]) == ["l"] and _mes([landsat, s2]) == ["l"]


def test_cambiar_de_volcan_no_deja_pasos_en_el_historial_del_marco():
    # Con src, «Atrás» devolvía el marco a Láscar mientras el título decía Villarrica.
    r = P._pagina("""
      const red = (u, s) => u.includes('indice.json') ? {areas: [{id: 'l', nombre: 'Láscar, x', volcan: 'Lascar'}, {id: 'v', nombre: 'Villarrica, x', volcan: 'Villarrica'}]} : base(u, s);
      const p = pagina('?volcano=Lascar&vista=crater', red, async () => null), v = [];
      p.document.getElementById('crater-visor').contentWindow = {location: {replace: u => v.push(u), search: '?incrustado=1&area=otra'}}; await espera(150);
      p.ids.volcan.value = 'Villarrica'; p.ids.volcan.oye.change(); await espera(50);
      p.ids['crater-completa'].oye.click();
      process.stdout.write(JSON.stringify([v, p.ids['crater-visor'].src || null, p.ids['crater-completa'].href]), () => process.exit(0));""")
    assert r[0] == ["experimental/nhi.html?incrustado=1&area=l", "experimental/nhi.html?incrustado=1&area=v"] and r[1] is None
    assert r[2] == "experimental/nhi.html?area=otra"


def _visor(busqueda, prueba):
    previo = V.ARNES
    V.ARNES = previo.replace('search: "?area=a"', 'search: "%s"' % busqueda).replace(
        "addEventListener() {} },\n  Chart", "addEventListener() {}, body: { classList: { add(c) { clases.push(c); }, toggle(c, si) { if (si) clases.push(c); } } } },\n  Chart").replace(
        "const red = {", "const clases = [];\nconst red = {", 1)
    assert "const clases" in V.ARNES and "clases.push" in V.ARNES
    try:
        return V._node(prueba)
    finally:
        V.ARNES = previo


def test_incrustado_muestra_solo_el_volcan_pedido_y_un_recorte_por_mes():
    r = _visor("?incrustado=1&area=a", "return [clases, els['sel-area']._h, fichas(), els['tit-mosaico'].textContent, els['sel-periodo'].value];")
    assert r[0] == ["incrustado", "una-area"]
    assert 'value="a"' in r[1] and 'value="b"' not in r[1]
    assert len(r[2]) == 1 and r[2][0].startswith("2026-12-12 3 px")      # diciembre: la toma con 3 píxeles
    assert r[3].startswith("Un recorte por mes") and r[4] == "730"


def test_el_laboratorio_sigue_igual_sin_incrustar():
    r = _visor("?area=a", "return [clases, els['sel-area']._h, fichas().length, els['tit-mosaico'].textContent];")
    assert r[0] == [] and 'value="b"' in r[1] and r[2] == 4 and r[3].startswith("Recortes por fecha, ") and "con calor" in r[3]


def test_la_pestana_abre_el_crater_del_volcan_y_no_pide_las_series_hasta_verlas():
    r = P._pagina("""
      const red = (u, s) => u.includes('indice.json') ? {areas: [{id: 'caulle_x', nombre: 'Cordón Caulle, x', volcan: 'PuyehueCordonCaulle'}, {id: 'lascar_crater', nombre: 'Láscar, cráter', volcan: 'Lascar'}]} : base(u, s);
      const p = pagina('?volcano=Lascar&vista=crater', red, async () => null); await espera(200);
      const m = p.ids['crater-visor'], a = [m.src, m.hidden, p.ids.crater.hidden, p.ids.contenido.className, p.pedidos.some(u => u.includes('data/serie/')), p.urls.at(-1)];
      p.ids['tab-series'].oye.click(); await espera(200);
      const b = [p.ids.crater.hidden, p.ids.contenido.className, p.pedidos.filter(u => u.includes('data/serie/')).length, p.urls.at(-1)];
      p.ids['tab-crater'].oye.click(); p.ids['tab-series'].oye.click(); await espera(100);
      const c = p.pedidos.filter(u => u.includes('data/serie/')).length;
      p.ids['tab-crater'].oye.click(); p.ids.volcan.value = 'Osorno'; p.ids.volcan.oye.change(); await espera(50);
      const f = p.ids['crater-falta'], t = e => typeof e === 'string' ? e : e.textContent + e.hijos.map(t).join('');
      process.stdout.write(JSON.stringify([a, b, c, m.hidden, f.hidden, t(f)]), () => process.exit(0));""")
    assert r[0][0] == "experimental/nhi.html?incrustado=1&area=lascar_crater" and r[0][1:5] == [False, False, "en-crater", False]
    assert "vista=crater" in r[0][5]
    assert r[1][:3] == [True, "", 1] and "vista=" not in r[1][3]
    assert r[2] == 1                                                       # volver a la pestaña no baja todo otra vez
    assert r[3] is True and r[4] is False                                  # Osorno: sin visor, y no queda el de Láscar
    assert r[5].startswith("Osorno todavía no tiene recortes") and "Láscar" in r[5]


def test_sin_la_lista_de_areas_lo_dice_y_no_culpa_al_volcan():
    r = P._pagina("""
      const p = pagina('?volcano=Lascar&vista=crater', (u, s) => u.includes('indice.json') ? null : base(u, s), async () => null); await espera(300);
      process.stdout.write(JSON.stringify([p.ids['crater-falta'].textContent, p.ids['crater-visor'].hidden]), () => process.exit(0));""")
    assert r[0].startswith("No se pudo leer la lista de cráteres") and r[1] is True


def test_la_pestana_dice_que_es_laboratorio_y_que_un_cero_con_nube_no_es_frio():
    s = (FRONT / "series.html").read_text(encoding="utf-8")
    trozo = s[s.index('<section id="crater"'):s.index("</section>", s.index('<section id="crater"'))]
    assert "Laboratorio" in trozo and "No es MIROVA" in trozo and "no quiere decir que esté frío" in re.sub(r"\s+", " ", trozo)
