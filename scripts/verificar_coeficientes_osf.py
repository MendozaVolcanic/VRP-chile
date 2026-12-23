"""Comprueba los coeficientes de VRP contra el archivo publico de MIROVA (OSF zm62w, v2.5, CC BY 4.0).

POR QUE. La portada dice que nuestra formula reproduce la potencia que MIROVA archivo. Este script es la fuente de esa
cifra. Toma las radiancias que publica MIROVA (Tot_Lmir_hot y Tot_Lmir_bk), aplica VRP = k * A * (L_hot - L_bk) con
nuestros k y areas, y lo compara con la columna VRP. Prueba la formula y sus constantes; NO prueba la deteccion ni las
radiancias que calcula este proyecto.

Uso: python scripts/verificar_coeficientes_osf.py VRP_GLOBAL_ARCHIVE_2025.csv
El archivo (98 MB) se baja de https://osf.io/zm62w/ y no se guarda en el repositorio.
"""
import sys

import pandas as pd

# Resolucion en m: (k en W por W m-2 sr-1 um-1 y m2, area del pixel en m2). Los mismos valores del pipeline
# (tests/test_coefficients.py los fija).
SENSORES = {1000: ("MODIS", 18.9, 1.0e6), 750: ("VIIRS 750 m", 19.7, 562500.0), 375: ("VIIRS 375 m", 18.0, 140625.0)}
# Numeros GVP de los 11 volcanes con referencia de MIROVA. Tupungatito (357010) no esta en el archivo v2.5.
VOLCANES = (355030, 355100, 355120, 357010, 357040, 357070, 357090, 357110, 357120, 357150, 358041)
TOLERANCIA_PCT = 0.17


def comparar(tabla: pd.DataFrame) -> list[dict]:
    """Error porcentual de k * A * dL contra la VRP archivada, por sensor. Solo filas con VRP positiva."""
    salida = []
    for metros, (nombre, k, area) in SENSORES.items():
        filas = tabla[(tabla["Resolution"] == metros) & (tabla["VRP"] > 0)]
        if filas.empty:
            continue
        error = ((k * area * (filas["Tot_Lmir_hot"] - filas["Tot_Lmir_bk"])) / filas["VRP"] - 1).abs() * 100
        salida.append({"sensor": nombre, "n": len(filas), "dentro_pct": 100 * (error <= TOLERANCIA_PCT).mean(),
                       "mediana_pct": error.median(), "maximo_pct": error.max()})
    return salida


def main() -> None:
    tabla = pd.read_csv(sys.argv[1])
    for grupo, filas in (("11 volcanes", tabla[tabla["IDvolc"].isin(VOLCANES)]), ("mundo", tabla)):
        print(f"{grupo}: {len(filas)} filas")
        for r in comparar(filas):
            print(f"  {r['sensor']}: n={r['n']}, dentro de {TOLERANCIA_PCT} %: {r['dentro_pct']:.2f} %, "
                  f"error mediano {r['mediana_pct']:.4f} %, maximo {r['maximo_pct']:.2f} %")


if __name__ == "__main__":
    main()
