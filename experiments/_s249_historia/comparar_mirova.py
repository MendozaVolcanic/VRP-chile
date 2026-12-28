# -*- coding: utf-8 -*-
"""Etapas del reproceso: compara con MIROVA lo publicado y lo recalculado, según REGLA_ETAPA1.md (S249).

POR QUÉ. Antes de reemplazar datos publicados hay que ver, pasada por pasada, si el recálculo se acerca a la cifra de MIROVA,
si pierde alertas y si inventa. «Publica» es la función del tablero ejecutada con node (la misma del inventario de alertas),
no una copia. La cifra que se compara es la que guarda el record (`vrp_mw`, la suma de todo lo alertado), que es la de MIROVA.
LAS DOS PREGUNTAS. (1) Si antes y después son la misma carpeta, todos los cambios dan 0 (`--autocontrol`). (2) Si se corren
las horas de MIROVA un día, el calce tiene que caer a casi 0 (`--autocontrol` también lo corre).
Uso: python comparar_mirova.py --antes DIR --despues DIR --tabla CSV [--ocr CSV] --desde D --hasta D --salida JSON
"""
import argparse
import bisect
import collections as C
import csv
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))
from inventario_alertas_reemplazo import publicados, radios_inner  # noqa: E402

ALIAS = {"Nevados de Chillan": "NevadosDeChillan", "Puyehue-Cordon Caulle": "PuyehueCordonCaulle"}
FAM = {"MODIS": "MODIS", "VIIRS": "VIIRS750", "VIIRS375": "VIIRS375", "VIIRS750": "VIIRS750"}
MINIMO = {("TERRA", "noche"): .80, ("VIIRS375", "noche"): .80, ("VIIRS750", "noche"): .85}


def familia(s):
    return "MODIS" if s.startswith("MODIS") else "VIIRS750" if s.endswith("_750") else "VIIRS375"


def grupo(r):
    s = r["sensor"]
    luz = "dia" if (r.get("diag_codigo_mirova") or {}).get("dayflag") == 1 else "noche"
    return (s.split("_")[1] if s.startswith("MODIS") else familia(s)), luz


def t(x):
    return datetime.fromisoformat(x[:19].replace("T", " "))


def leer_mirova(rutas, desde, hasta, corrida_dias=0):
    """{(volcán, familia): [(hora, MW, tipo)]} con ALERTA, RUTINA y FALSO_POSITIVO (calor lejano) de la tabla."""
    out = C.defaultdict(list)
    for ruta in rutas:
        for f in csv.DictReader(open(ruta, encoding="utf-8-sig")):
            fecha, tipo = f["Fecha_Satelite_UTC"], f["Tipo_Registro"]
            if not desde <= fecha[:10] <= hasta or f["Sensor"] not in FAM or tipo == "FALSO_POSITIVO_OCR":
                continue
            out[ALIAS.get(f["Volcan"], f["Volcan"]), FAM[f["Sensor"]]].append(
                (t(fecha) + timedelta(days=corrida_dias), float(f["VRP_MW"] or 0), tipo))
    for v in out.values():
        v.sort(key=lambda x: x[0])
    return out


def buscar(lista, hora, tol=120):
    """La fila de MIROVA de esa pasada (a 2 minutos). Entre varias manda la que trae calor."""
    i = bisect.bisect_left(lista, hora - timedelta(seconds=tol), key=lambda x: x[0])
    c = []
    while i < len(lista) and lista[i][0] <= hora + timedelta(seconds=tol):
        c.append(lista[i])
        i += 1
    return max(c, key=lambda x: (x[1], -abs((x[0] - hora).total_seconds()))) if c else None


def da_la_cifra(nuestro, suyo):
    return abs((nuestro or 0) - suyo) <= max(.01 * suyo, .01)


def cargar(d, desde, hasta):
    inner, out = radios_inner(), {}
    for p in sorted(Path(d).glob("*.json")):
        s = json.loads(p.read_text(encoding="utf-8"))
        rs = [r for r in s["records"] if desde <= r["datetime_utc"][:10] <= hasta]
        pub = publicados(rs, inner.get(s["volcano"], 5.0))
        for r, x in zip(rs, pub):
            out[s["volcano"], r["datetime_utc"], r["sensor"]] = (r, bool(x))
    return out


def comparar(antes, despues, mir):
    G = C.defaultdict(C.Counter)
    L = {k: [] for k in ("publicaba_y_calla_con_mirova", "publicaba_y_calla", "nuevas_con_mirova_0", "nuevas_con_mirova",
                         "nuevas_sin_dato", "deja_de_dar_la_cifra")}
    for k in sorted(antes.keys() | despues.keys()):
        a, b = antes.get(k), despues.get(k)
        r = (b or a)[0]
        g, m = G["/".join(grupo(r))], buscar(mir.get((k[0], familia(k[2])), []), t(k[1]))
        va, vb = (x[0].get("vrp_mw") or 0 if x else None for x in (a, b))
        pa, pb = bool(a and a[1]), bool(b and b[1])
        g["pasadas"] += 1
        fila = [*k, va, vb, m[1] if m else None, m[2] if m else None]
        if m and m[1] > 0 and m[2] == "ALERTA_TERMICA":
            g["mirova_alerta"] += 1
            ca, cb = a is not None and da_la_cifra(va, m[1]), b is not None and da_la_cifra(vb, m[1])
            g["cifra_antes"] += ca
            g["cifra_despues"] += cb
            g["publica_antes"] += pa
            g["publica_despues"] += pb
            if ca and not cb:
                L["deja_de_dar_la_cifra"].append(fila)
        elif m and m[1] == 0:
            g["mirova_cero"] += 1
            g["publica_con_cero_antes"] += pa
            g["publica_con_cero_despues"] += pb
        if pa and not pb:
            L["publicaba_y_calla_con_mirova" if m and m[1] > 0 and m[2] == "ALERTA_TERMICA" else "publicaba_y_calla"].append(fila)
        if pb and not pa:
            L["nuevas_sin_dato" if not m else "nuevas_con_mirova" if m[1] > 0 else "nuevas_con_mirova_0"].append(fila)
    return {k: dict(v) for k, v in sorted(G.items())}, L


def veredicto(G, L):
    """Condiciones 2, 3 y 4 de la regla; la 1 y la 5 las dan el informe del reemplazo y el inventario."""
    fallas = [f"2: se pierde {x[:3]} MIROVA {x[5]}" for x in L["publicaba_y_calla_con_mirova"] if x[5] >= 1]
    for k, g in G.items():
        n, a, b = g.get("mirova_alerta", 0), g.get("cifra_antes", 0), g.get("cifra_despues", 0)
        if n >= 10 and b < a:
            fallas.append(f"3: {k} da menos cifras ({a} a {b} de {n})")
        m = MINIMO.get(tuple(k.split("/")))
        if n >= 10 and m and b < m * n:
            fallas.append(f"3: {k} da {b} de {n}, bajo {m:.0%}")
        if g.get("publica_con_cero_despues", 0) > g.get("publica_con_cero_antes", 0):
            fallas.append(f"4: {k} publica más con MIROVA en 0 ({g['publica_con_cero_antes']} a {g['publica_con_cero_despues']})")
    return fallas


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    for x in ("--antes", "--despues", "--tabla", "--desde", "--hasta", "--salida"):
        ap.add_argument(x, required=True)
    ap.add_argument("--ocr")
    ap.add_argument("--autocontrol", action="store_true")
    a = ap.parse_args()
    A, B = cargar(a.antes, a.desde, a.hasta), cargar(a.despues, a.desde, a.hasta)
    rutas = [a.tabla] + ([a.ocr] if a.ocr else [])
    G, L = comparar(A, B, leer_mirova(rutas, a.desde, a.hasta))
    if a.autocontrol:
        _, l0 = comparar(A, A, leer_mirova(rutas, a.desde, a.hasta))
        g1, _ = comparar(A, B, leer_mirova(rutas, a.desde, a.hasta, corrida_dias=1))
        n1, c1 = (sum(g.get(x, 0) for g in g1.values()) for x in ("mirova_alerta", "cifra_despues"))
        print("CONTROL misma carpeta, cambios:", sum(map(len, l0.values())), "| MIROVA corrida un día, calces:", c1, "de", n1)
    F = veredicto(G, L)
    for k, g in G.items():
        print(f"{k:16s}", g)
    for k, x in L.items():
        print(k, len(x), *x[:12], sep="\n   ")
    print("CONDICIONES 2, 3 y 4:", "se cumplen" if not F else "NO se cumplen")
    print(*F, sep="\n")
    Path(a.salida).write_text(json.dumps({"grupos": G, "listas": L, "fallas": F}, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
