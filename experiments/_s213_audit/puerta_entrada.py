#!/usr/bin/env python
"""Puerta de entrada de la auditoria integral S213: lista de pendientes heredados.

POR QUE existe: la auditoria S213 corre en siete frentes (A a G). Cada frente tiene que
revisar primero lo que las auditorias anteriores dejaron sin hacer o sin verificar, y esa
lista no se arma a mano (una lista a mano omite justo lo incomodo). Este script la arma
leyendo cuatro fuentes DESDE GIT (no desde el disco: el checkout local se atrasa, A25/A52):

  1. docs/AUDIT_S179.md  §2 (decisiones) y §5 (para los planes)
  2. docs/ACTA_CIERRE_AUDITORIA_CODEX_*.md (rondas 2 a 11): tablas de estado y de acta
  3. docs/MIROVA_DIVERGENCES.md: divergencias D cuyo encabezado dice ABIERTA
  4. tasks/BLOQUE_ARRANQUE_S213.md  §d (problemas abiertos e hipotesis)

Salida: puerta_entrada.csv (una fila por pendiente). Re-ejecutable y determinista:
las fuentes se fijan por hash de commit, el orden de filas es el orden de lectura.

CONTROL: una fuente con 0 filas casi siempre es un parser roto, no ausencia. Si una fuente
no se puede leer o da 0 filas, el script sale con codigo 1.

Uso:  python puerta_entrada.py        (con MSYS_NO_PATHCONV=1 si se corre desde Git Bash)
"""
import csv
import os
import re
import subprocess
import sys
import unicodedata
from collections import Counter, OrderedDict

REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
SALIDA_DIR = os.path.join(REPO, "experiments", "_s213_audit")
CSV_PATH = os.path.join(SALIDA_DIR, "puerta_entrada.csv")

# Commits fijados por el encargo (no ramas moviles: el resultado debe ser reproducible).
MAIN = "e956bd92364a2f460b7097304c1cad1003b9fc8d"          # origin/main
ACTIVO = "fcca5106e906655bef75194ce1f3429c4a8586dd"        # origin/loop/activo

COLUMNAS = ["id_origen", "fuente", "ref_git", "linea", "texto_corto",
            "estado_declarado", "frente_sugerido", "regla_asignacion"]

# ---------------------------------------------------------------------------
# Reglas de asignacion de frente (por palabras clave, declaradas aqui).
# Se comparan contra el texto SIN tildes y en minusculas (las siglas como MW se
# escriben en minuscula y con \b). Si calza en varios frentes, gana el
# PRIMERO de ORDEN_FRENTES y los demas se anotan en regla_asignacion.
# ORDEN_FRENTES va de vocabulario mas especifico a mas generico: MIROVA (D) y
# documento (B) aparecen en casi todo y se tragarian a los demas si fueran primeros;
# E (cierres) va primero porque su vocabulario es exacto y es el frente mas facil de
# dejar vacio.
# ---------------------------------------------------------------------------
ORDEN_FRENTES = ["E", "A", "C", "F", "G", "B", "D"]
REGLAS = {
    "A": [r"tablero", r"index\.html", r"diario\.html", r"mosaico", r"\bkmz\b", r"visor",
          r"frontend", r"\.js\b", r"miniatura", r"tarjeta", r"preliminar", r"\bcsv del tablero",
          r"cobertura publicada", r"capas?\b", r"rotulo", r"exportacion"],
    "B": [r"claude\.md", r"\bficha\b", r"docstring", r"documento", r"documental",
          r"\bacta\b", r"mission", r"divergences", r"lessons\.md", r"por que\b", r"semantica"],
    "C": [r"token", r"\bcron\b", r"actions", r"\blance\b", r"\bcmr\b", r"\bterra\b", r"\baqua\b",
          r"\bpages\b", r"workflow", r"timeout", r"\.yml\b", r"\bplazo\b", r"nrt4|nrt3",
          r"earthdata", r"concurrencia", r"descarga", r"presupuesto", r"vigilancia",
          r"\bstandard\b", r"\bnrt\b", r"store\.py", r"\bci\b", r"rebasar", r"\bmerge", r"corrida"],
    "D": [r"mirova", r"perdida", r"sobrepublic", r"posicion", r"\bswir\b", r"\bocr\b",
          r"paridad", r"protegida", r"recall", r"falsa alarma", r"falso positivo", r"\bvia\b",
          r"guardia", r"juzgada", r"alerta", r"\bd-9\b"],
    "E": [r"cerrad", r"agotad", r"no reabrir", r"\bfiel\b", r"irreducible", r"cierre",
          r"ya cerrado", r"sellad", r"regla de reversion"],
    "F": [r"sombra", r"\b34\b", r"\b42\b", r"\b87\b", r"experimental", r"laboratorio",
          r"\bvara\b", r"etapa 1"],
    "G": [r"unidad", r"constante", r"umbral", r"coeficiente", r"\bmw\b", r"\bk1\b",
          r"wooster", r"area de pixel", r"magnitud", r"\bvrp\b", r"saturad|saturacion",
          r"banda", r"compuerta", r"sigma", r"\bfondo\b", r"radiancia", r"\bpiso\b",
          r"temperatura", r"\bnti\b", r"calibra", r"\broi1?\b", r"grilla", r"\barea\b", r"bow tie", r"geolocaliz"],
}
REGLAS_COMPILADAS = {f: [re.compile(p) for p in ps] for f, ps in REGLAS.items()}


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn").lower()


def limpiar(s):
    """Quita marcas markdown y los guiones largos y medios (regla del usuario)."""
    s = s.replace("**", "").replace("\u2014", ":").replace("\u2013", "-")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def corto(s, n=200):
    s = limpiar(s)
    return s if len(s) <= n else s[:n - 3].rstrip() + "..."


def asignar_frente(texto):
    t = sin_tildes(texto)
    hits = OrderedDict()
    for f in ORDEN_FRENTES:
        palabras = [p.pattern for p in REGLAS_COMPILADAS[f] if p.search(t)]
        if palabras:
            hits[f] = palabras
    if not hits:
        return "SIN_FRENTE", "ninguna palabra clave calza"
    primero = next(iter(hits))
    otros = [f"{f}[{','.join(p[:2])}]" for f, p in list(hits.items())[1:]]
    regla = f"primero {primero}[{','.join(hits[primero][:3])}] (orden {''.join(ORDEN_FRENTES)})"
    if otros:
        regla += "; tambien " + " ".join(otros)
    return primero, regla


# ---------------------------------------------------------------------------
# Lectura desde git
# ---------------------------------------------------------------------------
def git_show(ref, ruta):
    r = subprocess.run(["git", "-C", REPO, "show", f"{ref}:{ruta}"],
                       capture_output=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8").replace("\r\n", "\n")


def git_ls(ref, carpeta):
    r = subprocess.run(["git", "-C", REPO, "ls-tree", "--name-only", ref, carpeta + "/"],
                       capture_output=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
    if r.returncode != 0:
        return []
    return [x for x in r.stdout.decode("utf-8").split("\n") if x]


def leer_con_respaldo(ruta, refs):
    """Prueba cada ref en orden; devuelve (texto, ref_usada) o (None, None)."""
    for ref in refs:
        t = git_show(ref, ruta)
        if t is not None:
            return t, ref
    return None, None


# ---------------------------------------------------------------------------
# Tablas markdown
# ---------------------------------------------------------------------------
SEP = re.compile(r"^\|[\s:|-]+\|\s*$")


def celdas(linea):
    """Separa una fila markdown en celdas, respetando `codigo` y \\|."""
    s = linea.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    out, cur, en_cod, i = [], [], False, 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("|")
            i += 2
            continue
        if c == "`":
            en_cod = not en_cod
        if c == "|" and not en_cod:
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
        i += 1
    out.append("".join(cur).strip())
    return out


def tablas(lineas):
    """Itera (seccion, encabezado_celdas, [(nro_linea, celdas)...]) de cada tabla."""
    sec = ""
    i = 0
    while i < len(lineas):
        l = lineas[i]
        if l.startswith("#"):
            sec = l.lstrip("# ").strip()
        if l.startswith("|") and i + 1 < len(lineas) and SEP.match(lineas[i + 1]):
            hdr = celdas(l)
            filas = []
            j = i + 2
            while j < len(lineas) and lineas[j].startswith("|"):
                filas.append((j + 1, celdas(lineas[j])))
                j += 1
            yield sec, hdr, filas
            i = j
            continue
        i += 1


def n(s):
    return sin_tildes(s)


FRASE_ABIERTO = re.compile(r"abiert|latente|deuda|pendiente|se mantiene|parcial|sin duen|"
                           r"declarad|limite|\bsin dato\b|en parte")
FRASE_CERRADO = re.compile(r"^\W*(corregid|cerrad|resuelt|hecho)")


def fila_estado_abierta(estado):
    e = n(estado)
    if FRASE_CERRADO.match(e) and not FRASE_ABIERTO.search(e):
        return False
    return True


FRASE_DECISION = re.compile(r"acept|deuda|abiert|latente|pendiente|gravedad 1|decid|nicolas|quedan|"
                            r"limite declarado")


def decision_pendiente(titulo, propuesta, resto):
    """Fila de acta pendiente: dice aceptar/deuda/abierta/etc. y no es solo 'hecho' ni 'Ronda N terminada'."""
    if re.match(r"^ronda \d+$", n(titulo).strip()):
        return False
    p = n(propuesta)
    if re.match(r"^\W*hecho", p) and not re.search(r"quedan|limite|deuda|pendiente", p):
        return False
    return bool(FRASE_DECISION.search(p + " " + n(resto)))


# ---------------------------------------------------------------------------
# Extractores por fuente. Cada uno devuelve lista de dicts (sin frente todavia).
# ---------------------------------------------------------------------------
def fila(codigo, fuente, ref, linea, idv, texto_para_texto, estado, texto_para_frente, extra=""):
    return {"cod": codigo, "id": idv, "fuente": fuente, "ref": ref, "linea": linea,
            "texto": texto_para_texto, "estado": estado, "frente_txt": texto_para_frente,
            "extra": extra}


def extraer_actas():
    """Fuente 2: tablas de estado y de acta de las rondas 2 a 11."""
    por_fuente = OrderedDict()
    archivos = sorted(f for f in git_ls(MAIN, "docs") if "ACTA_CIERRE_AUDITORIA_CODEX" in f)
    if not archivos:
        return por_fuente, ["no se listaron actas en " + MAIN]
    errores = []
    for ruta in archivos:
        base = os.path.basename(ruta)
        m = re.search(r"RONDA(\d+)", base)
        cod = f"R{m.group(1)}" if m else "R3"   # el acta sin numero cierra las rondas 2 y 3
        fuente = f"ACTA_{cod}"
        txt = git_show(MAIN, ruta)
        if txt is None:
            errores.append(f"no se pudo leer {ruta}")
            por_fuente[fuente] = []
            continue
        ref = f"{MAIN}:{ruta}"
        lineas = txt.split("\n")
        filas = []
        for sec, hdr, rows in tablas(lineas):
            h = [n(c) for c in hdr]
            sec_n = n(sec)
            # Tablas de hallazgos ya corregidos: no son pendientes.
            if re.search(r"resuelt|ya quedo cerrado", sec_n):
                continue
            if h and h[0].startswith("grupo") and len(hdr) >= 3:
                tipo = "grupo"
            elif "estado" in h and len(hdr) >= 3 and h[0] in ("id", "hallazgo"):
                tipo = "estado"
            elif h and h[0] == "#" and len(hdr) >= 3 and h[1].startswith("decision"):
                tipo = "decision"
            else:
                continue
            for nro, c in rows:
                if len(c) < len(hdr):
                    c = c + [""] * (len(hdr) - len(c))
                if tipo == "grupo":
                    idv, que, est = c[0], c[1], c[2]
                    donde = c[3] if len(c) > 3 else ""
                    extra = "tabla de acta (grupo abierto)"
                elif tipo == "estado":
                    idv, que, est = c[0], c[1], c[2]
                    donde = c[3] if len(c) > 3 else ""
                    if not fila_estado_abierta(est):
                        continue
                    extra = "tabla de estado"
                else:  # decision
                    idv, que, est = f"decision {c[0]}: {c[1]}", c[1] + ": " + c[2], c[2]
                    donde = c[3] if len(c) > 3 else ""
                    if not decision_pendiente(c[1], c[2], donde):
                        continue
                    extra = "fila de decision del acta (puede repetir IDs de la tabla de estado)"
                filas.append(fila(cod, fuente, ref, nro, idv, que, est,
                                  f"{idv} {que} {est} {donde}", extra))
        filas += prosa_actas(lineas, cod, fuente, ref)
        por_fuente[fuente] = filas
    return por_fuente, errores


RE_ID = re.compile(r"R\d+[A-Z]+-V?\d+")
RE_INICIO_G1 = re.compile(r"^(Gravedad 1\b|Las de gravedad 1\b|Los de gravedad 1\b|Conteo del registro)")


def dividir_items(texto):
    """Parte 'R10FX-103 (..), R10FX-104 (..) y R10FX-V201 (..)' en items, sin cortar dentro de parentesis."""
    cortes, prof = [], 0
    for i, ch in enumerate(texto):
        if ch == "(":
            prof += 1
        elif ch == ")":
            prof = max(0, prof - 1)
        elif prof == 0:
            if texto.startswith(", ", i) and RE_ID.match(texto[i + 2:]):
                cortes.append((i, i + 2))
            elif texto.startswith(" y ", i) and i > 0 and texto[i - 1] == ")" and RE_ID.match(texto[i + 3:]):
                cortes.append((i, i + 3))
    items, ini = [], 0
    for a, b in cortes:
        items.append(texto[ini:a].strip())
        ini = b
    items.append(texto[ini:].strip())
    return [x for x in items if x]


def parrafos(lineas):
    """Itera (seccion, nro_linea_inicio, texto, [bullets]) de parrafos fuera de tablas.
    Un parrafo que termina en ':' se lleva los bullets '- ' que le siguen."""
    sec = ""
    i = 0
    while i < len(lineas):
        l = lineas[i]
        if l.startswith("#"):
            sec = l.lstrip("# ").strip()
            i += 1
            continue
        if not l.strip() or l.startswith("|") or l.startswith("- ") or l.startswith(">") or l.startswith("```"):
            i += 1
            continue
        ini, partes = i + 1, []
        while i < len(lineas) and lineas[i].strip() and not lineas[i].startswith(("|", "#", "- ", ">", "```")):
            partes.append(lineas[i].strip())
            i += 1
        texto = " ".join(partes)
        bullets = []
        if texto.endswith(":"):
            j = i
            while j < len(lineas) and (lineas[j].startswith("- ") or lineas[j].startswith("  ")):
                if lineas[j].startswith("- "):
                    bullets.append([j + 1, lineas[j][2:].strip()])
                elif bullets:
                    bullets[-1][1] += " " + lineas[j].strip()
                j += 1
        yield sec, ini, texto, bullets


def prosa_actas(lineas, cod, fuente, ref):
    """Deudas que el acta declara en prosa y no en tabla: gravedad 1 sin accion, perdidas aceptadas."""
    filas = []
    for sec, nro, texto, bullets in parrafos(lineas):
        t = limpiar(texto)
        if RE_INICIO_G1.match(t):
            cuerpo = t.split(": ", 1)[1] if t.startswith("Gravedad 1") and ": " in t else t
            items = dividir_items(cuerpo) if t.startswith("Gravedad 1") else [t]
            for it in items:
                m = RE_ID.search(it)
                idv = f"g1 {m.group(0)}" if m else f"g1 registro (linea {nro})"
                filas.append(fila(cod, fuente, ref, nro, idv, it, "gravedad 1, queda en el registro sin accion (deuda declarada)",
                                  it, "prosa del acta (gravedad 1)"))
        elif re.search(r"perdidas que quedan", n(sec)):
            filas.append(fila(cod, fuente, ref, nro, f"perdidas aceptadas (linea {nro})", t,
                              "perdidas declaradas y aceptadas", t, "prosa del acta (seccion de perdidas que quedan)"))
        elif re.search(r"todos de gravedad 1:?$", t):
            for bnro, btxt in bullets:
                b = limpiar(btxt)
                m = RE_ID.search(b)
                filas.append(fila(cod, fuente, ref, bnro, f"g1 {m.group(0) if m else bnro}", b,
                                  "gravedad 1, hallazgo del verificador del cierre", b, "lista de gravedad 1 del acta"))
    return filas


def extraer_audit_s179():
    """Fuente 1: §2 (tabla de decisiones) y §5 (bullets 'para los planes')."""
    ruta = "docs/AUDIT_S179.md"
    txt, ref = leer_con_respaldo(ruta, [MAIN, ACTIVO])
    if txt is None:
        return [], ["no se pudo leer " + ruta], None
    aviso = []
    if ref != MAIN:
        aviso.append(f"AVISO: {ruta} NO existe en {MAIN[:9]} (origin/main); se leyo de {ref[:9]} (origin/loop/activo)")
    lineas = txt.split("\n")
    refstr = f"{ref}:{ruta}"
    filas = []
    # Resoluciones posteriores por decision, desde los parrafos "**Decision N ...**".
    resol = {}
    for k, l in enumerate(lineas):
        m = re.match(r"^\*\*Decisi[oó]n (\d+)[^*]*\*\*(.*)", l)
        if m:
            bloque = l
            q = k + 1
            while q < len(lineas) and lineas[q].strip():
                bloque += " " + lineas[q]
                q += 1
            resol[m.group(1)] = bloque
    # §2: filas de la tabla bajo "## 2."
    for sec, hdr, rows in tablas(lineas):
        if sec.startswith("2."):
            for nro, c in rows:
                if len(c) < 4:
                    continue
                num = c[0].strip()
                est = "decision de Nicolas al cierre de S179: sin hacer"
                if num in resol:
                    est = "con resolucion posterior: " + corto(resol[num], 150)
                filas.append(fila("S179", "AUDIT_S179", refstr, nro, f"S179-2.{num}",
                                  c[1] + " (recomendacion: " + c[2] + ")", est,
                                  f"{c[1]} {c[2]} {c[3]}", "§2 tabla de decisiones"))
    # §5: bullets bajo "## 5."
    sec = ""
    k = 0
    cont = 0
    while k < len(lineas):
        l = lineas[k]
        if l.startswith("## "):
            sec = l[3:].strip()
        if sec.startswith("5.") and l.startswith("- "):
            bloque = l[2:]
            q = k + 1
            while q < len(lineas) and lineas[q].startswith("  ") and lineas[q].strip():
                bloque += " " + lineas[q].strip()
                q += 1
            cont += 1
            filas.append(fila("S179", "AUDIT_S179", refstr, k + 1, f"S179-5.{cont}", bloque,
                              "plan por hacer (sobrevive a verificacion)", bloque,
                              "§5 para los planes"))
            k = q
            continue
        k += 1
    # §3: el parrafo "Sin verificar" (hallazgos de gravedad 2 o menos que ningun verificador miro)
    for sec, nro, texto, _ in parrafos(lineas):
        if texto.startswith("**Sin verificar**"):
            filas.append(fila("S179", "AUDIT_S179", refstr, nro, "S179-3.sin_verificar", texto,
                              "sin verificar (gravedad 2 o menos, fuera del corte del plan)", texto,
                              "§3 parrafo 'Sin verificar' (no esta en §2 ni §5, pero es lo que quedo sin verificar)"))
    return filas, [], (ref, aviso)


def extraer_divergencias():
    """Fuente 3: encabezados de D que dicen ABIERTA (primario) o HALLAZGO/CONGELADA/pendiente (secundario)."""
    ruta = "docs/MIROVA_DIVERGENCES.md"
    txt = git_show(MAIN, ruta)
    if txt is None:
        return [], ["no se pudo leer " + ruta]
    ref = f"{MAIN}:{ruta}"
    filas = []
    vistos = Counter()
    for k, l in enumerate(txt.split("\n")):
        m = re.match(r"^(#{2,4})\s+(D(?:\d+[\w'-]*|-PCC))\b(.*)$", l)
        if not m:
            m2 = re.match(r"^(#{2,4})\s+(S105 .*pendiente.*)$", l)
            if not m2:
                continue
            idv, resto = "S105-nota-pendiente", m2.group(2)
            primario, secundario = False, True
        else:
            idv, resto = m.group(2), m.group(3)
            nrest = n(resto)
            primario = "abierta" in nrest
            secundario = (not primario) and bool(re.search(r"hallazgo|congelada|pendiente", nrest))
        if not (primario or secundario):
            continue
        negritas = re.findall(r"\*\*(.+?)\*\*", resto)
        estado_txt = " | ".join(negritas) if negritas else resto
        nr = n(resto)
        mixto = primario and bool(re.search(r"resuelt|adoptad|cerrad|refutad|deliberad", nr))
        if mixto:
            estado_txt = "[ENCABEZADO MIXTO: dice abierta y tambien resuelta/adoptada/cerrada] " + estado_txt
        estado_txt = ("ABIERTA en el encabezado: " if primario else
                      "no cerrada, sin la palabra abierta en el encabezado: ") + estado_txt
        if idv.startswith("S105"):
            titulo = re.sub(r"^\s*S105\s*[\u2014:]?\s*", "", resto)
        else:
            # Algunos encabezados abren con una marca "⚠️ **S157: ...** · titulo": se descarta la marca.
            resto_t = re.sub(r"^[\s:\u2014-]*\u26a0\ufe0f?\s*", "", resto)
            resto_t = re.sub(r"^\*\*[^*]+\*\*\s*(\u00b7\s*)?", "", resto_t)
            titulo = re.split(r"\s+[\u2014:]\s+|\.\s+\*\*|\s+\*\*", resto_t.strip(" :\u2014"), maxsplit=1)[0]
        vistos[idv] += 1
        id_final = idv if vistos[idv] == 1 else f"{idv}#{vistos[idv]}"
        filas.append(fila("MD", "MIROVA_DIVERGENCES", ref, k + 1, id_final,
                          f"{idv}: {titulo}", estado_txt, resto,
                          "encabezado de divergencia" + ("" if primario else " (criterio secundario)")))
    return filas, []


def extraer_bloque():
    """Fuente 4: bullets de §d del bloque de arranque S213 en origin/loop/activo."""
    ruta = "tasks/BLOQUE_ARRANQUE_S213.md"
    txt = git_show(ACTIVO, ruta)
    if txt is None:
        return [], ["no se pudo leer " + ruta]
    ref = f"{ACTIVO}:{ruta}"
    lineas = txt.split("\n")
    filas = []
    en_d = False
    k = 0
    cont = 0
    while k < len(lineas):
        l = lineas[k]
        if l.startswith("## "):
            en_d = bool(re.match(r"^## d\.", l))
        if en_d and l.startswith("- "):
            bloque = l[2:]
            q = k + 1
            while q < len(lineas) and lineas[q].startswith("  ") and lineas[q].strip():
                bloque += " " + lineas[q].strip()
                q += 1
            m = re.match(r"^\*\*([^*]+)\*\*[:,]?\s*(.*)", bloque)
            if m:
                estado, resto = m.group(1).strip(" :"), m.group(2)
            else:
                estado, resto = "sin etiqueta", bloque
            cont += 1
            filas.append(fila("S213", "BLOQUE_S213_d", ref, k + 1, f"S213-d.{cont}", resto, estado,
                              bloque, "§d bullet"))
            k = q
            continue
        k += 1
    return filas, []


# ---------------------------------------------------------------------------
def main():
    fuentes = OrderedDict()   # nombre -> lista de filas
    errores = []
    avisos = []

    f179, e179, info179 = extraer_audit_s179()
    errores += e179
    if info179:
        avisos += info179[1]
    fuentes["AUDIT_S179"] = f179

    actas, eact = extraer_actas()
    errores += eact
    for k, v in actas.items():
        fuentes[k] = v

    fmd, emd = extraer_divergencias()
    errores += emd
    fuentes["MIROVA_DIVERGENCES"] = fmd

    fbl, ebl = extraer_bloque()
    errores += ebl
    fuentes["BLOQUE_S213_d"] = fbl

    # Asignacion de frente, ids unicos y CSV
    salida = []
    usados = Counter()
    for nombre, filas in fuentes.items():
        for r in filas:
            frente, regla = asignar_frente(r["frente_txt"])
            clave = f"{r['cod']}:{limpiar(r['id'])[:60]}"
            usados[clave] += 1
            if usados[clave] > 1:
                clave += f"#{usados[clave]}"
            salida.append({
                "id_origen": clave,
                "fuente": nombre,
                "ref_git": r["ref"],
                "linea": r["linea"],
                "texto_corto": corto(r["texto"]),
                "estado_declarado": corto(r["estado"], 200),
                "frente_sugerido": frente,
                "regla_asignacion": limpiar(regla + ("; " + r["extra"] if r["extra"] else "")),
            })

    os.makedirs(SALIDA_DIR, exist_ok=True)
    with open(CSV_PATH, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS)
        w.writeheader()
        for r in salida:
            w.writerow(r)

    # Informe
    print("PUERTA DE ENTRADA S213")
    print(f"main fijado:   {MAIN}")
    print(f"activo fijado: {ACTIVO}")
    print(f"CSV: {CSV_PATH}")
    for a in avisos:
        print(a)
    print("\nFilas por fuente:")
    for nombre, filas in fuentes.items():
        print(f"  {nombre:22s} {len(filas):4d}")
    print(f"  {'TOTAL':22s} {len(salida):4d}")
    print("\nFilas por fuente declarada del encargo:")
    grupos = OrderedDict([
        ("1 AUDIT_S179 §2 y §5", ["AUDIT_S179"]),
        ("2 actas Codex (rondas 2 a 11)", [k for k in fuentes if k.startswith("ACTA_")]),
        ("3 MIROVA_DIVERGENCES", ["MIROVA_DIVERGENCES"]),
        ("4 BLOQUE S213 §d", ["BLOQUE_S213_d"]),
    ])
    for g, ks in grupos.items():
        print(f"  {g:34s} {sum(len(fuentes[k]) for k in ks):4d}")
    print("\nFilas por frente sugerido:")
    cf = Counter(r["frente_sugerido"] for r in salida)
    for f in sorted(k for k in cf if k != "SIN_FRENTE"):
        print(f"  {f:12s} {cf[f]:4d}")
    print(f"  {'SIN_FRENTE':12s} {cf.get('SIN_FRENTE', 0):4d}")
    print("\nFrente por fuente:")
    cruce = Counter((r["fuente"], r["frente_sugerido"]) for r in salida)
    for nombre in fuentes:
        partes = [f"{f}={cruce[(nombre, f)]}" for f in sorted(set(x[1] for x in cruce if x[0] == nombre))]
        print(f"  {nombre:22s} " + " ".join(partes))

    # Controles de salida
    fallo = False
    for e in errores:
        print("ERROR:", e)
        fallo = True
    for nombre, filas in fuentes.items():
        if len(filas) == 0:
            print(f"ERROR: la fuente {nombre} dio 0 filas (parser roto hasta que se demuestre lo contrario)")
            fallo = True
    if len(fuentes) != 12:   # 1 + 9 actas + 1 + 1
        print(f"ERROR: se esperaban 12 fuentes (S179, 9 actas, MD, bloque) y hay {len(fuentes)}")
        fallo = True
    return 1 if fallo else 0


if __name__ == "__main__":
    sys.exit(main())
