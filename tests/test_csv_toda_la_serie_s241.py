# -*- coding: utf-8 -*-
"""S241 (A1, aprobado por Nicolás el 2026-12-26): «CSV de toda la serie» entrega toda la serie o no entrega nada.

POR QUÉ. Al abrir la página de un volcán sólo están cargados unos 100 días. El botón exportaba eso y quien citara el dato
creía tener la serie desde febrero de 2025 (Nevados de Chillán: 1.778 filas de 8.230). Fija: (1) el botón lee la serie
completa y no lo cargado; (2) si falta una parte no se baja nada y el botón lo dice; (3) el nombre lleva el rango de fechas.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

IDX = (Path(__file__).resolve().parents[1] / "frontend" / "index.html").read_text(encoding="utf-8")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="se prueba con node")


def _correr(leer, final=None):
    a = IDX.index("function nombreCsvVolcan(")
    codigo = IDX[a:IDX.index("// ── S228: un CSV con todas las pasadas", a)]
    js = codigo + """
const boton = n => ({ textContent: "CSV de toda la serie", dataset: { serieCompleta: n }, title: "" });
const bajadas = [], b = boton("X"), enPagina = [b], document = { querySelectorAll: () => enPagina };
const exportCSV = (v, r) => bajadas.push(nombreCsvVolcan(v, r) + ":" + r.length);
let leerSerieCompleta = async () => { """ + leer + """ };
""" + (final or """(async () => { await exportarSerieCompleta({ name: "X" }, b); const uno = b.textContent;
  leerSerieCompleta = async () => ({ records: [{ datetime_utc: "2026-01-01 05:00" }], faltas: [] });
  await exportarSerieCompleta({ name: "X" }, b);
  console.log(JSON.stringify({ bajadas, uno, dos: b.textContent, off: b.disabled, vacio: nombreCsvVolcan({ name: "X" }, []) })); })();""")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_el_boton_no_exporta_lo_cargado():
    assert "exportarSerieCompleta(v, csvAllBtn)" in IDX and "exportCSV(v, d.records)" not in IDX
    assert "a.download = nombreCsvVolcan(volcano, records);" in IDX


def test_serie_completa_con_rango_en_el_nombre():
    o = _correr('return { records: [{ datetime_utc: "2026-12-26 06:06" }, { datetime_utc: "2025-02-15 05:00" }], faltas: [] };')
    assert o["bajadas"][0] == "X_VRP_2025-02-15_a_2026-12-26.csv:2" and o["uno"] == "CSV de toda la serie" and o["off"] is False
    assert o["vacio"] == "X_VRP_sin_pasadas.csv"


@pytest.mark.parametrize("leer", ['return { records: [{ datetime_utc: "2026-12-26 06:06" }], faltas: ["historia: HTTP 500"] };',
                                  'return { records: [], faltas: [] };', 'throw new Error("red");'])
def test_serie_cortada_no_se_baja_y_se_puede_reintentar(leer):
    o = _correr(leer)
    assert len(o["bajadas"]) == 1 and "No se pudo leer la serie completa" in o["uno"] and o["off"] is False
    assert o["dos"] == "CSV de toda la serie"


def test_si_la_pagina_se_redibuja_mientras_baja_el_aviso_no_se_pierde():
    """S242: el botón tocado desaparece al redibujar; el nuevo dice «bajando» y después la falla, y el de otro volcán no se entera."""
    o = _correr('await new Promise(r => setTimeout(r, 20)); throw new Error("red");', """(async () => {
  const p = exportarSerieCompleta({ name: "X" }, b), nuevo = boton("X"), otro = boton("Y");
  pintarBotonSerie(nuevo); pintarBotonSerie(otro); enPagina.splice(0, 1, nuevo, otro);
  const durante = [nuevo.textContent, nuevo.disabled]; await exportarSerieCompleta({ name: "X" }, nuevo);   // segundo toque: no repite
  await p; console.log(JSON.stringify({ durante, fin: nuevo.textContent, off: nuevo.disabled, title: nuevo.title, otro: otro.textContent })); })();""")
    assert o["durante"] == ["Bajando la serie completa…", True]
    assert "No se pudo leer la serie completa" in o["fin"] and o["off"] is False and o["title"] == "red"
    assert o["otro"] == "CSV de toda la serie"
