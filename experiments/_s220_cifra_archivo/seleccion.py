# Selección común de los dos pasos del reproceso S220: los records de data/mirova_equivalent con alguna muestra I04
# llevada al techo (diag_codigo_mirova.px_saturados_al_techo > 0) que todavía no tienen vrp_mw_valor_archivo.
import json
from pathlib import Path

CLAVE = "vrp_mw_valor_archivo"
# Lo que tiene que ser igual entre lo publicado y lo recalculado para insertar el número (verificador de #1318: también
# los dos contadores de saturación, que dicen si la segunda corrida se disparó por las mismas muestras).
COMPARAR = ("vrp_mw", "n_anomalous_pixels", "distance_class", "final_hotspot_lat", "final_hotspot_lon")
COMPARAR_DIAG = ("px_saturados_al_techo", "px_saturados_radio_km")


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


def firma(r):
    """Los campos que deben coincidir, del record r (publicado o recalculado)."""
    dg = r.get("diag_codigo_mirova") or {}
    out = {k: r.get(k) for k in COMPARAR}
    out.update({f"diag.{k}": dg.get(k) for k in COMPARAR_DIAG})
    return out
