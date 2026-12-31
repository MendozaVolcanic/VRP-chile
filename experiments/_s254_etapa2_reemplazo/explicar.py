"""S254: escribe, una por una, las alertas publicadas que el reemplazo de enero a agosto dejaría de mostrar.

POR QUÉ. scripts/inventario_alertas_reemplazo.py no deja aplicar si borra una alerta sin explicación en
docs/alertas_perdidas_explicadas.json. Aquí quedan PROPUESTAS con `aprobado_por` y `fecha` vacíos: el inventario las rechaza
así, a propósito. Se copian a docs/ sólo con la aprobación del dueño, llenando esos dos campos.

Uso: python explicar.py DIR_DEL_ENSAYO   (el --trabajo de armar.py)
"""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "_s249_historia"))
import comparar_mirova as CM  # noqa: E402


def mw(x):
    return f"{x:.3f}".replace(".", ",")


def main():
    t = Path(sys.argv[1])
    perdidas = json.loads((t / "noche" / "inventario.json").read_text(encoding="utf-8"))["perdidas"]
    mir = CM.leer_mirova([t / "cons.csv"], "2026-01-01", "2026-08-31")
    cache = {}

    def rec(d, v):
        if (d, v) not in cache:
            s = json.loads((t / d / "data" / "mirova_equivalent" / f"{v}.json").read_text(encoding="utf-8"))
            cache[d, v] = {(r["datetime_utc"], r["sensor"]): r for r in s["records"]}
        return cache[d, v]

    out = []
    for p in perdidas:
        k = (p["datetime_utc"], p["sensor"])
        a, b = rec("pub", p["volcan"])[k], rec("noche", p["volcan"])[k]
        m = CM.buscar(mir.get((p["volcan"], CM.familia(p["sensor"])), []), CM.t(p["datetime_utc"]))
        antes = f"Con el método anterior daba {mw(a.get('vrp_mw') or 0)} MW en {a.get('n_anomalous_pixels')} píxeles."
        if not b.get("n_anomalous_pixels"):
            ahora = "Con las reglas vigentes ninguna celda queda alertada."
        else:
            assert b.get("distance_class") == "far", (p, b.get("distance_class"))
            d = f"{b['final_hotspot_dist_km']:.1f}".replace(".", ",")
            ahora = (f"Con las reglas vigentes hay {mw(b.get('vrp_mw') or 0)} MW en {b['n_anomalous_pixels']} celdas, pero la de mayor "
                     f"radiancia queda a {d} km, fuera de la cumbre, y el tablero no la publica.")
        if not m:
            ref = "La tabla de MIROVA no tiene esa pasada, así que no se puede comparar."
        elif m[1] == 0:
            ref = "La tabla de MIROVA da 0 en esa pasada."
        elif m[2] == "FALSO_POSITIVO":
            ref = f"MIROVA registra {mw(m[1])} MW como calor lejano (falso positivo en su tabla)."
        else:
            ref = (f"MIROVA publica {mw(m[1])} MW: es una alerta de MIROVA que se pierde. Es Aqua medido con la versión definitiva; "
                   "la causa no está comprobada." if p["sensor"] == "MODIS_AQUA" else f"MIROVA publica {mw(m[1])} MW: causa sin comprobar.")
        out.append({"volcan": p["volcan"], "sensor": p["sensor"], "datetime_utc": p["datetime_utc"],
                    "explicacion": f"Reemplazo de enero a agosto de 2026 con las reglas de MIROVA. {antes} {ahora} {ref} "
                                   "Medición: experiments/_s254_etapa2_reemplazo/.", "aprobado_por": "", "fecha": ""})
    (AQUI / "alertas_perdidas_propuestas.json").write_text(json.dumps({"alertas": out}, ensure_ascii=False, indent=1) + "\n",
                                                          encoding="utf-8", newline="\n")
    print(len(out), "propuestas")


if __name__ == "__main__":
    main()
