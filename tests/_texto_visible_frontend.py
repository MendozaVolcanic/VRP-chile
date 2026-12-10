# -*- coding: utf-8 -*-
"""S215: extractor del texto que ve el operador en `frontend/` (para pruebas de rótulos).

POR QUÉ. Las pruebas de estilo del tablero (sin guiones largos, sin cifras fijas de volcanes) tienen que mirar sólo lo
que se muestra: el texto y los atributos del HTML, y los literales de cadena del JavaScript (que terminan en
`textContent`, `innerHTML`, `title`, popups, CSV y KMZ). Los comentarios (`//`, `/* */`, `<!-- -->`) y las expresiones
regulares son código y no se muestran. Un grep por línea no distingue un comentario de un texto; este extractor sí.

QUÉ DEVUELVE. `textos(ruta)` da una lista de (línea, texto, tipo) con tipo en {"html", "css", "js", "json"}. El texto
del HTML y de los literales de JS sale ya decodificado: entidades (`&mdash;`) y escapes (`\\u2014`, `\\u{2014}`).

Hojas `.css` sueltas y bloques `<style>` (S215, s215-lab): cada línea sin los comentarios `/* */` y con los escapes de
CSS (`\\2014`) decodificados, porque un `content:` lleva su texto a la pantalla. Archivos `.json`: sus cadenas (claves
y valores), leídas como literales de JS con sus escapes; lo que el tablero toma de ahí puede terminar en un rótulo.
Desde S217 también los `.geojson` de las capas de agua, con la misma lectura que un `.json`.
"""
import html
import re
from pathlib import Path

_ESC_U = re.compile(r"\\u\{([0-9a-fA-F]+)\}|\\u([0-9a-fA-F]{4})|\\x([0-9a-fA-F]{2})")
# Después de estos caracteres (o de estas palabras) un «/» abre una expresión regular, no una división.
_PREVIO_REGEX = set("(,=:[!&|?{};+-*%<>~^")
_PALABRAS_REGEX = {"return", "typeof", "case", "do", "else", "in", "of", "new", "delete", "void", "throw", "yield",
                   "await"}


def _decodificar_js(s):
    def rep(m):
        cod = m.group(1) or m.group(2) or m.group(3)
        return chr(int(cod, 16))
    return html.unescape(_ESC_U.sub(rep, s))


def literales_js(src, linea0=1):
    """(línea, contenido) de cada cadena y plantilla de `src`, sin comentarios ni expresiones regulares.

    En una plantilla, cada tramo de texto entre `${...}` sale por separado; el código de adentro se recorre igual que
    el resto (sus cadenas también salen)."""
    out = []
    i, n = 0, len(src)
    linea = linea0
    pila = [["code", 0]]          # ("code", profundidad de llaves) o ("tpl",)
    previo = ""                   # último carácter significativo del código
    palabra = ""                  # última palabra del código
    buf, buf_linea = [], linea
    while i < n:
        c = src[i]
        modo = pila[-1][0]
        if modo == "tpl":
            if c == "\\":
                buf.append(src[i:i + 2]); linea += src[i:i + 2].count("\n"); i += 2; continue
            if c == "`":
                out.append((buf_linea, _decodificar_js("".join(buf)))); buf = []
                pila.pop(); previo = ")"; palabra = ""; i += 1; continue
            if c == "$" and src[i + 1:i + 2] == "{":
                out.append((buf_linea, _decodificar_js("".join(buf)))); buf = []
                pila.append(["code", 0]); previo = "("; palabra = ""; i += 2; continue
            if c == "\n":
                linea += 1
            buf.append(c); i += 1; continue
        # modo código
        if c == "\n":
            linea += 1; i += 1; continue
        if c in " \t\r":
            i += 1; continue
        if src.startswith("//", i):
            j = src.find("\n", i); i = n if j < 0 else j; continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2); j = n if j < 0 else j + 2
            linea += src[i:j].count("\n"); i = j; continue
        if c in "'\"":
            j, ini = i + 1, linea
            while j < n and src[j] != c:
                if src[j] == "\\":
                    j += 1
                if j < n and src[j] == "\n":
                    linea += 1
                j += 1
            out.append((ini, _decodificar_js(src[i + 1:j])))
            i = j + 1; previo = ")"; palabra = ""; continue
        if c == "`":
            pila.append(["tpl"]); buf, buf_linea = [], linea; i += 1; continue
        if c == "/" and (previo == "" or previo in _PREVIO_REGEX or palabra in _PALABRAS_REGEX):
            j, clase = i + 1, False
            while j < n and src[j] != "\n":
                if src[j] == "\\":
                    j += 2; continue
                if src[j] == "[":
                    clase = True
                elif src[j] == "]":
                    clase = False
                elif src[j] == "/" and not clase:
                    break
                j += 1
            j += 1
            while j < n and src[j].isalpha():
                j += 1
            i = j; previo = ")"; palabra = ""; continue
        if c == "{":
            pila[-1][1] += 1
        elif c == "}":
            if pila[-1][1] == 0 and len(pila) > 1:
                pila.pop(); buf, buf_linea = [], linea; i += 1; continue
            pila[-1][1] -= 1
        if c.isalnum() or c in "_$":
            j = i
            while j < n and (src[j].isalnum() or src[j] in "_$"):
                j += 1
            palabra = src[i:j]; previo = "a"; i = j; continue
        previo = c; palabra = ""; i += 1
    return out


def _blanquear(texto):
    """Mismo largo de líneas, sin contenido: para sacar un tramo sin correr los números de línea."""
    return re.sub(r"[^\n]", " ", texto)


_ESC_CSS = re.compile(r"\\([0-9a-fA-F]{1,6}) ?")


def _lineas_css(src, linea0=1):
    """(línea, texto) de cada línea no vacía de un CSS, sin comentarios y con los escapes `\\2014` decodificados."""
    src = re.sub(r"/\*.*?\*/", lambda m: _blanquear(m.group(0)), src, flags=re.S)
    out = []
    for k, l in enumerate(src.split("\n")):
        if l.strip():
            out.append((linea0 + k, _ESC_CSS.sub(lambda m: chr(int(m.group(1), 16)), l)))
    return out


def textos(ruta):
    ruta = Path(ruta)
    src = ruta.read_text(encoding="utf-8")
    if ruta.suffix == ".js":
        return [(ln, t, "js") for ln, t in literales_js(src)]
    if ruta.suffix in (".json", ".geojson"):   # S217: las capas de agua (frontend/agua/*.geojson) son JSON
        return [(ln, t, "json") for ln, t in literales_js(src)]
    if ruta.suffix == ".css":
        return [(ln, t, "css") for ln, t in _lineas_css(src)]
    out = []
    src = re.sub(r"<!--.*?-->", lambda m: _blanquear(m.group(0)), src, flags=re.S)

    def _script(m):
        abre, cuerpo = m.group(1), m.group(2)
        if "src=" not in abre:
            linea0 = src.count("\n", 0, m.start(2)) + 1
            out.extend((ln, t, "js") for ln, t in literales_js(cuerpo, linea0))
        return abre + _blanquear(cuerpo) + "</script>"
    src = re.sub(r"(<script\b[^>]*>)(.*?)</script>", _script, src, flags=re.S | re.I)

    def _style(m):
        linea0 = src.count("\n", 0, m.start(2)) + 1
        out.extend((ln, t, "css") for ln, t in _lineas_css(m.group(2), linea0))
        return m.group(1) + _blanquear(m.group(2)) + "</style>"
    src = re.sub(r"(<style\b[^>]*>)(.*?)</style>", _style, src, flags=re.S | re.I)
    for k, l in enumerate(src.split("\n"), 1):
        if l.strip():
            out.append((k, html.unescape(l), "html"))
    return sorted(out)
