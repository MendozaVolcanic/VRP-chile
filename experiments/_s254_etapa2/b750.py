"""S254, condición B de S251_PREREG_ETAPA2: brazo VIIRS 750 con el recorte al cuadro (D48) encendido.

POR QUÉ. La condición B pregunta si botar el suelo fuera del cuadro de la grilla también sirve en la banda de 750 m. Es una
MEDICIÓN: rehace sólo los records de 750 m desde los mismos recortes, con el interruptor puesto en memoria. No toca el perfil
ni el detector, y lo que sale no se aplica a lo publicado (queda bajo una carpeta b750).

Uso: igual que scripts/rehacer_desde_recortes.py (--original es la entrega original completa; aquí se filtra a 750 m).
"""
import json
import os
import shutil
import sys
from pathlib import Path

PERFIL = "_s172_retro_s251"
os.environ["VRP_PROFILE"] = PERFIL
os.environ.setdefault("OMP_NUM_THREADS", "1")
RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
from pipeline import profile  # noqa: E402

profile.ENABLE_V750_RECORTE_CUADRO = True     # los procesos hijos vuelven a importar este módulo y quedan igual
from scripts import rehacer_desde_recortes as R  # noqa: E402

_entregar = R.Borde.entregar


def _solo_750(self, *a, **k):
    return {p: f for p, f in _entregar(self, *a, **k).items() if p.endswith("_750")}


R.Borde.entregar = _solo_750


def filtrar(original: Path, destino: Path) -> Path:
    """Copia la entrega original dejando sólo los records de 750 m: así los demás no cuentan como pasadas que faltan."""
    d = destino / original.name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for p in original.glob("*.json"):
        if p.name == "resumen.json":
            shutil.copy(p, d / p.name)
            continue
        s = json.loads(p.read_text(encoding="utf-8"))
        s["records"] = [r for r in s["records"] if r["sensor"].endswith("_750")]
        (d / p.name).write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    return d


if __name__ == "__main__":
    a = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    orig = filtrar(Path(a["--original"]), Path(a["--salida"]) / "original750")
    sys.exit(R.rehacer(PERFIL, a["--recortes"], orig, a["--salida"], None, int(a.get("--procesos", 1)),
                       float(a["--margen-cuadro"]) if "--margen-cuadro" in a else None, 0.0))
