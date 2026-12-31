"""S254: lee la condición A de tasks/S251_PREREG_ETAPA2.md (Suomi NPP con la posición de NOAA, cenit bajo 50 grados).

Escrito y subido ANTES de ver las cifras de ningún brazo. Decisiones que la regla no dice a la letra:
- «Cambio»: pasada con calor en MIROVA (fila pareada con MW sobre 0, alerta o foco lejano) donde la posición corregida gana o
  pierde la cifra respecto de la definitiva.
- «Supera al mismo modelo con el corrimiento de otro día»: ganadas menos perdidas del brazo real mayores que las de CADA uno de
  los cinco brazos de donante, contadas en las pasadas que todos los brazos mueven.
- Sólo deciden las pasadas no miradas; las miradas se informan aparte.

Uso: python leer_a.py
"""
import collections as C
import json
import sys

import leer as L

CM = L.CM
W = L.T / "snpp"
BRAZOS = ["cero", "real"] + [f"don{i}" for i in range(5)]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    R = {b: {k: r for k, r in L.records(f"snpp/{b}").items()} for b in BRAZOS}
    base = {k: r for k, r in L.records("main").items() if k[2] == "VIIRS_SNPP"}
    mir, vista = L.tabla(), L.miradas()
    dif = [k for k in R["cero"] if k not in base or abs((R["cero"][k].get("vrp_mw") or 0) - (base[k].get("vrp_mw") or 0)) > 0.002
           or R["cero"][k].get("n_anomalous_pixels") != base[k].get("n_anomalous_pixels")]
    print(f"control: brazo sin corrimiento contra el principal: {len(R['cero'])} de {len(base)} records, distintos {len(dif)}", dif[:5])
    Q = json.loads((W / "corr.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(L.AQUI))
    import snpp as S
    movidas = {b: set(S.corrimiento(b)) for b in BRAZOS[1:]}
    todas = set.intersection(*movidas.values())
    print("causas sin corrimiento:", C.Counter(json.loads((W / "causas.json").read_text(encoding="utf-8")).values()),
          "| mueve real", len(movidas["real"]), "| mueven todos", len(todas), "| pasadas con modelo", len(Q))
    res = {}
    for grupo in ("no miradas", "miradas"):
        for conjunto in ("todas las que mueve real", "las que mueven todos"):
            print(f"== {grupo}, {conjunto}")
            for b in BRAZOS[1:]:
                if b != "real" and conjunto == "todas las que mueve real":
                    continue
                c, x = C.Counter(), C.defaultdict(list)
                for k in sorted(R["cero"].keys() & R[b].keys()):
                    cl = S.clave(k[0], R["cero"][k]["granule"])
                    if cl not in (movidas["real"] if conjunto.startswith("todas") else todas) or vista(k[0], k[1]) != (grupo == "miradas"):
                        continue
                    m = CM.buscar(mir.get((k[0], "VIIRS375"), []), CM.t(k[1]))
                    d, n = R["cero"][k].get("vrp_mw") or 0, R[b][k].get("vrp_mw") or 0
                    c["pasadas"] += 1
                    if m is None:
                        c["sin_fila"] += 1
                        continue
                    mw = m[1]
                    noche = (R["cero"][k].get("diag_codigo_mirova") or {}).get("dayflag") != 1
                    fila = [*k, d, n, mw, m[2], round(Q[cl]["cenit"], 1)]
                    if mw > 0:
                        c["con_calor"] += 1
                        ga, gb = CM.da_la_cifra(d, mw), CM.da_la_cifra(n, mw)
                        c["cifra_def"] += ga
                        c["cifra_corr"] += gb
                        if gb and not ga:
                            x["gana"].append(fila)
                        if ga and not gb:
                            x["pierde"].append(fila)
                    else:
                        c["quietas"] += 1
                        if d == 0 and n > 0:
                            x["enciende_noche" if noche else "enciende_dia"].append(fila)
                        if d > 0 and n == 0:
                            x["apaga_falsa"].append(fila)
                    if mw >= 1 and d > 0 and n == 0:
                        x["apaga_1MW"].append(fila)
                g, p = len(x["gana"]), len(x["pierde"])
                print(f"   {b}: gana {g} pierde {p} p={L.signos(g, p):.3g} | {dict(c)} | " +
                      " ".join(f"{n}={len(v)}" for n, v in x.items() if n not in ("gana", "pierde")))
                res[f"{grupo}/{conjunto}/{b}"] = {"gana": g, "pierde": p, "cuentas": c, "listas": x}
    r = res["no miradas/todas las que mueve real/real"]
    g, p, x = r["gana"], r["pierde"], r["listas"]
    neto = {b: res[f"no miradas/las que mueven todos/{b}"]["gana"] - res[f"no miradas/las que mueven todos/{b}"]["pierde"] for b in BRAZOS[1:]}
    supera = all(neto["real"] > v for b, v in neto.items() if b != "real")
    pv = L.signos(g, p)
    if x.get("enciende_noche") or x.get("apaga_1MW"):
        ver = "NO CUMPLE"
    elif g + p < 6:
        ver = "SIN DATO"
    else:
        ver = "CUMPLE" if g >= 3 * p and pv < 0.05 and supera else "NO CUMPLE"
    print(f"VEREDICTO A: {ver} | gana {g} pierde {p} p={pv:.3g} | netos {neto} | supera a los donantes: {supera}")
    for n, v in x.items():
        print(f"   {n}: {len(v)}", *v[:20], sep="\n      ")
    res["veredicto"] = ver
    (L.P / "a.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
