"""Guarda lo que la réplica de MIROVA dejó de marcar al rehacer enero a agosto de 2026.

POR QUÉ. Son puntos apenas más tibios que su entorno: calor fumarólico débil o variación del fondo. La vista principal no los
publica porque MIROVA tampoco; aquí se conservan para el Laboratorio.

Uso: python experiments/_s255_ver_mas/extraer.py  (desde la raíz del repo, con `git fetch origin --tags` hecho).
Compara dos versiones FIJAS de la serie: la etiqueta anterior al reemplazo y el commit que lo publicó. No lee origin/main: ahí la
serie ya está reemplazada y las pasadas que se buscan no tienen calor (hallazgo A-12 de la ronda 21 de Codex).
Entra una pasada que tenía calor y hoy no tiene, y la que estaba en la zona del cráter y hoy sólo tiene calor lejano.
Escribe el registro completo en esta carpeta y la lista corta que lee el Laboratorio (frontend/experimental/ver_mas.json).
"""
import gzip
import json
import subprocess

ANTES = "pre-s255-etapa2"
DESPUES = "d46ef22226d41d19080e1433785f9b2bb8dbd5ab"
DESDE, HASTA = "2026-01-01", "2026-08-31"
VOLCANES = ("Isluga Lascar Lastarria Tupungatito PlanchonPeteroa NevadosDeChillan Copahue Llaima Villarrica "
            "PuyehueCordonCaulle Chaiten").split()   # de norte a sur
COMPLETO = "experiments/_s255_ver_mas/alertas_que_la_replica_no_marca_2026_ene_ago.json.gz"
CORTO = "frontend/experimental/ver_mas.json"


def serie(ref, volcan):
    crudo = subprocess.run(["git", "show", f"{ref}:data/mirova_equivalent/{volcan}.json"], capture_output=True, check=True).stdout
    return json.loads(crudo)["records"]


def clave(r):
    return r["sensor"], str(r["datetime_utc"])[:16]


def calor(r):
    return bool(r) and (r.get("vrp_mw") or 0) > 0


def crater(r):
    return r.get("distance_class") == "summit"


def main():
    alertas, puntos = [], []
    for v in VOLCANES:
        hoy = {clave(r): r for r in serie(DESPUES, v)}
        for r in sorted(serie(ANTES, v), key=clave):
            n = hoy.get(clave(r))
            if not DESDE <= clave(r)[1][:10] <= HASTA or not calor(r) or (calor(n) and (crater(n) or not crater(r))):
                continue
            alertas.append({"volcan": v, "registro": r})
            puntos.append({"volcan": v, "sensor": r["sensor"], "utc": clave(r)[1], "mw": r["vrp_mw"], "km": r["final_hotspot_dist_km"],
                           "crater": crater(r), "lejano_hoy": calor(n)})
    with open(COMPLETO, "wb") as f:
        f.write(gzip.compress(json.dumps({"serie_de_origen": ANTES, "serie_que_la_reemplaza": DESPUES, "n": len(alertas), "alertas": alertas},
                                         ensure_ascii=False, indent=1).encode("utf-8"), mtime=0))
    with open(CORTO, "w", encoding="utf-8", newline="\n") as f:
        f.write('{"desde": "%s", "hasta": "%s", "puntos": [\n' % (DESDE, HASTA)
                + ",\n".join(json.dumps(p, ensure_ascii=False) for p in puntos) + "\n]}\n")
    print(len(alertas), "pasadas,", sum(p["crater"] for p in puntos), "en la zona del cráter")


if __name__ == "__main__":
    main()
