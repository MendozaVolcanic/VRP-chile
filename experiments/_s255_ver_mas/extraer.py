"""Guarda los registros que la réplica de MIROVA deja de marcar al rehacer enero a agosto de 2026.

Uso: python experiments/_s255_ver_mas/extraer.py  (desde la raíz del repo, con las ramas traídas).
Lee la serie publicada y la lista de S254; escribe el registro completo tal como estaba publicado.
"""
import gzip
import json
import subprocess

SERIE = "origin/main"
LISTA = "origin/s254-etapa2-paquete"
RUTA = "experiments/_s254_etapa2_reemplazo/alertas_perdidas_propuestas.json"
SALIDA = "experiments/_s255_ver_mas/alertas_que_la_replica_no_marca_2026_ene_ago.json.gz"


def leer(ref):
    return subprocess.run(["git", "show", ref], capture_output=True, check=True).stdout


def clave(r):
    return r["sensor"], str(r["datetime_utc"])[:16]


alertas = json.loads(leer(f"{LISTA}:{RUTA}"))["alertas"]
series, salida = {}, []
for a in alertas:
    v = a["volcan"]
    if v not in series:
        series[v] = json.loads(leer(f"{SERIE}:data/mirova_equivalent/{v}.json"))["records"]
    hallados = [r for r in series[v] if clave(r) == clave(a)]
    assert len(hallados) == 1, (v, clave(a), len(hallados))
    salida.append({"volcan": v, "registro": hallados[0]})

commit = subprocess.run(["git", "rev-parse", SERIE], capture_output=True, check=True, text=True).stdout.strip()
with open(SALIDA, "wb") as f:
    f.write(gzip.compress(json.dumps({"serie_de_origen": commit, "n": len(salida), "alertas": salida},
                                     ensure_ascii=False, indent=1).encode("utf-8"), mtime=0))
print(len(salida), commit[:9])
