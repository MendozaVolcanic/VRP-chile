"""S221: lee del MTL real de escenas Landsat 8 Colección 2 los campos de calibración de TIRS (banda 10).

POR QUÉ: el DFCB de Colección 2 (LSDS-1822 v7.0, p. 34 del PDF) documenta el campo DATA_SOURCE_TIRS_STRAY_LIGHT_
CORRECTION; si aparece en el MTL de las escenas que lee el piso B, la corrección de luz parásita viene aplicada en el
producto y restar el 0,29 de Layana 2020 §2.5 sería doble corrección. Se imprimen sólo campos de metadato público.

Uso: python experiments/_s221_piso_b/mtl_luz_parasita.py RUTA_ENV ID_ESCENA [ID_ESCENA ...]
"""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

CAMPOS = ("LANDSAT_PRODUCT_ID", "COLLECTION_NUMBER", "PROCESSING_SOFTWARE_VERSION", "DATE_PRODUCT_GENERATED",
          "DATA_SOURCE_TIRS_STRAY_LIGHT_CORRECTION", "TIRS_SSM_MODEL", "RADIANCE_MULT_BAND_10", "RADIANCE_ADD_BAND_10",
          "K1_CONSTANT_BAND_10", "K2_CONSTANT_BAND_10")


def main():
    for linea in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.lstrip().startswith("#"):
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())
    from swir import lector_landsat as L
    from swir.volcanes import por_nombre
    v = por_nombre("Lascar")
    with L.ClienteM2M() as cli:
        for did in sys.argv[2:]:
            fecha = f"{did.split('_')[3][:4]}-{did.split('_')[3][4:6]}-{did.split('_')[3][6:]}"
            item = next(e for e in L.buscar(v, fecha, fecha, cliente=cli) if e["id_escena"] == did)
            urls = cli.urls(item["entity_id"], did, {"mtl": "_MTL.txt"})
            texto = L._bajar_mtl(urls["mtl"], did)
            print(f"\n== {did}")
            for linea in texto.splitlines():
                clave = linea.split("=")[0].strip()
                if clave in CAMPOS:
                    print("  " + linea.strip())


if __name__ == "__main__":
    main()
