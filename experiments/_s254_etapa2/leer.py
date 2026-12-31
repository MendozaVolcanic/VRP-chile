"""S254: lee las condiciones B, C y D de tasks/S251_PREREG_ETAPA2.md sobre enero a agosto de 2026.

Escrito y subido ANTES de ver ningún resultado. POR QUÉ: la regla no se acomoda a las cifras. No escribe en data/: el
reemplazo se arma en una copia temporal de lo publicado.

Decisiones de lectura que la regla no dice a la letra:
- «Ya mirada»: volcán y hora a 2 minutos o menos de ya_miradas.json (cualquier sensor), o su volcán-día.
- «MIROVA da 0» (C): la fila de la tabla pareada a 2 minutos o menos trae 0 MW. Sin fila, el caso no cuenta y se informa.
- Condiciones 2, 3 y 4 de D: el veredicto se lee en las pasadas NO miradas; se informa también el total.

Uso: python leer.py preparar | bc | d
"""
import collections as C
import csv
import datetime as dt
import glob
import hashlib
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "experiments" / "_s249_historia"))
import comparar_mirova as CM  # noqa: E402

T = Path("C:/vrp-trabajo/temporales/s254/etapa2")
P = T / "lectura"
PF = "_s172_retro_s251"
DESDE, HASTA = "2026-01-01", "2026-08-31"
V = ["Isluga", "Lascar", "Lastarria", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue", "Llaima",
     "Villarrica", "PuyehueCordonCaulle", "Chaiten"]


def git(*a):
    r = subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True)
    assert r.returncode == 0, r.stderr.decode()[:200]
    return r.stdout


def corre(*a, salida=None):
    r = subprocess.run([sys.executable, *map(str, a)], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if salida:
        Path(salida).write_text(r.stdout + r.stderr, encoding="utf-8")
    print(f"$ {Path(str(a[0])).name} rc={r.returncode}")
    print("\n".join((r.stdout + r.stderr).splitlines()[-12:])[:3000])
    return r.returncode


def miradas():
    crudo = (AQUI / "ya_miradas.json").read_bytes()
    assert hashlib.sha256(crudo).hexdigest() == (AQUI / "ya_miradas.sha256").read_text().split()[0], "la lista no es la sellada"
    horas, dias = C.defaultdict(set), set()
    for x in json.loads(crudo):
        if "dia" in x:
            dias.add((x["volcan"], x["dia"]))
        else:
            horas[x["volcan"]].add(int(CM.t(x["hora"]).timestamp() // 60))
    return lambda v, h: (v, h[:10]) in dias or any(int(CM.t(h).timestamp() // 60) + k in horas[v] for k in range(-2, 3))


def records(brazo):
    o = {}
    for f in glob.glob(str(T / brazo / "**" / "compartido-*" / "*.json"), recursive=True):
        p = Path(f)
        if p.name != "resumen.json" and "original" not in p.relative_to(T).as_posix():   # no la entrega filtrada de entrada
            for r in json.loads(p.read_text(encoding="utf-8"))["records"]:
                if DESDE <= r["datetime_utc"][:10] <= HASTA:
                    o[p.stem, r["datetime_utc"], r["sensor"]] = r
    return o


def tabla():
    f = P / "cons.csv"
    if not f.exists():
        P.mkdir(parents=True, exist_ok=True)
        f.write_bytes(git("show", "origin/main:data/mirova_reference/mirova_v1_snapshot/registro_vrp_consolidado.csv"))
        (P / "base.txt").write_bytes(git("rev-parse", "origin/main"))
    return CM.leer_mirova([f], DESDE, HASTA)


def signos(g, p):
    n = g + p
    return sum(math.comb(n, i) for i in range(g, n + 1)) / 2 ** n if n else 1.0


def cond_b(vista):
    A, B, mir = records("main"), records("b750"), tabla()
    ka = {k for k in A if k[2].endswith("_750")}
    print(f"== B | pasadas 750: A {len(ka)}, B {len(B)}, sólo en A {len(ka - B.keys())}, sólo en B {len(B.keys() - ka)}")
    res = {}
    for grupo in ("no miradas", "miradas"):
        c, L = C.Counter(), C.defaultdict(list)
        for k in sorted(ka & B.keys()):
            if vista(k[0], k[1]) != (grupo == "miradas"):
                continue
            m = CM.buscar(mir.get((k[0], "VIIRS750"), []), CM.t(k[1]))
            a, b = A[k].get("vrp_mw") or 0, B[k].get("vrp_mw") or 0
            snpp = "SNPP" in k[2]
            c["pasadas"] += 1
            if m is None:
                c["sin_fila"] += 1
                continue
            mw, fila = m[1], [*k, a, b, m[1], m[2]]
            fam = "snpp" if snpp else "noaa"
            if mw > 0:
                c[fam + "_con_calor"] += 1
                ga, gb = CM.da_la_cifra(a, mw), CM.da_la_cifra(b, mw)
                c[fam + "_cifra_A"] += ga
                c[fam + "_cifra_B"] += gb
                if gb and not ga:
                    L[fam + "_gana"].append(fila)
                if ga and not gb:
                    L[fam + "_pierde"].append(fila)
            elif a == 0 and b > 0:
                L[fam + "_enciende"].append(fila)
            elif a > 0 and b == 0:
                L[fam + "_apaga_falsa"].append(fila)
            if mw >= 1 and a > 0 and b == 0:
                L["apaga_1MW"].append(fila)
        g, p = len(L["noaa_gana"]), len(L["noaa_pierde"])
        pv = signos(g, p)
        ok23 = not L["noaa_enciende"] and not L["apaga_1MW"]
        if not ok23:
            ver = "NO CUMPLE"
        elif g + p < 6:
            ver = "SIN DAÑO" if p == 0 else "NO CUMPLE"
        else:
            ver = "CUMPLE" if g > p and pv < 0.05 else "NO CUMPLE"
        print(f"-- {grupo}: {ver} | gana {g} pierde {p} p={pv:.3g} | {dict(c)}")
        for n, x in L.items():
            print(f"   {n}: {len(x)}", *x[:15], sep="\n      ")
        res[grupo] = {"veredicto": ver, "cuentas": c, "listas": L, "p": pv}
    return res


def cond_c(vista):
    A, mir = records("main"), tabla()
    res = {}
    for grupo in ("no miradas", "miradas"):
        casos = C.defaultdict(list)
        for k, r in sorted(A.items()):
            fam = CM.familia(k[2])
            if fam == "MODIS" or vista(k[0], k[1]) != (grupo == "miradas"):
                continue
            d = r.get("diag_codigo_mirova") or {}
            npix, sin = r.get("n_anomalous_pixels") or 0, d.get("alertados_sin_fondo")
            if not npix or sin != npix:
                continue
            m = CM.buscar(mir.get((k[0], fam), []), CM.t(k[1]))
            casos[fam].append([*k, "dia" if d.get("dayflag") == 1 else "noche", npix, r.get("vrp_mw"), m[1] if m else None])
        juntos = [x for f in casos.values() for x in f]
        print(f"== C {grupo}")
        for nom, L in (("VIIRS375", casos["VIIRS375"]), ("VIIRS750", casos["VIIRS750"]), ("juntos", juntos)):
            con = [x for x in L if x[-1] is not None]
            cero = sum(x[-1] == 0 for x in con)
            ver = "SIN DATO (menos de 8)" if len(con) < 8 else "CUMPLE" if cero >= 0.9 * len(con) else "NO CUMPLE"
            turnos = C.Counter((x[3], min(x[4], 5), x[-1] == 0) for x in con)
            print(f"   {nom}: {ver} | con fila {len(con)}, MIROVA 0 en {cero}; sin fila {len(L) - len(con)} | (turno, celdas, es 0): {dict(sorted(turnos.items()))}")
            res[f"{grupo}/{nom}"] = {"veredicto": ver, "casos": L}
    return res


def preparar():
    """Arma la unión del reproceso y la copia de lo publicado con el reemplazo aplicado. Todo dentro de temporales."""
    for d in ("A", "A2", "U", "pub", "des"):
        shutil.rmtree(P / d, ignore_errors=True)
        (P / d).mkdir(parents=True)
    tabla()
    for f in glob.glob(str(T / "main" / "*" / "compartido-*")):
        shutil.copytree(f, P / "A" / Path(f).name)
    print("entregas", len(list((P / "A").iterdir())))
    corre("experiments/_s249_compartida/separar_trozos.py", "--perfil", PF, "--volcanes", ",".join(V), "--ventanas",
          f"{DESDE}:{HASTA}", "--salida", P / "A2", P / "A", salida=P / "separar.txt")
    corre(AQUI / "unir.py", "--perfil", PF, "--salida", P / "U", "--informe", P / "U" / "informe_union.json", P / "A2", salida=P / "unir.txt")
    for v in V:
        (P / "pub" / f"{v}.json").write_bytes(git("show", f"origin/main:data/mirova_equivalent/{v}.json"))
        shutil.copy(P / "pub" / f"{v}.json", P / "des" / f"{v}.json")


def aplicar(max_sin_par, max_agregados):
    shas = sorted({r["regimen"]["codigo_sha"] for r in records("main").values()})
    print("commits de los records:", shas)
    return corre("experiments/_s249_historia/aplicar_historia.py", "--perfil", PF, "--union", P / "U", "--desde", DESDE, "--hasta", HASTA,
                 "--codigo-sha", ",".join(shas), "--max-sin-par", max_sin_par, "--max-agregados", max_agregados, "--datos", P / "des",
                 "--informe", P / "informe.json", "--sin-rapidas", "--aplicar", salida=P / "aplicar.txt")


def cond_d(vista):
    mir = tabla()
    A, B = CM.cargar(P / "pub", DESDE, HASTA), CM.cargar(P / "des", DESDE, HASTA)
    res = {}
    for nom, filtro in (("no miradas", lambda k: not vista(k[0], k[1])), ("miradas", lambda k: vista(k[0], k[1])),
                        ("todas", lambda k: True), ("Suomi no miradas", lambda k: "SNPP" in k[2] and not vista(k[0], k[1]))):
        a, b = ({k: x for k, x in X.items() if filtro(k)} for X in (A, B))
        G, L = CM.comparar(a, b, mir)
        F = CM.veredicto(G, L)
        print(f"== D {nom}: condiciones 2, 3 y 4 {'se cumplen' if not F else 'NO se cumplen'}")
        for k, g in G.items():
            print(f"   {k:16s} {g}")
        for k, x in L.items():
            print(f"   {k} {len(x)}", *x[:10], sep="\n      ")
        print(*F, sep="\n   ")
        res[nom] = {"grupos": G, "listas": L, "fallas": F}
    _, l0 = CM.comparar(A, A, mir)
    g1, _ = CM.comparar(A, B, CM.leer_mirova([P / "cons.csv"], DESDE, HASTA, corrida_dias=1))
    n1, c1 = (sum(g.get(x, 0) for g in g1.values()) for x in ("mirova_alerta", "cifra_despues"))
    print("CONTROL misma carpeta, cambios:", sum(map(len, l0.values())), "| MIROVA corrida un día, calces:", c1, "de", n1)
    fuera = 0
    for v in V:
        x, y = (json.loads((P / d / f"{v}.json").read_text(encoding="utf-8"))["records"] for d in ("pub", "des"))
        ff = lambda rs: [r for r in rs if not DESDE <= r["datetime_utc"][:10] <= HASTA]
        fuera += ff(x) != ff(y)
    print("condición 5: volcanes con cambios fuera de la ventana:", fuera)
    return res


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    paso = sys.argv[1]
    if paso == "preparar":
        preparar()
    elif paso == "aplicar":
        sys.exit(aplicar(*sys.argv[2:4]))
    else:
        vista = miradas()
        res = {"b": cond_b(vista), "c": cond_c(vista)} if paso == "bc" else {"d": cond_d(vista)}
        (P / f"{paso}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
