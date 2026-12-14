"""Legibilidad y carga del tablero (S223, auditoría de rendimiento y legibilidad: P6, P8 y P9).

POR QUÉ: el geólogo de turno lee el tablero de noche y a pleno sol, a veces en un celular. El gris secundario
#7a8fa6 sobre las tarjetas #0f3460 daba 3,75:1, bajo el 4,5:1 de WCAG AA, en el 40 % de los textos de index; el texto
blanco de los botones activos sobre #2196f3, 3,12:1; los enlaces «Descargar» #2196f3 sobre la tarjeta, 4,00:1 (P6).
Un enlace con ?volcano= (desde mosaico o compartido por chat) dejaba la página arriba y el detalle 7 pantallas más
abajo en un celular (P8). mosaico.html pedía sus JSON con ?_=Date.now(), así que bajaba todo en cada visita aunque
nada hubiera cambiado (P9). Estas pruebas fijan los tres arreglos.
"""
import re
from pathlib import Path

FE = Path(__file__).resolve().parents[1] / "frontend"
AA = 4.5


def _lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4  # noqa: E731
    r, g, b = map(f, c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _var(src, nombre):
    m = re.search(r"--" + nombre + r":\s*(#[0-9a-fA-F]{6})", src)
    assert m, nombre
    return m.group(1)


def test_la_formula_de_contraste_da_los_valores_medidos():
    # control del instrumento: los pares que fallaban siguen fallando con esta fórmula
    assert round(contraste("#7a8fa6", "#0f3460"), 2) == 3.75
    assert round(contraste("#ffffff", "#2196f3"), 2) == 3.12
    assert round(contraste("#2196f3", "#0f3460"), 2) == 4.00


def test_p6_gris_secundario_pasa_aa_sobre_tarjeta_y_fondos():
    for pagina in ("index.html", "mosaico.html", "diario.html"):
        src = (FE / pagina).read_text(encoding="utf-8")
        muted = _var(src, "muted")
        for fondo in {_var(src, "card") if "--card:" in src else "#0f3460", "#0f3460", "#202c48"}:
            assert contraste(muted, fondo) >= AA, (pagina, muted, fondo, round(contraste(muted, fondo), 2))


def test_p6_index_sin_texto_gris_viejo():
    src = (FE / "index.html").read_text(encoding="utf-8")
    # el gris viejo queda sólo en marcas del mapa y rellenos, nunca como color de texto CSS ni de ejes
    assert not re.search(r"\bcolor\s*:\s*[\"']?#7a8fa6", src), "texto con #7a8fa6 (3,75:1 sobre la tarjeta)"


def test_p6_botones_activos_y_enlaces_de_descarga():
    src = (FE / "index.html").read_text(encoding="utf-8")
    for clase in (".scale-btn.active", ".chart-tab.active"):
        m = re.search(re.escape(clase) + r"\s*\{\s*background:\s*(#[0-9a-fA-F]{6});[^}]*color:\s*#fff", src)
        assert m, clase
        assert contraste("#ffffff", m.group(1)) >= AA, (clase, m.group(1))
    m = re.search(r"\.gallery-list-row a \{\s*color:\s*(#[0-9a-fA-F]{6});", src)
    assert m and contraste(m.group(1), "#0f3460") >= AA, m and m.group(1)


def test_p8_enlace_con_volcan_baja_al_detalle_tras_el_primer_dibujo():
    src = (FE / "index.html").read_text(encoding="utf-8")
    linea = next(l for l in src.splitlines() if l.strip().startswith("renderDetail(); if (new URLSearchParams"))
    assert 'has("volcano")) irAlDetalle();' in linea
    # va en el arranque, justo después de la tabla NRT (no en el refresco automático, que no debe mover la página)
    lineas = src.splitlines()
    i = lineas.index(linea)
    assert lineas[i - 1].strip() == "buildNRTTable();"
    assert src.count('has("volcano")) irAlDetalle();') == 1


def test_p9_mosaico_revalida_en_vez_de_romper_la_cache():
    src = (FE / "mosaico.html").read_text(encoding="utf-8")
    assert '"?_=" + Date.now()' not in src
    m = re.search(r"async function fetchConPlazo\(url[^)]*\) \{(.*?)\n\}", src, re.S)
    assert m
    cuerpo = m.group(1)
    assert cuerpo.count('cache: "no-cache"') == 2, "las dos ramas (con y sin AbortController) revalidan"
