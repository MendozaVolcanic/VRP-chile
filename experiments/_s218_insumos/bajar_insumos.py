"""S218 insumos: baja UNA vez los gránulos de NASA de la auditoría de lectura (casos.json del agente de insumos).

POR QUÉ: los auditores de F1 a F5 comparan nuestra lectura, píxel a píxel, contra la documentación y una segunda fuente;
todos leen los mismos archivos. Esto corre sólo en la rama s218-insumos-lectura, en un workflow temporal de sólo
lectura, y sube los archivos como artefactos.

Reglas: sólo EARTHDATA_TOKEN (nunca usuario y clave); un solo login, sin reintentos sobre la credencial (A71); si la
autenticación o cualquier descarga falla, se detiene y lo escribe. Un gránulo se elige por short_name, versión y minuto
de inicio exacto (CMR devuelve también el gránulo anterior, que termina en ese minuto).
"""
import hashlib
import json
import os
import sys
from pathlib import Path

# Fila: caso, short_name, versión, minuto de inicio UTC (generada desde casos.json, sin transcribir a mano).
LISTA = [
    ["C1", "VJ202IMG", "2.1", "2026-12-03T19:42"],
    ["C1", "VJ203IMG", "2.1", "2026-12-03T19:42"],
    ["C1", "VJ202MOD", "2.1", "2026-12-03T19:42"],
    ["C1", "VJ203MOD", "2.1", "2026-12-03T19:42"],
    ["C1", "VJ214IMG", "002", "2026-12-03T19:42"],
    ["C1", "VJ214", "002", "2026-12-03T19:42"],
    ["C2", "VJ202IMG", "2.1", "2026-12-09T19:30"],
    ["C2", "VJ203IMG", "2.1", "2026-12-09T19:30"],
    ["C2", "VJ202MOD", "2.1", "2026-12-09T19:30"],
    ["C2", "VJ203MOD", "2.1", "2026-12-09T19:30"],
    ["C2", "VJ214IMG", "002", "2026-12-09T19:30"],
    ["C2", "VJ214", "002", "2026-12-09T19:30"],
    ["C3a", "VJ202IMG", "2.1", "2026-11-28T05:36"],
    ["C3a", "VJ203IMG", "2.1", "2026-11-28T05:36"],
    ["C3a", "VJ214IMG", "002", "2026-11-28T05:36"],
    ["C3a", "VJ214", "002", "2026-11-28T05:36"],
    ["C3b", "VJ102MOD", "2.1", "2026-11-30T05:54"],
    ["C3b", "VJ103MOD", "2.1", "2026-11-30T05:54"],
    ["C3b", "VJ114IMG", "002", "2026-11-30T05:54"],
    ["C3b", "VJ114", "002", "2026-11-30T05:54"],
    ["C3c", "MYD021KM", "6.1", "2026-11-08T08:00"],
    ["C3c", "MYD03", "6.1", "2026-11-08T08:00"],
    ["C3c", "MYD14", "061", "2026-11-08T08:00"],
    ["C4a", "MYD021KM", "6.1", "2026-11-29T08:10"],
    ["C4a", "MYD03", "6.1", "2026-11-29T08:10"],
    ["C4a", "MYD14", "061", "2026-11-29T08:10"],
    ["C5a", "VJ202IMG", "2.1", "2026-12-08T18:12"],
    ["C5a", "VJ203IMG", "2.1", "2026-12-08T18:12"],
    ["C5a", "VJ214IMG", "002", "2026-12-08T18:12"],
    ["C5a", "VJ214", "002", "2026-12-08T18:12"],
    ["C5b", "VJ202MOD_NRT", "2.1", "2026-12-10T17:36"],
    ["C5b", "VJ203MOD_NRT", "2.1", "2026-12-10T17:36"],
    ["C5b", "VJ214IMG_NRT", "2", "2026-12-10T17:36"],
    ["C5b", "VJ214_NRT", "2", "2026-12-10T17:36"],
    ["C5c", "MYD021KM", "6.1", "2026-12-03T21:05"],
    ["C5c", "MYD03", "6.1", "2026-12-03T21:05"],
    ["C5c", "MYD14", "061", "2026-12-03T21:05"],
    ["C6", "MYD021KM", "6.1NRT", "2026-12-03T21:05"],
    ["C6", "MYD03", "6.1NRT", "2026-12-03T21:05"],
    ["C6", "MYD14", "6.1NRT", "2026-12-03T21:05"]
]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    out = Path(sys.argv[1])
    if not (os.environ.get("EARTHDATA_TOKEN") or "").strip():
        print("EARTHDATA_TOKEN vacio: no se corre (A71)", flush=True)
        return 2
    os.environ.pop("EARTHDATA_USERNAME", None)
    os.environ.pop("EARTHDATA_PASSWORD", None)
    sys.path.insert(0, os.getcwd())
    # Sólo por sus parches de módulo (bypass de /profile con token, IPv4, plazos de 60 s en hosts de NASA).
    # No se usa fetch.auth(): trae un bucle de reintentos de login.
    import pipeline.fetch  # noqa: F401
    import earthaccess
    print("earthaccess", earthaccess.__version__, flush=True)
    try:
        auth = earthaccess.login(strategy="environment")
    except Exception as e:  # una sola vez, sin reintento
        print(f"AUTH_FALLO una vez, se detiene: {type(e).__name__}: {e}", flush=True)
        return 3
    if not getattr(auth, "authenticated", False):
        print("AUTH_FALLO: login sin autenticar, se detiene", flush=True)
        return 3
    manifiesto = []
    for caso, sn, ver, minuto in LISTA:
        dest = out / caso
        dest.mkdir(parents=True, exist_ok=True)
        res = earthaccess.search_data(short_name=sn, version=ver,
                                      temporal=(minuto + ":00Z", minuto + ":59Z"), count=20)
        elegidos = []
        for g in res:
            ini = g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"]
            if ini[:16] == minuto:
                elegidos.append(g)
        print(f"{caso} {sn} v{ver} {minuto}: {len(res)} en CMR, {len(elegidos)} con inicio exacto", flush=True)
        if len(elegidos) != 1:
            manifiesto.append({"caso": caso, "short_name": sn, "version": ver, "inicio_utc": minuto,
                               "estado": f"NO_BAJADO: {len(elegidos)} granulos con inicio exacto"})
            continue
        # Igual que pipeline/fetch.py download_granules (S182): en runners de AWS us-west-2 earthaccess 0.17.0 se
        # marca in_region y baja por S3 con un temporal que revienta (FileExistsError, corrida 48641686780). Siempre
        # HTTPS; los bytes son los mismos.
        store = getattr(earthaccess, "__store__", None)
        if store is not None and getattr(store, "in_region", False):
            print("in_region=True -> False (HTTPS)", flush=True)
            store.in_region = False
        try:
            rutas = earthaccess.download(elegidos, local_path=str(dest), threads=1)
        except Exception as e:
            print(f"DESCARGA_FALLO {caso} {sn}: {type(e).__name__}: {e}", flush=True)
            json.dump(manifiesto, open(out / "manifiesto.json", "w"), indent=1)
            return 4
        rutas = [Path(r) for r in rutas if r and Path(r).exists()]
        if not rutas:
            print(f"DESCARGA_FALLO {caso} {sn}: sin archivo", flush=True)
            json.dump(manifiesto, open(out / "manifiesto.json", "w"), indent=1)
            return 4
        for r in rutas:
            manifiesto.append({"caso": caso, "short_name": sn, "version": ver, "inicio_utc": minuto,
                               "archivo": r.name, "bytes": r.stat().st_size, "sha256": sha256(r),
                               "url": (elegidos[0].data_links() or [None])[0], "estado": "OK"})
            print(f"  {r.name} {r.stat().st_size} B", flush=True)
    json.dump(manifiesto, open(out / "manifiesto.json", "w"), indent=1)
    malos = [m for m in manifiesto if m["estado"] != "OK"]
    print(f"listo: {len(manifiesto) - len(malos)} OK, {len(malos)} no bajados", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
