# -*- coding: utf-8 -*-
"""S241 (aprobado por Nicolás el 2026-12-26): la portada del Laboratorio lista lo que está vivo, con la fecha leída del dato.

POR QUÉ. La portada abría con una serie detenida desde el 2026-11-23. Una fecha escrita a mano repetiría el problema: seguiría
diciendo «al día» cuando la serie se detenga."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
EXP = RAIZ / "frontend" / "experimental"
VIVAS = {"nhi": "nhi.html", "sectores": "sectores.html", "noche": "noche.html"}


def _html():
    return (EXP / "index.html").read_text(encoding="utf-8")


def _node(cuerpo):
    if not shutil.which("node"):
        pytest.skip("sin node")
    js = f"const P = require({json.dumps((EXP / 'portada.js').as_posix())}); const H = Date.parse('2026-12-26T18:00:00Z');" \
         f"(async () => {{ {cuerpo} }})().then((x) => console.log(JSON.stringify(x)));"
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def test_cada_vista_viva_dice_pregunta_limite_y_lugar_de_la_fecha():
    tarjetas = re.findall(r'<article class="vista">.*?</article>', _html(), re.S)
    assert len(tarjetas) == len(VIVAS)
    for (clave, pagina), t in zip(VIVAS.items(), tarjetas):
        assert re.search(rf'<h3><a href="{re.escape(pagina)}">¿[^<]+\?</a></h3>', t), pagina
        assert "Hasta dónde creerle:" in t and f'id="dato-{clave}"' in t
        assert not re.search(r"\b20\d\d\b", t), "la fecha se lee del dato, no se escribe"
        assert (EXP / pagina).is_file()


def test_el_aviso_va_primero_y_la_serie_detenida_al_final_sin_borrarse():
    h = _html()
    aviso, vivas, archivo = h.index("Nada de esto entra a las alertas"), h.index("<article"), h.index("<h2>Archivo</h2>")
    assert aviso < vivas < archivo < h.index('href="serie-detenida.html"')
    vieja = (EXP / "serie-detenida.html").read_text(encoding="utf-8")
    assert "SERIE CONGELADA" in vieja and "data/experimental_v2/" in vieja and 'href="./"' in vieja


def test_los_textos_de_la_ficha_nocturna_no_se_apartan_de_su_pagina():
    pagina = (EXP / "noche.html").read_text(encoding="utf-8")
    assert "4 de 25 noches despejadas sin calor publicado" in pagina and "4 de 25 noches despejadas sin calor publicado" in _html()


def test_la_portada_lee_los_mismos_archivos_que_sus_vistas():
    assert "../data/laboratorio_nhi/" in (EXP / "nhi.js").read_text(encoding="utf-8")
    assert 'fetch("areas/series.json")' in (EXP / "sectores.html").read_text(encoding="utf-8")
    assert "../data/laboratorio_noche/villarrica/" in (EXP / "noche.js").read_text(encoding="utf-8")
    urls = _node("return Object.values(P.VISTAS).flatMap((v) => v[1]);")
    assert urls == ["../data/laboratorio_nhi/indice.json", "areas/series.json",
                    "../data/laboratorio_noche/villarrica/serie.json", "../data/laboratorio_noche/villarrica/estado.json"]


def test_fechas_salen_del_dato_y_nombran_lo_mas_atrasado():
    r = _node("""return [
      P.nhi([{areas: [{nombre: "A (x)", volcan: "V", ultima: "2026-12-25T14:00:00Z"}, {nombre: "B (y)", volcan: "V", ultima: "2026-12-23T14:00:00Z"}]}], H),
      P.sectores([{volcanes: {a: {nombre: "A", noches: {"2026-12-25": {}, "2026-12-24": {}}}, b: {nombre: "B", noches: {"2026-12-25": {}}}}}], H),
      P.noche([{tomas: [{id: "2", fecha_utc: "2026-12-05T03:00:00Z"}, {id: "1", fecha_utc: "2026-11-05T03:00:00Z"}], max_horas_sin_revisar: 60, max_dias_sin_toma: 24}, {revisado_utc: "2026-12-26T12:00:00Z"}], H)];""")
    assert [x["atrasado"] for x in r] == [False, False, False]
    assert r[0]["texto"] == ("Última toma: 25 de diciembre de 2026, hace 1 día. 2 zonas en 1 volcanes. La más atrasada: B, 23 de diciembre de 2026.")
    assert r[1]["texto"] == "Última noche: 25 de diciembre de 2026, 2 volcanes."
    assert r[2]["texto"] == "Última toma: 5 de diciembre de 2026, hace 21 días. Catálogo de USGS revisado el 26 de diciembre de 2026."


def test_una_serie_detenida_se_rotula_atrasada_aunque_otra_zona_siga_al_dia():
    r = _node("""const n = (u, r) => P.noche([{tomas: [{id: "1", fecha_utc: u}], max_horas_sin_revisar: 60, max_dias_sin_toma: 24}, {revisado_utc: r}], H).atrasado;
      return [P.nhi([{areas: [{nombre: "A", volcan: "V", ultima: "2026-12-25T14:00:00Z"}, {nombre: "B", volcan: "V", ultima: "2026-12-07T14:00:00Z"}]}], H).atrasado,
      P.sectores([{volcanes: {a: {nombre: "A", noches: {"2026-12-25": {}}}, b: {nombre: "B", noches: {"2026-12-22": {}}}}}], H).atrasado,
      n("2026-12-25T03:00:00Z", "2026-12-23T12:00:00Z"), n("2026-12-01T03:00:00Z", "2026-12-26T12:00:00Z"), n("2026-12-25T03:00:00Z", null)];""")
    assert r == [True] * 5


def test_el_plazo_del_nhi_es_el_de_su_configuracion():
    cfg = yaml.safe_load((RAIZ / "config/laboratorio_nhi.yaml").read_text(encoding="utf-8"))["frescura"]
    assert _node("return P.MAX_DIAS.nhi;") == cfg["max_dias_s2"]


@pytest.mark.parametrize("respuesta", ["{ok: false, status: 404}", "{ok: true, json: async () => ({})}",
                                       "{ok: true, json: async () => ({areas: [], volcanes: {}, tomas: []})}"])
def test_si_el_archivo_falla_o_viene_vacio_lo_dice(respuesta):
    r = _node(f"""globalThis.fetch = async () => ({respuesta}); const e = {{}};
      globalThis.document = {{getElementById: (i) => e[i] = {{classList: {{add() {{}}, toggle() {{}}}}}}}};
      for (const v in P.VISTAS) await P.pintar(v); return Object.values(e).map((x) => x.textContent);""")
    assert r == ["No se pudo leer la fecha del último dato. Eso no dice nada sobre el volcán."] * 3
