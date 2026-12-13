"""S221: mutaciones dirigidas al arreglo de la banda 10 (sin 0,29 en Colección 2) y a la versión 2 del bloque.

Cada mutación reescribe swir/detector_piso_b.py, corre las pruebas del piso B y restaura el archivo (try/finally).
Una mutación «muere» si alguna prueba falla. Uso: python experiments/_s221_piso_b/mutar_banda10.py
"""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ARCH = RAIZ / "swir" / "detector_piso_b.py"
PRUEBAS = ["tests/test_swir_piso_b_banda10_c2_s221.py", "tests/test_swir_piso_b_s216.py"]
LLAMADA = ("    r_term = radiancia_tir_termica(tir, upwelling=upwelling, emisividad=emisividad, "
           "transmisividad=transmisividad)")

MUTACIONES = [
    ("M1 vuelve el 0,29 en Landsat 8", LLAMADA,
     LLAMADA[:-1] + ", offset_b10=0.29 if getattr(esc, 'plataforma', '') == 'Landsat-8' else 0.0)"),
    ("M2 vuelve el 0,29 en todo Landsat", LLAMADA, LLAMADA[:-1] + ", offset_b10=0.29)"),
    ("M3 suma 0,29 en vez de restar", LLAMADA, LLAMADA[:-1] + ", offset_b10=-0.29)"),
    ("M4 versión vuelve a 1", "VERSION = 2", "VERSION = 1"),
    ("M5 offset por defecto 0,29 en la Ec. 32", "offset_b10: float = 0.0", "offset_b10: float = 0.29"),
]


def main():
    original = ARCH.read_text(encoding="utf-8")
    muertas = 0
    for nombre, viejo, nuevo in MUTACIONES:
        assert original.count(viejo) == 1, f"{nombre}: el texto a mutar no aparece una sola vez"
        try:
            ARCH.write_text(original.replace(viejo, nuevo), encoding="utf-8")
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x", *PRUEBAS],
                               cwd=RAIZ, capture_output=True, text=True)
        finally:
            ARCH.write_text(original, encoding="utf-8")
        murio = r.returncode != 0
        muertas += murio
        print(f"{nombre}: {'MUERE' if murio else 'SOBREVIVE'} ({r.stdout.strip().splitlines()[-1]})")
    print(f"\n{muertas} de {len(MUTACIONES)} mutaciones mueren")


if __name__ == "__main__":
    main()
