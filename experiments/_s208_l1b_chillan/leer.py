# FICHA (SDA, CPLT 372): lector de la sonda L1B del issue #1166 (S208). Aplica los criterios del PREREGISTRO.md §4
# (sellado en s208-prereg-l1b antes del despacho) a out/s208_l1b_chillan.json. No es detección de producción.
# Uso: python leer.py <s208_l1b_chillan.json>
import io, json, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
P = json.load(open(sys.argv[1], encoding="utf-8"))["pasadas"]
BRAZOS = ["A", "X", "GN", "GE", "G5", "B21"]


def alerta(b):
    return None if not b or b.get("n_pix") is None else b["n_pix"] > 0


def margen(b):
    cd = (b or {}).get("celda_decisiva") or {}
    return cd.get("margen")


puntuan = [p for p in P if p["cat"] != "sin_tabla"]
con_a = [p for p in puntuan if alerta(p.get("A")) is not None]
rep = 0
for p in con_a:
    a, cp = p["A"], p["ref"]["publicado_celda_decisiva"]
    cd = a.get("celda_decisiva") or {}
    if (a["n_pix"] == p["ref"]["publicado_n_pix"] and (cd.get("fila"), cd.get("col")) == (cp["fila"], cp["col"])
            and abs((cd.get("margen") or 9) - cp["margen"]) < 1e-3):
        rep += 1
print(f"V1: A reproduce lo publicado en {rep} de {len(con_a)} pasadas que puntúan con gránulo (criterio: >= 24 de 27)")
print(f"pasadas que puntúan: {len(puntuan)}; sin gránulo publicado: {len(puntuan) - len(con_a)}\n")

print("brazo  n  concord  solo_mirova_alertadas  ambos_apagadas  da_vuelta(+/-)  mediana|dmargen|")
res = {}
for b in BRAZOS:
    filas = [p for p in con_a if alerta(p.get(b)) is not None]
    conc = sum(alerta(p[b]) == bool(p["ref"]["mirova_alerta"]) for p in filas)
    sm = sum(1 for p in filas if p["cat"] == "solo_mirova" and alerta(p[b]))
    am = sum(1 for p in filas if p["cat"] == "ambos" and not alerta(p[b]))
    mas = sum(1 for p in filas if alerta(p[b]) and not alerta(p["A"]))
    menos = sum(1 for p in filas if not alerta(p[b]) and alerta(p["A"]))
    dm = sorted(abs((margen(p[b]) or 0) - (margen(p["A"]) or 0)) for p in filas if margen(p[b]) is not None)
    med = dm[len(dm) // 2] if dm else None
    conc_a = sum(alerta(p["A"]) == bool(p["ref"]["mirova_alerta"]) for p in filas)
    res[b] = (len(filas), conc, conc_a, sm, am)
    print(f"{b:5s} {len(filas):3d} {conc:5d} (A {conc_a:2d})  {sm:10d}  {am:14d}  +{mas}/-{menos}  {med if med is None else round(med, 3)}")

print("\nVeredicto por brazo (PREREGISTRO §4: a) >= 2 de 3 sólo MIROVA alertadas; b) concordancia >= A + 3; c) 0 «ambos» apagadas)")
for b in BRAZOS[1:]:
    n, conc, conc_a, sm, am = res[b]
    if b == "X" and n < 10:
        print(f"  {b}: SIN VEREDICTO (sólo {n} pasadas con gránulo)")
        continue
    ok = sm >= 2 and conc >= conc_a + 3 and am == 0
    print(f"  {b}: {'EXPLICA' if ok else 'no explica'} (a={sm}, b={conc}-{conc_a}={conc - conc_a}, c={am})")

print("\nDetalle por pasada: margen por brazo (* alerta)")
print("pasada            cat          MIROVA  " + "  ".join(f"{b:>6s}" for b in BRAZOS) + "   sd_nti A")
for p in P:
    cells = []
    for b in BRAZOS:
        m = margen(p.get(b))
        cells.append("   -  " if m is None else f"{m:5.2f}{'*' if alerta(p[b]) else ' '}")
    sd = (p.get("A") or {}).get("sd_nti")
    print(f"{p['dt']}  {p['cat']:11s}  {str(p['ref']['mirova_vrp_mw']):>6s}  " + "  ".join(cells) + f"   {sd}")
xs = [p for p in P if (p.get("X") or {}).get("estado") == "sin_granulo"]
print(f"\nX sin gránulo de la otra versión: {len(xs)} de {len(P)}")
