"""S254, condición A de S251_PREREG_ETAPA2: Suomi NPP (VIIRS 375) con la posición corregida con NOAA, cenit bajo 50 grados.

POR QUÉ. La posición definitiva de NASA para Suomi NPP queda corrida decenas de metros respecto de la que usó MIROVA. NOAA
publica su propia posición; con el modelo sellado (suomi/modelo_v5.npz, nada de MIROVA adentro) se corrige barrido por barrido.
El control de la regla: el mismo modelo con el corrimiento de OTRO día tiene el mismo tamaño pero no es el de la pasada; si
gana igual, no se está midiendo la posición. Es una MEDICIÓN: no toca el detector ni lo publicado.

El código del modelo (suomi/q*.py) es el de la lateral de Suomi NPP (S251), copiado sin cambios. La elección de donantes es la
de su verificador (verif/v4_nulo.py): mismo lado del barrido, cenit a menos de 4 grados, otro día, primero el mismo volcán.

Uso: python snpp.py corr | correr BRAZO (cero, real, don0 a don4) | leer
"""
import datetime as dt
import glob
import io
import json
import os
import re
import shutil
import sys
from pathlib import Path

PERFIL = "_s172_retro_s251"
os.environ["VRP_PROFILE"] = PERFIL
os.environ.setdefault("OMP_NUM_THREADS", "1")
AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
SUOMI = AQUI / "suomi"
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
import numpy as np  # noqa: E402

from scripts import rehacer_desde_recortes as R  # noqa: E402

T = Path("C:/vrp-trabajo/temporales/s254/etapa2")
W = T / "snpp"
DISCO = Path("D:/claude/vrp-chile/vrp-trabajo/s254_etapa2")
POS = Path("D:/claude/vrp-chile/vrp-trabajo/s251_suomi/pos")
RT, HS = 6378137.0, 833e3
CORTE = 50.0


def clave(volcan, granulo):
    m = re.search(r"\.A(\d{7})\.(\d{4})\.", granulo)
    return f"{dt.datetime.strptime(m[1] + m[2], '%Y%j%H%M'):%Y%m%d_%H%M}_{volcan}"


def recortes():
    return {clave(f.parent.name, f.name): f for f in sorted(DISCO.glob("rec/*/*/VIIRS375__VNP02IMG*.npz"))}


def corr():
    """Por pasada: alinea la posición de NOAA sobre el recorte y aplica el modelo sellado. Deja el corrimiento por barrido."""
    previo = os.getcwd()
    os.chdir(SUOMI)                      # q3 lee vol.json de la carpeta de trabajo
    sys.path.insert(0, str(SUOMI))
    import q1
    from q3 import carga
    from q4 import VS, fila_base, med_por, prep, rob  # noqa: F401
    from q7 import X2, lutpix  # noqa: F401
    from q9 import OP, Xg
    z = np.load("modelo_v5.npz")
    M = {v: z["m_" + v] for v in VS}
    ps, pt, P9 = z["ps"], z["pt"], {"tz": z["tz"], "lados": z["lados"]}

    def tabla(q):               # la de q10.py
        n = len(q["K"])
        f = lambda e: med_por(e, q["g"], n)
        F = fila_base(q, M)
        s = f((q["s"] - lutpix(q, ps) - M[q["v"]][q["c"]] * q["tz"]) / q["gs"])
        return np.c_[q["K"], F, s, np.full(n, VS.index(q["v"])), np.zeros(n)]

    Yf = lambda X: np.stack([w * X[:, 3] ** p for w in (np.ones(len(X)), X[:, 5]) for p in range(7)], -1)
    pos = {}
    for f in POS.glob("*.npz"):
        if ".tmp" not in f.name:
            b = f.stem
            pos.setdefault(b[14:], []).append((dt.datetime.strptime(b[:13], "%Y%m%d_%H%M"), f))
    (DISCO / "par").mkdir(parents=True, exist_ok=True)
    W.mkdir(parents=True, exist_ok=True)
    out, causas = {}, {}
    for k, ruta in recortes().items():
        h, v = dt.datetime.strptime(k[:13], "%Y%m%d_%H%M"), k[14:]
        cand = [f for t, f in pos.get(v, []) if dt.timedelta(0) <= h - t <= dt.timedelta(minutes=25)]
        if not cand:
            causas[k] = "sin posición de NOAA"
            continue
        a = np.load(ruta)
        r = None
        for f in cand:
            r = q1.par(a, int(a["linea0"]), int(a["col0"]), np.load(f))
            if r is not None:
                break
        if r is None:
            causas[k] = "NOAA no calza con el recorte"
            continue
        fp = DISCO / "par" / f"{k}.npz"
        np.savez_compressed(fp, **r)
        q = carga(2, [str(fp)], k)
        if not q:
            causas[k] = "menos de 5000 píxeles útiles"
            continue
        Tq = tabla(prep(q[0]))
        Tq = Tq[np.isfinite(Tq).all(1) & (Tq[:, 7] > 300)]
        if len(Tq) == 0:
            causas[k] = "ningún barrido con píxeles suficientes"
            continue
        c = float(np.degrees(np.nanmedian(r["zen"])))
        op = "tz" if c < CORTE else "lados"
        es = Tq[:, 8] - Xg(Tq, OP[op])[0] @ P9[op]
        et = Tq[:, 2] - Yf(Tq) @ pt
        out[k] = dict(u=[float(x) for x in r["u"]], cenit=float(np.nanmedian(a["ang_sensor_zenith"])),
                      th=float(np.nanmedian(r["th"])), zen=c,
                      esc=[[int(x[0]), int(x[7]), float(e), float(t), float(x[6])] for x, e, t in zip(Tq, es, et)])
    os.chdir(previo)
    (W / "corr.json").write_text(json.dumps(out), encoding="utf-8")
    (W / "causas.json").write_text(json.dumps(causas, ensure_ascii=False), encoding="utf-8")
    print("recortes", len(recortes()), "con corrimiento", len(out), "sin él", len(causas))
    import collections
    print(collections.Counter(causas.values()))


def donantes(Q, k, n=5):
    q, v, c = Q[k], k[14:], []
    for d, o in Q.items():
        if d[:8] == k[:8] or len(o["esc"]) < 3 or np.sign(o["th"]) != np.sign(q["th"]) or abs(o["zen"] - q["zen"]) > 4:
            continue
        c.append((d[14:] != v, abs(o["zen"] - q["zen"]), d))
    return [x[2] for x in sorted(c)[:n]]


def trasplante(et, ed):
    """Los valores del donante sobre los barridos del receptor, por orden."""
    et, ed = np.array(sorted(et)), np.array(sorted(ed))
    i = np.linspace(0, len(ed) - 1, len(et)) if len(et) > len(ed) else np.arange(len(et)) + (len(ed) - len(et)) // 2
    j, o = np.arange(len(ed)), et.copy()
    o[:, 2], o[:, 3] = np.interp(i, j, ed[:, 2]), np.interp(i, j, ed[:, 3])
    return o


def corrimiento(brazo):
    """{clave: (u, esc)} de las pasadas que este brazo mueve: cenit mediano del recorte bajo 50 grados."""
    Q = json.loads((W / "corr.json").read_text(encoding="utf-8"))
    out = {}
    for k, q in Q.items():
        if q["cenit"] >= CORTE or brazo == "cero":
            continue
        if brazo == "real":
            out[k] = (q["u"], np.array(q["esc"]))
        else:
            d = donantes(Q, k)
            i = int(brazo[3:])
            if i < len(d) and len(q["esc"]):
                out[k] = (q["u"], trasplante(q["esc"], Q[d[i]]["esc"]))
    return out


_MOVER, _PAR = {}, {}
_posicion, _entregar = R.Borde.posicion, R.Borde.entregar


def _posicion_corrida(self, ruta):
    la, lo, ang = _posicion(self, ruta)
    k = clave(self.volcan, self._geo[Path(ruta).name])
    if k in _MOVER:
        u, e = _MOVER[k]
        z = np.load(DISCO / "par" / f"{k}.npz")
        fi, zen = z["fila"] // 32, z["zen"].astype(float)
        assert zen.shape == la.shape, f"{k}: el par no tiene la forma del recorte"
        gs = (np.cos(zen) * -RT + np.sqrt((RT * np.cos(zen)) ** 2 + HS ** 2 + 2 * RT * HS)) / np.cos(zen) / HS
        ds = np.interp(fi, e[:, 0], e[:, 2])[:, None] * gs
        t = np.interp(fi, e[:, 0], e[:, 3])[:, None]
        la, lo = la + (ds * u[1] + t * u[3]) / 111195.0, lo + (ds * u[0] + t * u[2]) / (111195.0 * np.cos(np.radians(la)))
    return la, lo, ang


def _solo_suomi(self, *a, **k):
    return {p: f for p, f in _entregar(self, *a, **k).items() if p == "VIIRS_SNPP"}


R.Borde.posicion, R.Borde.entregar = _posicion_corrida, _solo_suomi
if os.environ.get("S254_BRAZO"):        # también en los procesos hijos
    _MOVER.update(corrimiento(os.environ["S254_BRAZO"]))


def original_suomi():
    """Una sola entrega con los records de Suomi 375 de todos los trozos."""
    d = W / "original" / "compartido-1-2026-01-01_2026-08-31-intento-1"
    if d.exists():
        return d
    d.mkdir(parents=True)
    recs, dias, perfil = {}, {}, None
    for o in sorted((T / "orig").glob("compartido-*")):
        res = json.loads((o / "resumen.json").read_text(encoding="utf-8"))
        perfil = res["perfil"]
        for v, ds in res["volcanes"].items():
            dias.setdefault(v, {}).update(ds)
            if (o / f"{v}.json").exists():
                s = json.loads((o / f"{v}.json").read_text(encoding="utf-8"))
                recs.setdefault(v, []).extend(r for r in s["records"] if r["sensor"] == "VIIRS_SNPP")
    for v, ds in dias.items():
        con = {r["datetime_utc"][:10] for r in recs.get(v, [])}
        dias[v] = {x: e for x, e in ds.items() if x in con}
        (d / f"{v}.json").write_text(json.dumps({"volcano": v, "records": recs.get(v, [])}), encoding="utf-8")
    (d / "resumen.json").write_text(json.dumps({"perfil": perfil, "volcanes": dias}), encoding="utf-8")
    return d


def correr(brazo):
    os.environ["S254_BRAZO"] = brazo
    _MOVER.clear()
    _MOVER.update(corrimiento(brazo))
    salida = W / brazo
    shutil.rmtree(salida, ignore_errors=True)
    print(brazo, "pasadas que mueve", len(_MOVER))
    return R.rehacer(PERFIL, DISCO / "rec", original_suomi(), salida, None, 2, None, 0.0)


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    if sys.argv[1] == "corr":
        corr()
    else:
        sys.exit(correr(sys.argv[2]))


if __name__ == "__main__":
    main()
