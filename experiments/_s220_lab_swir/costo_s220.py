# -*- coding: utf-8 -*-
"""Costo del segundo intento (S220), medido sobre corridas reales del mismo workflow con los mismos tres brazos.

POR QUÉ. El preregistro y el informe para Nicolás dicen cuánto cuesta la corrida en minutos de runner y horas de
pared. No se inventa: se mide en las dos corridas del barrido S196 que usaron exactamente los tres brazos de este
segundo intento (_s196_lab_sinzona, _s196_lab_control, _s196_lab_p250) en los 11 Tier A: t11 (run 46013914740,
2026-02-15 al 28, 14 días) y t12 (run 46013941632, 2026-11-24 al 26, 3 días), según
experiments/_s196_lab_piso/unir_lab_p250.py. Fuente: API REST de GitHub (gh api). Luego proyecta las tandas del
preregistro §6: la primera del 2026-11-27 al 2026-12-07 y después cada 14 días hasta la fecha límite.
Uso: python experiments/_s220_lab_swir/costo_s220.py   (salida: costo_s220_salida.txt, al lado)"""
import io
import json
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = "MendozaVolcanic/VRP-chile"
CORRIDAS = {"46013914740": ("t11", 14), "46013941632": ("t12", 3)}
N_VOLCANES = 11
LIMITE = date(2027, 4, 30)


def gh(path):
    r = subprocess.run(["gh", "api", "--paginate", "--slurp", path], capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout)


def t(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def main():
    out = io.StringIO()

    def p(*a):
        print(*a)
        print(*a, file=out)

    tasas, paredes = [], []
    for run, (et, dias) in CORRIDAS.items():
        jobs = [j for pg in gh("repos/%s/actions/runs/%s/jobs?per_page=100" % (REPO, run)) for j in pg["jobs"]]
        hechos = [j for j in jobs if j.get("started_at") and j.get("completed_at")]
        mins = sum((t(j["completed_at"]) - t(j["started_at"])).total_seconds() / 60 for j in hechos)
        pared = (max(t(j["completed_at"]) for j in hechos) - min(t(j["started_at"]) for j in hechos)).total_seconds() / 60
        tasa = mins / (N_VOLCANES * dias)
        tasas.append(tasa)
        paredes.append((dias, pared))
        p("%s run %s: %d días x %d volcanes, %d trabajos, %.1f min de runner (%.2f por volcán y día), %.1f min de pared"
          % (et, run, dias, N_VOLCANES, len(hechos), mins, tasa, pared))
    tasa = max(tasas)
    p("tasa usada (la mayor de las dos, conservadora): %.2f min de runner por volcán y día" % tasa)
    tandas, ini = [], date(2026, 11, 27)
    fin = date(2026, 12, 7)
    while ini <= LIMITE:
        tandas.append((ini, min(fin, LIMITE)))
        ini, fin = fin + timedelta(days=1), fin + timedelta(days=14)
    tot = 0.0
    for a, b in tandas:
        d = (b - a).days + 1
        m = tasa * N_VOLCANES * d
        tot += m
        p("tanda %s a %s: %2d días, ~%.0f min de runner" % (a, b, d, m))
    p("total hasta %s: %d tandas, ~%.0f min de runner (%.1f horas)" % (LIMITE, len(tandas), tot, tot / 60))
    p("pared por tanda de 14 días: ~%.0f min (t11 midió %.0f min para 14 días con max-parallel 6)"
      % (paredes[0][1], paredes[0][1]))
    (AQUI / "costo_s220_salida.txt").write_text(out.getvalue(), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
