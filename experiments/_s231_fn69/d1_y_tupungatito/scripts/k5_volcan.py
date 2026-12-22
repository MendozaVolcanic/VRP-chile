# -*- coding: utf-8 -*-
"""K5 por volcán y rango de distancia de MIROVA en Tupungatito; márgenes de K1."""
import csv, collections, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
u = list(csv.DictReader(open(sys.argv[1], encoding='utf-8')))
k5 = [x for x in u if x['cat'] == 'K5']
print('K5 por volcan', dict(collections.Counter(x['vol'] for x in k5).most_common()))
t = [float(x['mir_dist']) for x in k5 if x['vol'] == 'Tupungatito']
print('K5 Tupungatito dist MIROVA', min(t), max(t))
print('K1 margenes', sorted(float(x['margen']) for x in u if x['cat'] == 'K1'))
