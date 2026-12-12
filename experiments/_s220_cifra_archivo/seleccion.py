# Selección común de los dos pasos del reproceso S220: los records de data/mirova_equivalent con alguna muestra I04
# llevada al techo (diag_codigo_mirova.px_saturados_al_techo > 0) que todavía no tienen vrp_mw_valor_archivo.
import json
from pathlib import Path

CLAVE = "vrp_mw_valor_archivo"


def seleccionar(raiz):
    """Lista de (archivo, record) en el árbol `raiz`, en orden de archivo y de record."""
    out = []
    for p in sorted((Path(raiz) / "data" / "mirova_equivalent").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        for r in d.get("records", []) if isinstance(d, dict) else []:
            dg = r.get("diag_codigo_mirova") or {}
            if (dg.get("px_saturados_al_techo") or 0) > 0 and CLAVE not in dg:
                out.append((p, r))
    return out


def llave(volcan, r):
    return f"{volcan}|{r.get('datetime_utc')}|{r.get('sensor')}|{r.get('granule')}"
