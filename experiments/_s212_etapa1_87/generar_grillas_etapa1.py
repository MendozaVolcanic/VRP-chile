"""S212: grillas de MIROVA para la etapa 1 de los 87 (10 volcanes del Ranking SERNAGEOMIN 2023 sin entrada previa).

POR QUÉ la misma regla de los 34 (experiments/_s172_sombra34/generar_grillas_34.py): MIROVA no vigila estos volcanes y
no hay GeoTIFF suyo del que sacar el punto de referencia, así que (X0, Y0) es el UTM del lat/lon de volcanoes.yaml en la
zona estándar por longitud, con roi_v750 «def» (la regla con que se generaron los 34, que reproduce a 8 de los 11 Tier
A a 1 m). Sólo agrega al final de pipeline/grillas_mirova.yaml; nunca reescribe lo que había.

Uso: python experiments/_s212_etapa1_87/generar_grillas_etapa1.py [--escribir]
"""
import argparse
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "experiments" / "_s172_sombra34"))
import generar_grillas_34 as G  # noqa: E402

ETAPA1 = ["Socompa", "Maipo", "Fui", "PuntiagudoCordonCenizos", "Hornopiren", "ApagadoHualaihue", "Yanteles",
          "Lautaro", "Reclus", "MonteBurney"]
CABECERA = ("# S212, etapa 1 de los 87 (experiments/_s212_etapa1_87/generar_grillas_etapa1.py; plan aprobado por Nicolás en\n"
            "# S211). Misma regla que los 34: (X0, Y0) = UTM del lat/lon de volcanoes.yaml, sin TIF de MIROVA.\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--escribir", action="store_true")
    a = ap.parse_args(argv)
    volcanes = yaml.safe_load(G.VOLCANES_YAML.read_text(encoding="utf-8"))["volcanoes"]
    texto = G.GRILLAS_YAML.read_text(encoding="utf-8")
    grillas = yaml.safe_load(texto)["volcanes"]
    sin = G.los_34(volcanes, grillas)
    if sorted(v["name"] for v in sin) != sorted(ETAPA1):
        print(f"ERROR: los volcanes activos sin grilla no son los 10 de la etapa 1: {[v['name'] for v in sin]}",
              file=sys.stderr)
        return 1
    lineas = [G.linea(v["name"], G.entrada(v)) for v in sin]
    bloque = CABECERA + "\n".join(lineas) + "\n"
    print(bloque)
    if a.escribir:
        if not texto.endswith("\n"):
            texto += "\n"
        G.GRILLAS_YAML.write_text(texto + bloque, encoding="utf-8", newline="")
        print("escrito en", G.GRILLAS_YAML)
    return 0


if __name__ == "__main__":
    sys.exit(main())
