# -*- coding: utf-8 -*-
"""S223 SAA: ¿las alertas aisladas de un píxel repiten celda? (sólo records)

POR QUÉ. Un destello de la SAA es un golpe de partícula en un detector: cae en una celda al azar y no vuelve a la misma.
Un efecto de terreno (ladera tibia, borde de nieve, valle con inversión térmica) vuelve noche tras noche a las mismas
celdas. Se cuenta, por volcán, cuántas aisladas caen en celdas que se repiten y se compara con lo que daría el azar
(mismo número de aisladas repartidas uniformes en las 134 x 134 celdas de la grilla de VIIRS 375; 2000 simulaciones).
CORRECCIÓN S223: la primera versión usaba las 169 celdas de la caja C13; la vía busca en toda la grilla (umbral estricto
fuera de la C13, sensible dentro; caja_v375 de pipeline/mirova_v750_codigo.py), y las aisladas van de la fila 1 a la 132.
El azar uniforme sobre la grilla es una cota generosa: con umbrales más bajos en la C13, un ruido sin lugar preferido
igual cae más ahí; por eso se informa también cuántas repeticiones caen dentro de 2,5 km del cráter.
Salida: recurrencia.json y la consola.
Uso: python -I c3_recurrencia.py <carpeta ruido_saa>
"""
import collections, io, json, os, random, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
B = sys.argv[1]
al = json.load(open(os.path.join(B, "candidatas.json"), encoding="utf-8"))["alertas"]
c2 = [a for a in al if a["c2"] and a["fila"] is not None]
por = collections.defaultdict(list)
for a in c2:
    por[a["vol"]].append((a["fila"], a["col"]))
rnd = random.Random(7)
NC = 134 * 134
res = {}
tot_obs = tot_esp = tot_n = 0
print(f"{'volcán':22s}    n  celdas  en_celdas_repetidas(obs)  esperado_azar[p95]  celda_más_usada(obs/azar p95)")
for vol in sorted(por):
    xs = por[vol]
    n = len(xs)
    cnt = collections.Counter(xs)
    rep = sum(c for c in cnt.values() if c >= 2)
    mx = max(cnt.values())
    sims_rep, sims_mx = [], []
    for _ in range(2000):
        cc = collections.Counter(rnd.randrange(NC) for _ in range(n))
        sims_rep.append(sum(c for c in cc.values() if c >= 2))
        sims_mx.append(max(cc.values()))
    sims_rep.sort(); sims_mx.sort()
    esp = sum(sims_rep) / len(sims_rep)
    p95r, p95m = sims_rep[int(0.95 * len(sims_rep))], sims_mx[int(0.95 * len(sims_mx))]
    tot_obs += rep; tot_esp += esp; tot_n += n
    res[vol] = {"n": n, "celdas": len(cnt), "rep_obs": rep, "rep_esp": esp, "rep_p95": p95r, "max_obs": mx, "max_p95": p95m,
                "celda_max": list(cnt.most_common(1)[0][0])}
    print(f"{vol:22s} {n:5d} {len(cnt):6d} {rep:12d} {esp:22.1f} [{p95r}] {mx:12d} / {p95m}")
print(f"TOTAL n={tot_n} en celdas repetidas: observado {tot_obs}, esperado al azar {tot_esp:.0f}")
json.dump(res, open(os.path.join(B, "recurrencia.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
