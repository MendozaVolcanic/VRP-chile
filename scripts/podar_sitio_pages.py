# -*- coding: utf-8 -*-
"""Saca del sitio de GitHub Pages lo de data/ que ninguna página lee: las carpetas de experimentos (S214, decisión 11 del acta S213, C-504).

POR QUÉ. El sitio publicado tiene un techo de 1 GB y la auditoría S213 lo midió en 0,85 GB sin comprimir, con 520 MB
de carpetas de experimentos `data/_*/` (A/B de sesiones cerradas, el reproceso K histórico de 159 MB) que ningún
operador lee desde el sitio. Además se publicaban por omisión: cualquier carpeta `data/_sNNN_*` nueva entraba sola.
Nicolás decidió no reescribir la historia del repositorio y sacar estos experimentos del sitio.

REGLA. Del árbol del sitio (`_site/`, ya armado por pages-deploy.yml) se borra toda carpeta `data/_*/` que ninguna
página del sitio nombre. Las que una página nombra (`data/_s99_test1_eq16/`, que lee
frontend/experimental/beyond-mirova.html) se quedan, para no romper ninguna página. La lista no se escribe a mano: se
lee de los archivos del propio sitio (html y js), así que una página nueva que lea un experimento lo conserva sola.
Las carpetas sin guion bajo (mirova, experimental_v2, cobertura, ...) no se tocan, porque son las que lee el tablero, con dos
excepciones:

VOLCANES SIN PUBLICACIÓN PROPIA (S237, decisión 6 de S236, aprobada por Nicolás el 2026-12-24). data/mirova_equivalent/
guarda, además de los 11 con MIROVA, una semana de abril de 2026 de otros 34 volcanes, medida con el detector de entonces.
El tablero muestra a esos volcanes desde la sombra diaria, así que ninguna página lee esos archivos, pero quien los bajara
por su dirección creería ver el estado del volcán. Del sitio sale todo `<volcán>.json` de esa carpeta que no esté marcado
`hasMirova: true` en volcanes.js (la misma marca con que el tablero elige la carpeta) y que ninguna página pida por su
nombre. En el repositorio se quedan. Si la lista no se puede leer, o nombra un volcán sin archivo, no se saca ninguno y se
avisa: publicar de más no daña, y dejar al tablero sin un volcán sí.

SERIE RETIRADA (S237, aprobado por Nicolás el 2026-12-25). data/experimental/ (84 MB) es la serie del laboratorio con la
configuración anterior a S124. El laboratorio lee data/experimental_v2/ y a la vieja sólo la nombra en un texto. Sale del
sitio y se queda en el repositorio. Si una página vuelve a pedirla, se publica y se avisa.

Imprime el tamaño del sitio antes y después, para volver a medir (se vuelve a medir en 3 meses).

Uso: python scripts/podar_sitio_pages.py _site [--medir]   (--medir: no borra, sólo informa)
Salida: 0 bien; 2 sin data/; 3 sin páginas o con una carpeta nombrada que falta (el deploy no publica).
Prueba: tests/test_pages_sin_experimentos_s214.py.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

PATRON = re.compile(r"data/(_[A-Za-z0-9_\-]+)")
CARPETA_11 = "mirova_equivalent"
RETIRADAS = ("experimental",)
# Un pedido, no una mención: tras la carpeta sigue un nombre, una variable o el cierre de la cadena de texto.
PEDIDO_CARPETA = r"data/%s(?:[\"'`]|/[\"'`$\w])"
CON_MIROVA = re.compile(r'\{[^{}]*?\bname:\s*"(\w+)"[^{}]*?\bhasMirova:\s*true\b[^{}]*\}')
PEDIDO = re.compile(r"data/" + CARPETA_11 + r"/(\w+?)(?:_recent)?\.json")


def tamano(p: Path) -> int:
    if p.is_file():
        return p.stat().st_size
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def nombradas(sitio: Path) -> set:
    """Carpetas data/_*/ que nombra alguna página o script del sitio (fuera de data/)."""
    out = set()
    for f in sitio.rglob("*"):
        if f.is_file() and f.suffix in (".html", ".js") and "data" not in f.relative_to(sitio).parts[:1]:
            out |= set(PATRON.findall(f.read_text(encoding="utf-8", errors="ignore")))
    return out


def paginas(sitio: Path) -> list:
    """Archivos html y js del sitio fuera de data/: de ellos sale la lista de lo que se lee."""
    return [f for f in sitio.rglob("*") if f.is_file() and f.suffix in (".html", ".js")
            and "data" not in f.relative_to(sitio).parts[:1]]


def publicados(sitio: Path) -> set:
    """Volcanes que el tablero lee de data/mirova_equivalent/: los marcados `hasMirova: true` en volcanes.js."""
    f = sitio / "volcanes.js"
    texto = re.sub(r"(?m)(?<!:)//.*$", "", f.read_text(encoding="utf-8")) if f.is_file() else ""   # sin comentarios
    nombres = CON_MIROVA.findall(texto)
    # Cada marca tiene que haber dado un nombre: una entrada escrita de otra forma se perdería sin aviso.
    return set(nombres) if len(nombres) == len(re.findall(r"(?<!\.)\bhasMirova\b(?!:\s*false\b)", texto)) else set()


def sobrantes(sitio: Path):
    """(archivos de data/mirova_equivalent/ que ninguna página lee, aviso o None). Con aviso, la lista va vacía."""
    archivos = {p.stem: p for p in sorted((sitio / "data" / CARPETA_11).glob("*.json"))}
    if not archivos:
        return [], None
    lee = publicados(sitio)
    if not lee or lee - set(archivos):
        return [], (f"no se sacó ningún volcán de data/{CARPETA_11}: " + (f"volcanes.js nombra sin archivo a "
                    f"{', '.join(sorted(lee - set(archivos)))}" if lee else "no se leyó la lista de volcanes.js"))
    for p in paginas(sitio):
        lee |= set(PEDIDO.findall(p.read_text(encoding="utf-8", errors="ignore")))
    return [p for v, p in archivos.items() if v not in lee], None


def retiradas_que_se_piden(sitio: Path) -> set:
    """Carpetas de RETIRADAS que alguna página pide (nombrarlas en un texto o un comentario no cuenta)."""
    textos = [p.read_text(encoding="utf-8", errors="ignore") for p in paginas(sitio)]
    return {c for c in RETIRADAS if any(re.search(PEDIDO_CARPETA % c, t) for t in textos)}


def podar(sitio: Path, medir: bool = False):
    """(borradas, conservadas, bytes_antes, bytes_despues). Con medir=True no borra nada.

    RuntimeError, sin borrar nada, si el sitio no tiene páginas (no hay con qué decidir qué se lee) o si una página nombra
    una carpeta data/_*/ que no está en el sitio (la página quedaría rota). Verificador de #1219: antes salía 0 y el
    deploy publicaba igual."""
    data = sitio / "data"
    candidatas = sorted(p for p in data.glob("_*") if p.is_dir()) if data.is_dir() else []
    if not paginas(sitio):
        raise RuntimeError(f"{sitio} no tiene páginas html ni js fuera de data/: el sitio no se armó entero")
    usadas = nombradas(sitio)
    faltan = sorted(n for n in usadas if not (data / n).is_dir())
    if faltan:
        raise RuntimeError(f"una página nombra carpetas que no están en {data}: {', '.join(faltan)}")
    antes = tamano(sitio)
    borradas, conservadas, liberado = [], [], 0
    for p in candidatas:
        if p.name in usadas:
            conservadas.append(p.name)
            continue
        liberado += tamano(p)
        borradas.append(p.name)
        if not medir:
            shutil.rmtree(p)
    for c in set(RETIRADAS) - retiradas_que_se_piden(sitio):
        if (data / c).is_dir():
            liberado += tamano(data / c)
            if not medir:
                shutil.rmtree(data / c)
    for p in sobrantes(sitio)[0]:
        liberado += tamano(p)
        if not medir:
            p.unlink()
    return borradas, conservadas, antes, antes - liberado


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sitio")
    ap.add_argument("--medir", action="store_true")
    a = ap.parse_args(argv)
    sitio = Path(a.sitio)
    if not (sitio / "data").is_dir():
        print(f"::error::{sitio}/data no existe: el sitio no se armó")
        return 2
    fuera, aviso = sobrantes(sitio)
    if aviso:
        print(f"::warning::{aviso}")
    pedidas = retiradas_que_se_piden(sitio)
    for c in sorted(pedidas):
        print(f"::warning::una página pide data/{c}/, una serie retirada: se publica igual")
    retiradas = [c for c in RETIRADAS if c not in pedidas and (sitio / "data" / c).is_dir()]
    try:
        borradas, conservadas, antes, despues = podar(sitio, a.medir)
    except RuntimeError as e:
        print(f"::error::{e}. No se poda ni se publica.")
        return 3
    mb =lambda b: f"{b / 1e6:.1f} MB"
    print(f"Experimentos data/_*/ {'que se sacarían' if a.medir else 'sacados'} del sitio: {len(borradas)} "
          f"({', '.join(borradas) or 'ninguno'})")
    print(f"Conservados porque una página los lee: {', '.join(conservadas) or 'ninguno'}")
    print(f"Volcanes que el tablero no lee de data/{CARPETA_11}, {'que se sacarían' if a.medir else 'sacados'} del sitio: "
          f"{len(fuera)} ({', '.join(p.stem for p in fuera) or 'ninguno'})")
    print(f"Series retiradas {'que se sacarían' if a.medir else 'sacadas'} del sitio: {', '.join(retiradas) or 'ninguna'}")
    print(f"Tamaño del sitio sin comprimir: antes {mb(antes)}, después {mb(despues)} (techo de GitHub Pages: 1 GB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
