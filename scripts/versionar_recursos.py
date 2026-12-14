"""Sufijo de versión por contenido en los <script> y <link> locales de las páginas del sitio publicado (S223).

POR QUÉ: GitHub Pages sirve todo con `Cache-Control: max-age=600` y sin versión en el nombre. El navegador guarda cada
archivo por separado, así que durante diez minutos tras un despliegue puede juntar un index.html nuevo con un .js viejo
(o al revés) que guardó en otro momento: se vio el 2026-12-13 con crater_no_medido.js. Con `?v=<huella>` en la
referencia, la página nueva pide una dirección nueva y el navegador no puede reusar la copia vieja; un archivo que no
cambió conserva su dirección y su caché. La huella es del contenido (sha256, 10 caracteres hexadecimales), no de la
fecha ni del commit: un despliegue que no toca un .js no obliga a bajarlo de nuevo.

Sólo cambia el artefacto que se publica (el `_site` de .github/workflows/pages-deploy.yml), nunca frontend/: las citas
archivo:línea del repo (guard G8) apuntan a frontend/index.html. El reemplazo no agrega ni quita líneas.

Qué toca: atributos src="..." y href="..." de las páginas .html del sitio cuyo valor es una ruta relativa local (sin
esquema, sin «//», sin «/» inicial, sin «?» ni «#») a un .js o .css que existe junto a la página. Lo demás (CDN,
enlaces entre páginas, JSON que el código pide con fetch) queda igual.

Uso: python scripts/versionar_recursos.py <carpeta_del_sitio>
Prueba: tests/test_versionar_recursos_s223.py
"""
import hashlib
import os
import re
import sys

# El valor del atributo: relativo, sin consulta ni ancla, terminado en .js o .css.
PATRON = re.compile(r'''(\b(?:src|href)=)(["'])([^"'?#:]+?\.(?:js|css))\2''')


def huella(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:10]


def versionar_html(texto, carpeta_html, cache=None):
    """Devuelve (texto_nuevo, n_cambios). `carpeta_html` resuelve las rutas relativas."""
    cache = {} if cache is None else cache
    n = 0

    def cambiar(m):
        nonlocal n
        valor = m.group(3)
        if valor.startswith("/") or valor.startswith("//"):
            return m.group(0)
        ruta = os.path.normpath(os.path.join(carpeta_html, valor))
        if not os.path.isfile(ruta):
            return m.group(0)
        if ruta not in cache:
            cache[ruta] = huella(ruta)
        n += 1
        return f"{m.group(1)}{m.group(2)}{valor}?v={cache[ruta]}{m.group(2)}"

    return PATRON.sub(cambiar, texto), n


def versionar_sitio(sitio, log=print):
    cache = {}
    total = 0
    for raiz, dirs, archivos in os.walk(sitio):
        # data/ e imagenes/ no tienen páginas propias del tablero y son la mayor parte del sitio
        if os.path.normpath(raiz) == os.path.normpath(sitio):
            dirs[:] = [d for d in dirs if d not in ("data", "imagenes")]
        for nombre in archivos:
            if not nombre.endswith(".html"):
                continue
            ruta = os.path.join(raiz, nombre)
            with open(ruta, encoding="utf-8", newline="") as f:
                texto = f.read()
            nuevo, n = versionar_html(texto, raiz, cache)
            if n:
                if nuevo.count("\n") != texto.count("\n"):
                    raise RuntimeError(f"{ruta}: el reemplazo cambió el número de líneas")
                with open(ruta, "w", encoding="utf-8", newline="") as f:
                    f.write(nuevo)
                log(f"  {os.path.relpath(ruta, sitio)}: {n} referencias con versión")
                total += n
    log(f"versionar_recursos: {total} referencias con ?v=<huella> en {sitio}")
    return total


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or not os.path.isdir(argv[0]):
        print("uso: python scripts/versionar_recursos.py <carpeta_del_sitio>", file=sys.stderr)
        return 2
    versionar_sitio(argv[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
