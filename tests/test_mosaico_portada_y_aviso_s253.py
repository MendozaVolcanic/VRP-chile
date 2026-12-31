"""S253 (aprobado por Nicolás el 2026-12-30): el mosaico lleva la portada en la barra fija y no repite lo que ya parpadea."""
from pathlib import Path

MOS = (Path(__file__).resolve().parents[1] / "frontend" / "mosaico.html").read_text(encoding="utf-8")


def test_la_barra_fija_lleva_el_enlace_a_la_portada():
    barra = MOS[MOS.index('<div id="barra-tarjetas"'):][:600]
    assert 'href="index.html" class="nav-link" id="link-index-barra"' in barra


def test_el_aviso_de_dato_nuevo_no_lista_volcanes():
    cuerpo = MOS[MOS.index("function pintarAvisoNuevos()"):MOS.index('window.addEventListener("storage"')]
    assert "● Dato nuevo:" not in cuerpo and "ir-volcan" not in cuerpo
    assert "visto todo" in cuerpo   # control: el botón que apaga los recuadros sigue


def test_la_fecha_del_dato_solo_se_escribe_si_hay_atraso_o_fallas():
    assert 'el_.textContent = problema ? "Dato al " +' in MOS
