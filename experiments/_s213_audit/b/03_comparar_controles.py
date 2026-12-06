# -*- coding: utf-8 -*-
"""Frente B, S213: control positivo del inventario (02). Compara los NO CUMPLE de la base contra tres controles.
Pregunta 2 del instrumento: si el inventario estuviera muerto, los controles darían lo mismo que la base.
Controles: 33927d5d8 (pedido por la tarea; es un commit de loop/activo, no de main), a66b53942 (main al cierre del
2026-12-04, merge de #1190) y documentos de loop/activo fcca5106e contra el código de la base."""
import csv, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
def load(p):
    return {(r['doc'], r['tipo'], r['afirmacion']): r for r in csv.DictReader(open(p, encoding='utf-8'))}
b = load('base_inventario.csv')
for ctl in ('ctl_33927d5d8', 'ctl_a66b53942', 'ctl_loopdoc_basecode'):
    c = load(ctl + '_inventario.csv')
    solo_ctl = [k for k in c if c[k]['veredicto'] == 'NO CUMPLE' and (k not in b or b[k]['veredicto'] != 'NO CUMPLE')]
    solo_base = [k for k in b if b[k]['veredicto'] == 'NO CUMPLE' and (k not in c or c[k]['veredicto'] != 'NO CUMPLE')]
    nc = sum(1 for r in c.values() if r['veredicto'] == 'NO CUMPLE')
    print(f"\n#### {ctl}: afirmaciones={len(c)} NO CUMPLE={nc} | sólo en control={len(solo_ctl)} | sólo en base={len(solo_base)}")
    for k in solo_ctl:
        if k[1] in ('EXP', 'TEST', 'FLAG') or k[0] == 'CLAUDE.md':
            print('  CTL ', k[0], k[1], k[2][:90], '||', c[k]['detalle'][:170])
    print('  (RUTA/CITA sólo en control, por documento):',
          {d: sum(1 for k in solo_ctl if k[0] == d and k[1] in ('RUTA', 'CITA')) for d in sorted({k[0] for k in solo_ctl})})
    for k in solo_base:
        if k[1] in ('EXP', 'TEST', 'FLAG') or k[0] == 'CLAUDE.md':
            print('  BASE', k[0], k[1], k[2][:90], '||', b[k]['detalle'][:170])
