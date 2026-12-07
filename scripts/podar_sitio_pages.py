# -*- coding: utf-8 -*-
"""Saca del sitio de GitHub Pages las carpetas de experimentos de data/ (S214, decisión 11 del acta S213, C-504).

POR QUÉ. El sitio publicado tiene un techo de 1 GB y la auditoría S213 lo midió en 0,85 GB sin comprimir, con 520 MB
de carpetas de experimentos `data/_*/` (A/B de sesiones cerradas, el reproceso K histórico de 159 MB) que ningún
operador lee desde el sitio. Además se publicaban por omisión: cualquier carpeta `data/_sNNN_*` nueva entraba sola.
Nicolás decidió no reescribir la historia del repositorio y sacar estos experimentos del sitio.

REGLA. Del árbol del sitio (`_site/`, ya armado por pages-deploy.yml) se borra toda carpeta `data/_*/` que ninguna
página del sitio nombre. Las que una página nombra (`data/_s99_test1_eq16/`, que lee
frontend/experimental/beyond-mirova.html) se quedan, para no romper ninguna página. La lista no se escribe a mano: se
lee de los archivos del propio sitio (html y js), así que una página nueva que lea un experimento lo conserva sola.
Las carpetas sin guion bajo (mirova_equivalent, mirova, experimental_v2, cobertura, ...) no se tocan.

Imprime el tamaño del sitio antes y después, para volver a medir (Nicolás pidió medir otra vez en 3 meses).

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
    try:
        borradas, conservadas, antes, despues = podar(sitio, a.medir)
    except RuntimeError as e:
        print(f"::error::{e}. No se poda ni se publica.")
        return 3
    mb =lambda b: f"{b / 1e6:.1f} MB"
    print(f"Experimentos data/_*/ {'que se sacarían' if a.medir else 'sacados'} del sitio: {len(borradas)} "
          f"({', '.join(borradas) or 'ninguno'})")
    print(f"Conservados porque una página los lee: {', '.join(conservadas) or 'ninguno'}")
    print(f"Tamaño del sitio sin comprimir: antes {mb(antes)}, después {mb(despues)} (techo de GitHub Pages: 1 GB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
