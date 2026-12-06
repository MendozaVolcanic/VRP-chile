"""Censo de constantes que mandan en pipeline/ y pipeline/profiles/*.yaml (frente G, auditoría S213).

Uso:  python censo_constantes.py <raiz_instantanea_main> <carpeta_salida>

Lee el código con ast (no con regex) y los YAML con yaml.safe_load. Por cada número que aparece en una comparación,
una asignación, un valor por defecto de argumento, un respaldo de .get(clave, x), una rama de ternario o un argumento
por nombre, escribe una fila con archivo, línea, tipo, valor, nombre que lo rodea, función, unidad adivinada por el
vocabulario del proyecto y de dónde salió la unidad (nombre o comentario de la línea).

Banderas (las que buscan el defecto del eje):
- ESPACIO_NTI_FIJO_MULTIBANDA: un número en espacio NTI (índice normalizado, depende de las longitudes de onda del
  par de bandas) escrito fijo dentro de una función que recibe la longitud de onda o la familia como argumento, o sea
  que corre con varios pares de bandas sin cambiar.
- CELDAS_FIJAS_MULTIPASO: un número en celdas o píxeles escrito fijo dentro de una función que recibe el paso de la
  grilla o la familia: el mismo número es otra distancia física en cada sensor.
- SIN_UNIDAD: número no trivial (no 0, 1, -1, 2) sin unidad reconocible por nombre ni comentario.

Control positivo declarado: el umbral absoluto del Test 1 de la vía (u_abs = -0,7, NTI de M13/M15 del .m de VIIRS 750)
corre también con B22/B31 de MODIS y con I4/I5 de VIIRS 375 (FAMILIAS). Si el censo no marca esa línea con
ESPACIO_NTI_FIJO_MULTIBANDA, el instrumento está roto. Control negativo: las longitudes de onda viven en FAMILIAS
(una por sensor) y no deben salir marcadas.
"""
from __future__ import annotations

import ast
import csv
import io
import json
import re
import sys
from pathlib import Path

import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

VOCAB = [  # (unidad, regex sobre el nombre o el comentario, en minúsculas); el orden decide
    ("deg", r"zenith|azimut|glint|_deg\b|grados|\bangul|\blat\b|\blon\b|tol_grados"),
    ("um", r"lambda|\blam_|longitud de onda|wavelength|\bum\b"),
    ("MW", r"_mw\b|\bmw\b|vrp|potencia|\bfrp\b"),
    ("W m-2 sr-1 um-1", r"radian|\bl_hot|\bl_bk|\bdl\b|delta_l|\bm13\b|\bm15\b"),
    ("NTI", r"nti|\beti\b|\bk1\b|\bc1\b|u_abs|\bn1\b|\bn2\b|\be1\b|\be2\b|piso"),
    ("sigma", r"sigma|\bsd\b|n_sigma|\bs1\b|\bs2\b|\bc2\b|\bs_a\b"),
    ("K", r"_k\b|\bbt|t_bg|temp|kelvin|\bt_|\bdelta_t|\bdt\b|_t_k|tmin|tmax"),
    ("km", r"_km\b|\bkm\b|dist|radio|radius|half_km"),
    ("m", r"_m\b|paso|metros|\bstep_m"),
    ("celdas/px", r"celda|npix|n_pix|pixel|píxel|\bpx|lado|kernel|halo|vecin|n_min|min_px|\bk\b"),
    ("s", r"segundo|_s\b|timeout|ventana_s|tol_s|\bhoras|hours|minut|_min\b|dias|days"),
    ("fraccion", r"frac|ratio|razon|razón|pct|porcent|percentil|quantile"),
    ("DN", r"\bdn\b|65\d\d\d|scale_factor|offset"),
]
TRIVIALES = {0, 1, -1, 2, 0.0, 1.0, -1.0, 2.0}


def unidad_de(texto):
    t = texto.lower()
    for u, rx in VOCAB:
        if re.search(rx, t):
            return u
    return ""


def nombre(n):
    if n is None:
        return ""
    if isinstance(n, ast.Name):
        return n.id
    if isinstance(n, ast.Attribute):
        return nombre(n.value) + "." + n.attr
    if isinstance(n, ast.Subscript):
        return nombre(n.value) + "[" + (ast.unparse(n.slice) if hasattr(ast, "unparse") else "") + "]"
    if isinstance(n, ast.Tuple):
        return ",".join(nombre(e) for e in n.elts)
    if isinstance(n, ast.Call):
        return nombre(n.func) + "()"
    if isinstance(n, ast.Constant):
        return repr(n.value)
    try:
        return ast.unparse(n)
    except Exception:  # noqa: BLE001
        return type(n).__name__


def num(n):
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
        return n.value
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
        v = num(n.operand)
        return None if v is None else -v
    return None


class Visitante(ast.NodeVisitor):
    def __init__(self, ruta, lineas):
        self.ruta, self.lineas, self.filas, self.pila = ruta, lineas, [], []

    def _fun(self):
        return self.pila[-1].name if self.pila else "<modulo>"

    def _args_fun(self):
        if not self.pila:
            return set()
        f = self.pila[-1]
        return {a.arg for a in f.args.args + f.args.kwonlyargs}

    def _fila(self, nodo, tipo, valor, contexto):
        ln = nodo.lineno
        txt = self.lineas[ln - 1] if ln - 1 < len(self.lineas) else ""
        codigo, _, coment = txt.partition("#")
        u_nombre = unidad_de(contexto)
        u_com = unidad_de(coment) if not u_nombre else ""
        u = u_nombre or u_com or unidad_de(codigo)
        fuente = "nombre" if u_nombre else ("comentario" if u_com else ("linea" if u else ""))
        args = self._args_fun()
        multibanda = bool(args & {"lam_mir", "lam_tir", "familia"}) or self._fun() in FUN_MULTIBANDA
        multipaso = bool(args & {"paso_m", "familia", "paso"}) or self._fun() in FUN_MULTIPASO
        banderas = []
        if u == "NTI" and multibanda:
            banderas.append("ESPACIO_NTI_FIJO_MULTIBANDA")
        if u == "celdas/px" and multipaso and valor not in TRIVIALES:
            banderas.append("CELDAS_FIJAS_MULTIPASO")
        if not u and valor not in TRIVIALES:
            banderas.append("SIN_UNIDAD")
        self.filas.append({"archivo": self.ruta, "linea": ln, "tipo": tipo, "valor": valor, "contexto": contexto[:120],
                           "funcion": self._fun(), "unidad": u, "fuente_unidad": fuente,
                           "banderas": ";".join(banderas), "texto": txt.strip()[:220]})

    def visit_FunctionDef(self, n):
        for a, d in zip(n.args.args[::-1], n.args.defaults[::-1]):
            v = num(d)
            if v is not None:
                self.pila.append(n)
                self._fila(d, "default_arg", v, a.arg)
                self.pila.pop()
        for a, d in zip(n.args.kwonlyargs, n.args.kw_defaults):
            v = num(d) if d is not None else None
            if v is not None:
                self.pila.append(n)
                self._fila(d, "default_arg", v, a.arg)
                self.pila.pop()
        self.pila.append(n)
        self.generic_visit(n)
        self.pila.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Compare(self, n):
        partes = [n.left] + list(n.comparators)
        for i, p in enumerate(partes):
            v = num(p)
            if v is not None:
                otros = " ".join(nombre(q) for j, q in enumerate(partes) if j != i)
                self._fila(p, "comparacion", v, otros)
        self.generic_visit(n)

    def visit_Assign(self, n):
        objetivo = " ".join(nombre(t) for t in n.targets)
        v = num(n.value)
        if v is not None:
            self._fila(n.value, "asignacion", v, objetivo)
        elif isinstance(n.value, ast.Tuple) and isinstance(n.targets[0], ast.Tuple):
            for t, e in zip(n.targets[0].elts, n.value.elts):
                ve = num(e)
                if ve is not None:
                    self._fila(e, "asignacion", ve, nombre(t))
        self.generic_visit(n)

    def visit_AnnAssign(self, n):
        v = num(n.value) if n.value is not None else None
        if v is not None:
            self._fila(n.value, "asignacion", v, nombre(n.target))
        self.generic_visit(n)

    def visit_Call(self, n):
        f = nombre(n.func)
        if f.endswith(".get") and len(n.args) >= 2:
            v = num(n.args[1])
            if v is not None:
                self._fila(n.args[1], "respaldo_get", v, f + "(" + nombre(n.args[0]) + ")")
        for k in n.keywords:
            v = num(k.value)
            if v is not None and k.arg:
                self._fila(k.value, "kwarg", v, f + ":" + k.arg)
        self.generic_visit(n)

    def visit_IfExp(self, n):
        for rama in (n.body, n.orelse):
            v = num(rama)
            if v is not None:
                self._fila(rama, "ternario", v, nombre(n.test))
        self.generic_visit(n)


# Funciones que corren con varios pares de bandas o varios pasos aunque no lo digan en su firma (lo leímos en
# mirova_v750_codigo.py: detectar_mirova recibe lam_mir y lam_tir; _pasada_contextual los recibe; vrp_mirova recibe
# coef pero corre en las tres familias; celda_decisiva corre en las tres grillas).
FUN_MULTIBANDA = {"detectar_mirova", "_pasada_contextual", "procesar_grilla"}
FUN_MULTIPASO = {"vrp_mirova", "celda_decisiva", "procesar_grilla", "detectar_mirova", "_pasada_contextual",
                 "_media_3x3_omitnan", "caja_roi", "caja_v375"}


def censo_py(raiz):
    filas = []
    for ruta in sorted((raiz / "pipeline").glob("*.py")):
        src = ruta.read_text(encoding="utf-8")
        v = Visitante(ruta.relative_to(raiz).as_posix(), src.splitlines())
        v.visit(ast.parse(src))
        filas += v.filas
    return filas


def censo_yaml(raiz, rutas):
    filas = []

    def rec(obj, camino, ruta):
        if isinstance(obj, dict):
            for k, x in obj.items():
                rec(x, camino + [str(k)], ruta)
        elif isinstance(obj, list):
            for i, x in enumerate(obj):
                rec(x, camino + [str(i)], ruta)
        elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
            clave = ".".join(camino)
            u = unidad_de(clave)
            filas.append({"archivo": ruta, "linea": "", "tipo": "yaml", "valor": obj, "contexto": clave[:120],
                          "funcion": "", "unidad": u, "fuente_unidad": "nombre" if u else "",
                          "banderas": "" if u or obj in TRIVIALES else "SIN_UNIDAD", "texto": ""})
    for r in rutas:
        p = raiz / r
        rec(yaml.safe_load(p.read_text(encoding="utf-8")), [], r)
    return filas


def main():
    raiz, salida = Path(sys.argv[1]), Path(sys.argv[2])
    filas = censo_py(raiz)
    ymls = ["pipeline/profiles/mirova_equivalent.yaml", "pipeline/profiles/guardia_k_modis.yaml",
            "pipeline/profiles/guardia_k_viirs.yaml", "pipeline/profiles/sombra_34.yaml",
            "pipeline/profiles/laboratorio.yaml", "pipeline/profiles/experimental.yaml",
            "pipeline/grillas_mirova.yaml"]
    filas += censo_yaml(raiz, ymls)
    campos = list(filas[0].keys())
    with open(salida / "censo_constantes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)
    # resumen
    from collections import Counter
    res = {"n_filas": len(filas), "n_py": sum(1 for f in filas if f["tipo"] != "yaml"),
           "n_yaml": sum(1 for f in filas if f["tipo"] == "yaml"),
           "por_unidad": Counter(f["unidad"] or "(sin)" for f in filas).most_common(),
           "por_bandera": Counter(b for f in filas for b in f["banderas"].split(";") if b).most_common(),
           "por_archivo_py": Counter(f["archivo"] for f in filas if f["tipo"] != "yaml").most_common()}
    marcadas = [f for f in filas if f["archivo"] == "pipeline/mirova_v750_codigo.py" and f["banderas"]]
    ctrl_pos = [f for f in filas if f["archivo"] == "pipeline/mirova_v750_codigo.py" and f["contexto"] == "u_abs"
                and f["valor"] == -0.7]
    res["control_positivo_u_abs_-0.7"] = [(f["linea"], f["banderas"]) for f in ctrl_pos]
    res["control_positivo_ok"] = bool(ctrl_pos) and all("ESPACIO_NTI_FIJO_MULTIBANDA" in f["banderas"] for f in ctrl_pos)
    neg = [f for f in filas if f["archivo"] == "pipeline/mirova_v750_codigo.py" and f["contexto"].startswith("LAMBDA")]
    res["control_negativo_lambdas"] = [(f["contexto"], f["valor"], f["banderas"]) for f in neg]
    res["control_negativo_ok"] = bool(neg) and not any(f["banderas"] for f in neg)
    res["via_marcadas"] = [(f["linea"], f["contexto"], f["valor"], f["unidad"], f["banderas"]) for f in marcadas]
    (salida / "censo_resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("n_filas", "n_py", "n_yaml", "por_unidad", "por_bandera",
                                          "control_positivo_u_abs_-0.7", "control_positivo_ok",
                                          "control_negativo_ok")}, ensure_ascii=False))
    for x in res["via_marcadas"]:
        print("VIA", x)


if __name__ == "__main__":
    main()
