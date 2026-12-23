# -*- coding: utf-8 -*-
"""S234: el lector del archivo público de MIROVA (OSF v2.5) encuentra a cada volcán con el nombre que usa MIROVA.

POR QUÉ APARTE: ese lector necesita pandas, que el flujo diario no instala porque nunca lee ese archivo (se usa a mano,
con --osf). Juntas con las pruebas previas del flujo, estas dos detuvieron la serie de los ocho volcanes (corrida
51375940575). Corren en la CI.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_osf_encuentra_los_nombres_que_mirova_escribe_distinto(tmp_path):
    """Láscar salía sin VRP de MIROVA y sin aviso: el archivo dice «Láscar» y se buscaba «Lascar»."""
    from swir import laboratorio_nhi as L
    nombres = {"Lascar": "Láscar", "NevadosDeChillan": "Chillán, Nevados de", "PlanchonPeteroa": "Planchón-Peteroa",
               "PuyehueCordonCaulle": "Puyehue-Cordón Caulle", "Villarrica": "Villarrica"}
    ruta = tmp_path / "osf.csv"
    filas = "".join(f'"{n}",0,16/03/2020 05:30,2000000,375\n' for n in nombres.values())
    ruta.write_text("Volc_Name,Dayflag,timeUTC,VRP,Resolution\n" + filas, encoding="utf-8")
    for volcan in nombres:
        assert L.vrp_mirova_osf(str(ruta), volcan, -23.36, -67.73) == [["2020-03-16 05:30", 2.0, "375 m"]], volcan


def test_osf_sin_filas_del_volcan_avisa(tmp_path, capsys):
    from swir import laboratorio_nhi as L
    ruta = tmp_path / "osf.csv"
    ruta.write_text('Volc_Name,Dayflag,timeUTC,VRP,Resolution\n"Etna",0,16/03/2020 05:30,2000000,375\n', encoding="utf-8")
    assert L.vrp_mirova_osf(str(ruta), "Tupungatito", -33.4, -69.8) == []
    assert "::warning::" in capsys.readouterr().out
