# -*- coding: utf-8 -*-
"""Frente B, S213: inventario de afirmaciones verificables, declarado contra efectivo (técnica T9).

POR QUÉ: CLAUDE.md, docs/MIROVA_DIVERGENCES.md, docs/FICHA_SDA_VRP_CHILE.md, docs/MISSION.md y los comentarios
de pipeline/ afirman cosas del código, de la configuración, de archivos y de números. Una afirmación que nadie
contrasta envejece hacia el falso. Este script extrae las que tienen forma comprobable y decide cada una con un
comando, contra el árbol de un commit dado (git show, no el disco), para poder correrlo igual sobre la base y
sobre un commit de control.

Tipos automáticos (extraídos por patrón de todos los documentos):
  RUTA   una ruta del repo (`pipeline/x.py`, `docs/y.md`, `tests/z.py`) o un nombre de archivo en backticks:
         ¿existe en el árbol del commit de código?
  CITA   `archivo.ext:NNN` o `archivo.ext:NNN-MMM`: ¿la línea existe y, si la frase nombra símbolos en
         backticks, alguno aparece en la línea citada ±3?  Si aparece más lejos, se informa la distancia.
  TEST   `tests/x.py::nombre`: ¿existe `def nombre` o `class nombre`?
  FLAG   `clave: valor` o `CLAVE = valor` en backticks, o «`CLAVE` en `False`»: ¿el valor declarado coincide con
         el YAML del perfil nombrado en la línea (por defecto mirova_equivalent) o con la asignación en pipeline/?
Tipo explícito (EXP): afirmaciones de CLAUDE.md con número o estado, una función por afirmación. El valor
DECLARADO se lee del documento con una expresión regular (no se transcribe), y el EFECTIVO se calcula del árbol.

Veredictos: CUMPLE, NO CUMPLE, SIN EVIDENCIA (no hay con qué decidir), HISTORICA (la frase se declara
histórica: «era», «antes», «(historia», «Texto anterior», «Texto original»; se informa aparte, no cuenta).

Las dos preguntas del instrumento:
1. Si lo declarado estuviera completamente roto, ¿se vería? Para RUTA/CITA/TEST/FLAG/EXP sí, salvo afirmaciones
   en prosa sin forma de patrón (no se extraen: es el límite del instrumento, va en SIN DATO del informe).
2. Si el instrumento estuviera muerto, ¿se vería distinto? --autotest inyecta un documento sintético con
   afirmaciones falsas conocidas y exige NO CUMPLE en cada una; además se corre sobre commits de control.

USO:
  python 02_inventario.py --doc-ref e956bd923 --code-ref e956bd923 --out base
  python 02_inventario.py --doc-ref fcca5106e --code-ref e956bd923 --out loopdoc_basecode
  python 02_inventario.py --autotest
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
AQUI = os.path.dirname(os.path.abspath(__file__))
DOCS = ["CLAUDE.md", "docs/MIROVA_DIVERGENCES.md", "docs/FICHA_SDA_VRP_CHILE.md", "docs/MISSION.md"]
RAICES = ("pipeline/", "scripts/", "tests/", "docs/", "frontend/", "config/", "data/", "experiments/", "tasks/",
          "documentacion/", ".github/", "reports/", "kmz/", "imagenes/")
EXT = r"(?:py|yaml|yml|md|json|csv|html|js|txt|m|ipynb|bat|kml|kmz|tif)"
HIST = re.compile(r"\b(era|eran|antes|histori|Texto anterior|Texto original|decía|conservad|por historia|"
                  r"retirad|borrad|archivad|ya no|OBSOLETA|FALSA|superad|Corregido|rebajad)", re.I)


# ---------------------------------------------------------------- acceso a git
class Arbol:
    def __init__(self, ref):
        self.ref = ref
        out = subprocess.run(["git", "-C", REPO, "ls-tree", "-r", "--name-only", ref], capture_output=True,
                             text=True, encoding="utf-8", check=True).stdout
        self.archivos = set(out.splitlines())
        self.por_base = defaultdict(list)
        for a in self.archivos:
            self.por_base[a.rsplit("/", 1)[-1]].append(a)
        self.dirs = set()
        for a in self.archivos:
            partes = a.split("/")
            for i in range(1, len(partes)):
                self.dirs.add("/".join(partes[:i]) + "/")
        self._cache = {}

    def leer(self, ruta):
        if ruta not in self._cache:
            r = subprocess.run(["git", "-C", REPO, "show", f"{self.ref}:{ruta}"], capture_output=True)
            self._cache[ruta] = r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
        return self._cache[ruta]

    def lineas(self, ruta):
        t = self.leer(ruta)
        return None if t is None else t.splitlines()

    def resolver(self, nombre):
        while nombre.startswith("./"):  # S213: lstrip("./") comía el punto de .github (defecto del instrumento)
            nombre = nombre[2:]
        if nombre in self.archivos:
            return [nombre]
        if "/" in nombre:
            # sufijo: `profiles/x.yaml` -> pipeline/profiles/x.yaml
            cands = [a for a in self.archivos if a.endswith("/" + nombre)]
            return cands
        return list(self.por_base.get(nombre, []))


# ---------------------------------------------------------------- extracción
RE_CITA = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w-][\w.-]*\." + EXT + r"):(\d+)(?:\s*[-–/]\s*(\d+))?(?!\d)")
RE_RUTA = re.compile(r"(?<![\w/\\.-])((?:" + "|".join(re.escape(r) for r in RAICES) + r")[\w./{}*<>-]*[\w/*}>])")
RE_BT = re.compile(r"`([^`\n]{1,160})`")
RE_ARCH_BT = re.compile(r"^[\w.-]+\." + EXT + r"$")
RE_TEST = re.compile(r"(tests/[\w./-]+\.py)::([A-Za-z_]\w*)")
RE_FLAG_BT = re.compile(r"^([A-Za-z_][\w]*)\s*(?::|=)\s*(true|false|True|False|-?\d+(?:[.,]\d+)?(?:e-?\d+)?)\s*$")
RE_FLAG_EN = re.compile(r"`([A-Za-z_]\w{3,})`\s+en\s+`?(true|false|True|False)`?")
RE_IDENT = re.compile(r"^[A-Za-z_][\w.]*\(?\)?$")


def es_historica(texto, pos):
    ventana = texto[max(0, pos - 160): pos + 60]
    return bool(HIST.search(ventana))


def lineas_doc(arbol, ruta):
    """(n_linea, texto) del documento; en .py, sólo comentarios y docstrings (lo «declarado»)."""
    ls = arbol.lineas(ruta)
    if ls is None:
        return []
    if not ruta.endswith(".py"):
        return list(enumerate(ls, 1))
    out, en_doc = [], False
    for i, l in enumerate(ls, 1):
        s = l.strip()
        n3 = s.count('"""') + s.count("'''")
        if en_doc or s.startswith("#") or n3:
            out.append((i, l))
        elif "#" in l:
            out.append((i, l[l.index("#"):]))
        if n3 % 2 == 1:
            en_doc = not en_doc
    return out


def simbolos_cerca(texto, pos, nombre_archivo):
    ini, fin = max(0, pos - 200), pos + 200
    simb = []
    for m in RE_BT.finditer(texto):
        if m.end() < ini or m.start() > fin:
            continue
        tok = m.group(1).strip()
        if nombre_archivo and nombre_archivo in tok:
            continue
        tok = tok.rstrip("()").split("(")[0]
        if RE_IDENT.match(tok) and len(tok) >= 4 and not RE_ARCH_BT.match(tok):
            simb.append(tok.split(".")[-1])
    return sorted(set(simb))


# ---------------------------------------------------------------- perfiles
def yaml_perfil(arbol, nombre):
    t = arbol.leer(f"pipeline/profiles/{nombre}.yaml")
    if t is None:
        return None
    try:
        return yaml.safe_load(t)
    except Exception:
        return None


def buscar_clave(obj, clave, camino=""):
    res = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            c = f"{camino}.{k}" if camino else str(k)
            if str(k) == clave:
                res.append((c, v))
            res += buscar_clave(v, clave, c)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            res += buscar_clave(v, clave, f"{camino}[{i}]")
    return res


def norm(v):
    s = str(v).strip().lower().replace(",", ".")
    if s in ("true", "false"):
        return s
    try:
        return repr(float(s))
    except ValueError:
        return s


def es_literal(v):
    import ast
    try:
        ast.literal_eval(v.strip())
        return True
    except Exception:
        return False


def asignaciones_py(arbol, nombre):
    out = []
    pat = re.compile(r"^(\s*)" + re.escape(nombre) + r"\s*(?::[^=\n]+)?=\s*([^#\n]+)")
    for a in sorted(arbol.archivos):
        if not (a.startswith("pipeline/") and a.endswith(".py")):
            continue
        ls = arbol.lineas(a) or []
        for i, l in enumerate(ls, 1):
            m = pat.match(l)
            if m and not m.group(1):  # nivel de módulo
                out.append((a, i, m.group(2).strip()))
    return out


PERFILES_NOMBRABLES = ["guardia_k_modis", "guardia_k_viirs", "experimental", "sombra_34", "laboratorio",
                       "sombra_codigo_mirova", "mirova_equivalent"]


# ---------------------------------------------------------------- verificación automática
def verificar_doc(doc_arbol, code_arbol, ruta_doc, efectivo):
    filas = []
    for n, texto in lineas_doc(doc_arbol if not ruta_doc.endswith(".py") else code_arbol, ruta_doc):
        vistos = set()
        # CITA
        for m in RE_CITA.finditer(texto):
            arch, l1 = m.group(1), int(m.group(2))
            l2 = int(m.group(3)) if m.group(3) else l1
            if l2 < l1:
                l2 = l1
            vistos.add(m.group(1))
            hist = es_historica(texto, m.start())
            cands = code_arbol.resolver(arch)
            simb = simbolos_cerca(texto, m.start(), arch.rsplit("/", 1)[-1])
            if not cands:
                ver, det = "NO CUMPLE", "archivo citado no existe en el árbol"
            else:
                mejor = None
                for c in cands:
                    ls = code_arbol.lineas(c) or []
                    if l1 > len(ls):
                        r = ("NO CUMPLE", f"{c} tiene {len(ls)} líneas; cita l. {l1}")
                    elif not simb:
                        r = ("SIN EVIDENCIA", f"{c}:{l1} existe; la frase no nombra símbolo para cotejar: "
                                              f"«{ls[l1-1].strip()[:90]}»")
                    else:
                        lo, hi = max(1, l1 - 3), min(len(ls), l2 + 3)
                        bloque = "\n".join(ls[lo - 1:hi])
                        hit = [s for s in simb if s in bloque]
                        if hit:
                            r = ("CUMPLE", f"{c}:{l1} contiene {hit}")
                        else:
                            dist = []
                            for s in simb:
                                pos = [i for i, x in enumerate(ls, 1) if s in x]
                                if pos:
                                    d = min(pos, key=lambda p: abs(p - l1))
                                    dist.append(f"{s}@{d}({d - l1:+d})")
                            r = ("NO CUMPLE", f"{c}:{l1} no contiene {simb}; más cerca: {dist or 'en ninguna línea'}; "
                                              f"la línea dice «{ls[l1-1].strip()[:90]}»")
                    if mejor is None or (r[0] == "CUMPLE") or (mejor[0] == "NO CUMPLE" and r[0] == "SIN EVIDENCIA"):
                        mejor = r
                ver, det = mejor
                if len(cands) > 1:
                    det += f" (nombre ambiguo: {len(cands)} archivos)"
            if hist and ver != "CUMPLE":
                ver = "HISTORICA"
            filas.append(dict(doc=ruta_doc, linea=n, tipo="CITA", afirmacion=m.group(0), veredicto=ver, detalle=det,
                              simbolos=";".join(simb)))
        # TEST
        for m in RE_TEST.finditer(texto):
            ls = code_arbol.lineas(m.group(1))
            if ls is None:
                ver, det = "NO CUMPLE", "archivo de prueba no existe"
            else:
                ok = any(re.match(r"\s*(?:async\s+)?(?:def|class)\s+" + re.escape(m.group(2)) + r"\b", l) for l in ls)
                ver, det = ("CUMPLE", "existe") if ok else ("NO CUMPLE", "la función no existe en el archivo")
            filas.append(dict(doc=ruta_doc, linea=n, tipo="TEST", afirmacion=m.group(0), veredicto=ver, detalle=det))
        # RUTA (prosa) y archivos en backticks
        tokens = [(m.group(1), m.start()) for m in RE_RUTA.finditer(texto)]
        for m in RE_BT.finditer(texto):
            t = m.group(1).strip()
            if RE_ARCH_BT.match(t) and not t.startswith(RAICES):
                tokens.append((t, m.start()))
        for tok, pos in tokens:
            tok = tok.rstrip(".,;:")
            if tok in vistos or any(ch in tok for ch in "{}*<>") or tok.endswith((".tif",)):
                continue
            vistos.add(tok)
            if "::" in tok:
                continue
            hist = es_historica(texto, pos)
            if tok.endswith("/"):
                ok = tok in code_arbol.dirs or tok in doc_arbol.dirs
                ver, det = ("CUMPLE", "carpeta existe") if ok else ("NO CUMPLE", "carpeta no existe")
            else:
                c = code_arbol.resolver(tok) or doc_arbol.resolver(tok)
                if c:
                    ver, det = "CUMPLE", c[0] + (f" (+{len(c)-1} homónimos)" if len(c) > 1 else "")
                elif "/" not in tok and not tok.endswith((".py", ".yaml", ".yml", ".md", ".html")):
                    ver, det = "SIN EVIDENCIA", "nombre suelto de dato o salida; no se busca fuera del árbol"
                elif tok in code_arbol.dirs or tok + "/" in code_arbol.dirs:
                    ver, det = "CUMPLE", "carpeta existe"
                else:
                    ver, det = "NO CUMPLE", "no existe en el árbol del commit de código"
                    if re.search(r"rama|fuera de main|fuera del repo|D:\\\\|s159-pruebas|commit `", texto, re.I):
                        ver, det = "SIN EVIDENCIA", "la frase la ubica en otra rama o fuera del repo"
            if hist and ver == "NO CUMPLE":
                ver = "HISTORICA"
            filas.append(dict(doc=ruta_doc, linea=n, tipo="RUTA", afirmacion=tok, veredicto=ver, detalle=det))
        # FLAG
        cand = []
        for m in RE_BT.finditer(texto):
            mm = RE_FLAG_BT.match(m.group(1).strip())
            if mm:
                cand.append((mm.group(1), mm.group(2), m.start()))
        for m in RE_FLAG_EN.finditer(texto):
            cand.append((m.group(1), m.group(2), m.start()))
        for clave, val, pos in cand:
            if clave.lower() in ("radius_km", "inner_radius_km", "si", "group", "k1", "c1", "c2"):
                continue  # los decide EXP con su propia lógica (por volcán, por sensor)
            hist = es_historica(texto, pos)
            perfil = next((p for p in PERFILES_NOMBRABLES if p in texto), "mirova_equivalent")
            y = yaml_perfil(code_arbol, perfil)
            hits = buscar_clave(y, clave) if y is not None else []
            asig = asignaciones_py(code_arbol, clave) if not hits else []
            efec = None
            if efectivo and perfil in efectivo and clave.upper() in efectivo[perfil]:
                efec = efectivo[perfil][clave.upper()]
            if hits:
                vals = sorted(set(norm(v) for _, v in hits))
                ok = norm(val) in vals
                det = f"{perfil}.yaml: " + ", ".join(f"{c}={v}" for c, v in hits[:4])
            elif asig:
                lit = [(a_, i_, v_) for a_, i_, v_ in asig if es_literal(v_)]
                vals = sorted(set(norm(v) for _, _, v in lit))
                ok = (norm(val) in vals) if lit else None
                det = "; ".join(f"{a}:{i} = {v}" for a, i, v in asig[:4])
            else:
                ok, det = None, "clave no encontrada ni en el YAML del perfil ni como asignación en pipeline/"
            if efec is not None:
                det += f" | efectivo pipeline.profile[{perfil}].{clave.upper()} = {efec}"
                if ok is None:
                    ok = norm(efec) == norm(val)
            ver = "SIN EVIDENCIA" if ok is None else ("CUMPLE" if ok else "NO CUMPLE")
            if hist and ver == "NO CUMPLE":
                ver = "HISTORICA"
            filas.append(dict(doc=ruta_doc, linea=n, tipo="FLAG", afirmacion=f"{clave} = {val} [{perfil}]",
                              veredicto=ver, detalle=det))
    return filas


# ---------------------------------------------------------------- verificaciones explícitas de CLAUDE.md
def _num(s):
    return float(s.replace(",", "."))


def exp_claude(doc, code, efectivo):
    filas = []
    texto = doc.leer("CLAUDE.md") or ""

    def add(id_, afirm, ver, det):
        n = next((i for i, l in enumerate(texto.splitlines(), 1) if afirm[:25] in l), 0)
        filas.append(dict(doc="CLAUDE.md", linea=n, tipo="EXP", afirmacion=f"{id_}: {afirm}", veredicto=ver,
                          detalle=det))

    vy = yaml.safe_load(code.leer("volcanoes.yaml"))["volcanoes"]
    nrt = code.leer(".github/workflows/nrt.yml") or ""
    nrt_y = yaml.safe_load(nrt) if nrt else {}
    tierA = [v["name"] for v in vy if v.get("mirova_monitored")]

    m = re.search(r"\{25:\s*(\d+),\s*5:\s*(\d+)\}", texto)
    if m:
        c = Counter(v.get("radius_km") for v in vy)
        ef = (c.get(25, 0), c.get(5, 0))
        dec = (int(m.group(1)), int(m.group(2)))
        add("E01", m.group(0), "CUMPLE" if ef == dec and len(c) == 2 else "NO CUMPLE", f"volcanoes.yaml radius_km: {dict(c)}")
    m = re.search(r"`volcanoes\.yaml`:\s*(\d+) volcanes", texto)
    if m:
        add("E02", m.group(0), "CUMPLE" if int(m.group(1)) == len(vy) else "NO CUMPLE", f"len(volcanoes)={len(vy)}")
    m = re.search(r"los otros (\d+) \((\d+) activos", texto)
    if m:
        otros = [v for v in vy if not v.get("mirova_monitored")]
        act = [v for v in otros if v.get("active")]
        ok = (int(m.group(1)), int(m.group(2))) == (len(otros), len(act))
        add("E03", m.group(0), "CUMPLE" if ok else "NO CUMPLE", f"no Tier A={len(otros)}, activos={len(act)}")
    # E04 tabla inner_radius_km
    tabla = {}
    for l in texto.splitlines():
        if l.strip().startswith("|") and "inner" not in l and "---" not in l:
            celdas = [c.strip() for c in l.strip().strip("|").split("|")]
            for i in range(0, len(celdas) - 1, 2):
                nombres, val = celdas[i], celdas[i + 1].replace("*", "")
                if val.isdigit():
                    for nm in nombres.split(","):
                        tabla[nm.strip()] = int(val)
    alias = {"NdC": "NevadosDeChillan", "Planchón-Peteroa": "PlanchonPeteroa", "PuyehueCordonCaulle": "PuyehueCordonCaulle",
             "Lascar": "Lascar", "Chaiten": "Chaiten"}
    por_nombre = {v["name"]: v for v in vy}
    malos, n_ok = [], 0
    for nm, val in tabla.items():
        real = por_nombre.get(alias.get(nm, nm)) or por_nombre.get(nm.replace("-", "").replace("ó", "o"))
        if real is None:
            malos.append(f"{nm}: no está en volcanoes.yaml")
        elif real.get("inner_radius_km") != val:
            malos.append(f"{nm}: declarado {val}, efectivo {real.get('inner_radius_km')}")
        else:
            n_ok += 1
    if tabla:
        add("E04", f"tabla inner_radius_km ({len(tabla)} volcanes)", "CUMPLE" if not malos else "NO CUMPLE",
            f"{n_ok} coinciden; {malos}")
    # E05 coeficientes de Wooster
    m = re.search(r"MODIS\s+`WOOSTER_COEFF=([\d.,]+)`, VIIRS 750 M13 `([\d.,]+)`, VIIRS 375 I4 `([\d.,]+)`", texto)
    if m:
        dec = [_num(x) for x in m.groups()]
        ef = {}
        for arch, k in (("pipeline/process_modis.py", "MODIS"), ("pipeline/process_viirs_mod.py", "V750"),
                        ("pipeline/process_viirs.py", "V375")):
            mm = re.search(r"^WOOSTER_COEFF\s*=\s*([\d.]+)", code.leer(arch) or "", re.M)
            ef[k] = float(mm.group(1)) if mm else None
        via = code.leer("pipeline/mirova_v750_codigo.py") or ""
        for k, pat in (("via_MODIS", r"COEF_VRP_MODIS\s*=\s*([\d.]+)e7"), ("via_V750", r"COEF_VRP_V750\s*=\s*([\d.]+)e7"),
                       ("via_V375", r"COEF_VRP_V375\s*=\s*([\d.]+)e7")):
            mm = re.search(pat, via)
            ef[k] = float(mm.group(1)) * 10 if mm else None
        ok = [ef["MODIS"], ef["V750"], ef["V375"]] == dec and [ef["via_MODIS"], ef["via_V750"], ef["via_V375"]] == dec
        add("E05", m.group(0), "CUMPLE" if ok else "NO CUMPLE", json.dumps(ef))
    # E06 K1 y piso dNTI de la vía
    m = re.search(r"K1 (-[\d,]+), dNTI mínimo ([\d,]+)", texto)
    if m:
        via = code.leer("pipeline/mirova_v750_codigo.py") or ""
        mm = re.search(r"u_abs, s1, s2, n1, n2, e1, e2 = (-?[\d.]+), (\d+), (\d+), ([\d.]+), ([\d.]+)", via)
        ok = bool(mm) and float(mm.group(1)) == _num(m.group(1)) and float(mm.group(4)) == _num(m.group(2))
        add("E06", m.group(0), "CUMPLE" if ok else "NO CUMPLE", mm.group(0) if mm else "patrón no hallado en la vía")
    # E07 a E10 nrt.yml
    jobs = (nrt_y or {}).get("jobs", {})
    proc = jobs.get("process", {})
    estr = proc.get("strategy", {})
    m = re.search(r"max-parallel=(\d+)", texto)
    if m:
        ef = estr.get("max-parallel")
        add("E07", m.group(0), "CUMPLE" if ef == int(m.group(1)) else "NO CUMPLE", f"nrt.yml jobs.process.strategy.max-parallel={ef}")
    if "fail-fast=false" in texto:
        ef = estr.get("fail-fast")
        add("E08", "fail-fast=false", "CUMPLE" if ef is False else "NO CUMPLE", f"fail-fast={ef}")
    on = (nrt_y or {}).get("on") or (nrt_y or {}).get(True) or {}
    crons = [c.get("cron") for c in on.get("schedule", [])] if isinstance(on, dict) else []
    if re.search(r"cron 2 h", texto):
        add("E09", "cron 2 h", "CUMPLE" if crons == ["0 */2 * * *"] else "NO CUMPLE", f"crons={crons}")
    m = re.search(r"timeout (\d+) min(?: por paso)?", texto)
    if m:
        pasos = [s.get("timeout-minutes") for s in proc.get("steps", []) if s.get("timeout-minutes")]
        ok = int(m.group(1)) in pasos
        add("E10", m.group(0), "CUMPLE" if ok else "NO CUMPLE",
            f"timeouts de paso en process: {pasos}; timeout del job: {proc.get('timeout-minutes')}")
    # E11 matriz de 11 Tier A en el NRT
    mat = estr.get("matrix", {}).get("volcano", [])
    if "11 Tier A en el NRT" in texto:
        ok = sorted(mat) == sorted(tierA) and len(mat) == 11
        add("E11", "11 Tier A en el NRT", "CUMPLE" if ok else "NO CUMPLE", f"matriz={len(mat)}; mirova_monitored={len(tierA)}")
    # E12 concurrencia push-main o retry, no ambos
    m = re.search(r"lleva `group: push-main` \*\*o\*\* su propio retry", texto)
    if m:
        detalle, malos = [], []
        for a in sorted(x for x in code.archivos if x.startswith(".github/workflows/") and x.endswith((".yml", ".yaml"))
                        and "/_archive/" not in x):
            t = code.leer(a) or ""
            if not re.search(r"git push(?!\s+--dry)", t):
                continue
            grupo = bool(re.search(r"group:\s*push-main", t))
            # misma regla que el guard tests/test_guard_declarado_vs_efectivo_s131.py::test_g4 (l. 93-105 en e956bd923)
            retry = bool(re.search(r"for attempt in .*\n(?:.*\n){0,6}.*git push", t))
            detalle.append(f"{a.rsplit('/',1)[-1]}:grupo={int(grupo)},retry={int(retry)}")
            if grupo and retry:
                malos.append(a.rsplit("/", 1)[-1] + "(AMBOS)")
            elif not grupo and not retry:
                malos.append(a.rsplit("/", 1)[-1] + "(NINGUNO)")
        add("E12", "push a main: group push-main o retry, no ambos", "CUMPLE" if not malos else "NO CUMPLE",
            f"con ambos o ninguno: {malos} | {'; '.join(detalle)}")
    # E13 copia de mirovaEqVrp en index, diario, mosaico; comparacion no
    if "cada una con su copia de `mirovaEqVrp`" in texto:
        res = {}
        for h in ("index", "diario", "mosaico", "comparacion"):
            t = code.leer(f"frontend/{h}.html") or ""
            res[h] = len(re.findall(r"function\s+mirovaEqVrp\s*\(", t))
        ok = res["index"] >= 1 and res["diario"] >= 1 and res["mosaico"] >= 1 and res["comparacion"] == 0
        add("E13", "cada una con su copia de mirovaEqVrp; comparacion.html no", "CUMPLE" if ok else "NO CUMPLE", json.dumps(res))
    # E14 nunca vrp_mir_mw en el frontend
    if "nunca `vrp_mir_mw`" in texto:
        res = {}
        for a in sorted(x for x in code.archivos if x.startswith("frontend/") and x.endswith((".html", ".js"))):
            k = len(re.findall(r"vrp_mir_mw", code.leer(a) or ""))
            if k:
                res[a] = k
        add("E14", "el frontend nunca lee vrp_mir_mw", "CUMPLE" if not res else "NO CUMPLE", json.dumps(res))
    # E15 cadena vrpTablero -> mirovaEqVrpDisplay -> mirovaEqVrp
    if "`vrpTablero` → `mirovaEqVrpDisplay` → `mirovaEqVrp`" in texto:
        t = code.leer("frontend/index.html") or ""
        # S213: también `const f = (` (función flecha); la primera versión sólo veía `function f(` y dio un falso NO CUMPLE
        pat = lambda f: r"(?:function\s+" + f + r"\s*\(|const\s+" + f + r"\s*=\s*\()"
        defs = {f: bool(re.search(pat(f), t)) for f in ("vrpTablero", "mirovaEqVrpDisplay", "mirovaEqVrp")}
        llama = bool(re.search(r"vrpTablero\s*=.*mirovaEqVrpDisplay\(", t))
        ok = all(defs.values()) and llama
        add("E15", "vrpTablero → mirovaEqVrpDisplay → mirovaEqVrp", "CUMPLE" if ok else "NO CUMPLE",
            f"{defs}; vrpTablero llama a mirovaEqVrpDisplay={llama}")
    # E16 variantes de nombre del CSV (A14)
    m = re.search(r"A14\.\*\* Variantes de nombre del CSV: (.+)$", texto, re.M)
    if m:
        dec = re.findall(r"`([^`]+)`", m.group(1))
        csvt = code.leer("latest_consolidado.csv") or ""
        r = csv.DictReader(io.StringIO(csvt))
        col = next((c for c in (r.fieldnames or []) if c.strip().lower() in ("volcan", "volcán", "volcano")), None)
        nombres = sorted({row[col] for row in r}) if col else []
        falt = [d for d in dec if d not in nombres]
        add("E16", "A14 " + ", ".join(dec), "CUMPLE" if not falt and nombres else "NO CUMPLE",
            f"columna={col}; ausentes={falt}; nombres en CSV={len(nombres)}")
    # E17 saturación A37
    if "MODIS `SI=65533`" in texto:
        pm = code.leer("pipeline/process_modis.py") or ""
        via = code.leer("pipeline/mirova_v750_codigo.py") or ""
        ok = "65533" in pm and re.search(r"BIT_SATURACION_VIIRS\s*=\s*0b100\b", via) is not None
        add("E17", "A37 MODIS SI=65533, VIIRS bit 2", "CUMPLE" if ok else "NO CUMPLE",
            f"65533 en process_modis={'65533' in pm}; BIT_SATURACION_VIIRS=0b100 en la vía={bool(re.search(r'BIT_SATURACION_VIIRS\\s*=\\s*0b100', via))}")
    # E18 detector anterior en experimental (N·σ, C1, banda)
    if efectivo and "experimental" in efectivo and "N·σ 5/10 noche y 15 día" in texto:
        e = efectivo["experimental"]
        claves = {k: e.get(k) for k in sorted(e) if re.search(r"N_SIGMA|NSIGMA|C1|B22|BAND", k)}
        add("E18", "detector anterior en experimental: N·σ 5/10 noche 15 día, C1 0,003/0,010 y 0,02 día, banda 21",
            "SIN EVIDENCIA", "valores efectivos (revisión a mano en el informe): " + json.dumps(claves)[:900])
    # E19 sombra-34.yml y data/sombra_34
    if "`sombra-34.yml`, `data/sombra_34/`" in texto:
        ok = ".github/workflows/sombra-34.yml" in code.archivos and "data/sombra_34/" in code.dirs
        add("E19", "sombra-34.yml y data/sombra_34/", "CUMPLE" if ok else "NO CUMPLE", f"wf={'.github/workflows/sombra-34.yml' in code.archivos}")
    # E20 roi_v750 por volcán en grillas_mirova.yaml
    if "`crater` en Cordón Caulle, `sens` en Tupungatito" in texto:
        g = yaml.safe_load(code.leer("pipeline/grillas_mirova.yaml") or "{}") or {}
        vals = {}
        def walk(o, path=""):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "roi_v750":
                        vals[path] = v
                    walk(v, f"{path}/{k}")
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, f"{path}[{i}]")
        walk(g)
        # S213: clave exacta; «Cordon» capturaba también PuntiagudoCordonCenizos (falso NO CUMPLE de la 1.a corrida)
        pcc = [v for p, v in vals.items() if p.endswith("/PuyehueCordonCaulle")]
        tup = [v for p, v in vals.items() if p.endswith("/Tupungatito")]
        cnt = Counter(str(v) for v in vals.values())
        ok = pcc == ["crater"] and tup == ["sens"]
        add("E20", "roi_v750: def; crater en Cordón Caulle; sens en Tupungatito", "CUMPLE" if ok else "NO CUMPLE",
            f"PCC={pcc}, Tupungatito={tup}, conteo={dict(cnt)}")
    # E21 vrp_mw 0 si la suma es negativa (A10, D36)
    if "si la suma es negativa, `vrp_mw` 0" in texto:
        via = code.leer("pipeline/mirova_v750_codigo.py") or ""
        hits = [i for i, l in enumerate(via.splitlines(), 1) if re.search(r"max\(\s*0(?:\.0)?\s*,|<\s*0(?:\.0)?\b.*vrp|vrp.*<\s*0", l, re.I)]
        add("E21", "A10: suma negativa -> vrp_mw 0", "CUMPLE" if hits else "SIN EVIDENCIA",
            f"líneas candidatas en la vía: {hits[:10]} (se confirman a mano)")
    return filas


# ---------------------------------------------------------------- estado de las D del catálogo
def estado_d(doc, code, efectivo):
    t = doc.leer("docs/MIROVA_DIVERGENCES.md") or ""
    ls = t.splitlines()
    heads = [(i, l) for i, l in enumerate(ls, 1) if re.match(r"^#{2,3} D\d+", l)]
    filas = []
    for k, (i, l) in enumerate(heads):
        fin = heads[k + 1][0] - 1 if k + 1 < len(heads) else len(ls)
        cuerpo = "\n".join(ls[i - 1:fin])
        idd = re.match(r"^#{2,3} (D\d+'?(?:-bis)?)", l).group(1)
        est = re.findall(r"(ABIERTA|CERRADA|RESUELTA|RESUELTO|ADOPTADA|ADOPTADO|DELIBERADA|HALLAZGO|CONGELADA)", l)
        marca_via = bool(re.search(r"vía|via «código|código MIROVA|S18[6-9]|S19\d|S20\d|S21\d|guardia", cuerpo))
        habla_prod = bool(re.search(r"producción|operacional", l, re.I))
        filas.append(dict(id=idd, linea=i, estado_encabezado="/".join(dict.fromkeys(est)) or "(sin palabra)",
                          habla_de_produccion_en_encabezado=habla_prod, cuerpo_menciona_via_o_guardia=marca_via,
                          lineas_seccion=fin - i + 1, encabezado=l[:240]))
    return filas


# ---------------------------------------------------------------- autotest
DOC_FALSO = """# documento sintético con afirmaciones FALSAS conocidas
- la vía vive en `pipeline/no_existe_s213.py` y en `scripts/tampoco_s213.py`.
- `process_modis.py:999999` define `WOOSTER_COEFF`.
- `process_modis.py:89` define `NOMBRE_QUE_NO_ESTA_S213`.
- `tests/test_mirova_v750_codigo_s162.py::test_que_no_existe_s213` lo prueba.
- en producción `enable_v750_codigo_mirova: false` y `ENABLE_UTM_REGRID = True`.
"""


def autotest():
    base = Arbol("e956bd923")

    class Falso(Arbol):
        def __init__(self, b):
            self.__dict__.update(b.__dict__)
            self._cache = dict(b._cache)
            self._cache["_FALSO.md"] = DOC_FALSO
    f = Falso(base)
    efectivo = json.load(open(os.path.join(AQUI, "01_perfil_efectivo.json"), encoding="utf-8"))
    filas = [r for r in verificar_doc(f, base, "_FALSO.md", efectivo)
             if r["afirmacion"] != "tests/test_mirova_v750_codigo_s162.py"]  # esa ruta existe de verdad
    for r in filas:
        print(r["tipo"], r["veredicto"], r["afirmacion"], "|", r["detalle"][:120])
    malos = [r for r in filas if r["veredicto"] != "NO CUMPLE"]
    tipos = Counter(r["tipo"] for r in filas)
    print("tipos:", dict(tipos), "| no-NO CUMPLE:", len(malos))
    ok = not malos and tipos.get("RUTA", 0) >= 2 and tipos.get("CITA", 0) >= 2 and tipos.get("TEST", 0) >= 1 \
        and tipos.get("FLAG", 0) >= 2
    print("AUTOTEST", "OK" if ok else "FALLA")
    return 0 if ok else 1


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc-ref")
    ap.add_argument("--code-ref")
    ap.add_argument("--out")
    ap.add_argument("--efectivo", default=os.path.join(AQUI, "01_perfil_efectivo.json"))
    ap.add_argument("--autotest", action="store_true")
    a = ap.parse_args()
    if a.autotest:
        sys.exit(autotest())
    doc, code = Arbol(a.doc_ref), Arbol(a.code_ref)
    efectivo = None
    if a.efectivo and os.path.exists(a.efectivo) and code.ref.startswith("e956bd9"):
        efectivo = json.load(open(a.efectivo, encoding="utf-8"))
    filas = []
    for d in DOCS:
        filas += verificar_doc(doc, code, d, efectivo)
    for p in sorted(x for x in code.archivos if x.startswith("pipeline/") and x.endswith(".py")):
        filas += verificar_doc(doc, code, p, efectivo)
    filas += exp_claude(doc, code, efectivo)
    d = estado_d(doc, code, efectivo)
    out = os.path.join(AQUI, a.out)
    with open(out + "_inventario.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["doc", "linea", "tipo", "afirmacion", "veredicto", "detalle", "simbolos"])
        w.writeheader()
        for r in filas:
            w.writerow({k: r.get(k, "") for k in w.fieldnames})
    with open(out + "_estado_D.json", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    c = Counter((r["doc"] if not r["doc"].startswith("pipeline/") else "pipeline/*.py", r["tipo"], r["veredicto"])
                for r in filas)
    print(f"doc-ref={a.doc_ref} code-ref={a.code_ref} afirmaciones={len(filas)}")
    for k in sorted(c):
        print("  ", k, c[k])
    print("TOTAL por veredicto:", dict(Counter(r["veredicto"] for r in filas)))


if __name__ == "__main__":
    main()
