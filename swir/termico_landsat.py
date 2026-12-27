# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/termico_landsat.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Medir cuánto más caliente está el cráter que su entorno en la banda térmica de Landsat 8/9, toma por toma,
#                 junto a ocho círculos sin calor conocido. No decide alertas ni cambia ningún valor publicado.
# Lógica        : ajusta la temperatura del terreno con la altura (y, de día, con el sol que recibe cada ladera), mide el máximo
#                 del cráter y de los controles contra ese ajuste y juzga si la serie sirve para afirmar cambios.
# Modelo/método : regla determinística escrita antes de medir (experiments/_s244_landsat_termico/CRITERIO.md), sin ML.
# Límites       : temperatura de brillo, no de superficie. Píxel nativo de 100 m: un foco chico se ve más tibio de lo que es.
#                 No mide potencia. De día no separa calor propio de suelo que se calienta al sol.
# Datos entrada : Landsat 8/9 C2 nivel 2 (ST_TRAD, de día) y nivel 1 (B10, de noche); relieve Copernicus GLO-30.
#                 SIN datos personales.
# Responsable   : laboratorio VRP Chile (S244). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Serie térmica de Landsat en el cráter: la medida y el veredicto (puro, sin red).

POR QUÉ el térmico además del NHI: a 1,6 y 2,2 um sólo brilla lo que está a cientos de grados. A 10,9 um emite todo, también
un suelo tibio. El costo es que el sol, la nieve y la altura mueven la temperatura tanto como el volcán: por eso cada toma
lleva ocho controles medidos igual que el cráter."""
from __future__ import annotations

import datetime as dt
import json
import math

import numpy as np

from swir.lector_landsat import bit
from swir.noche_landsat import CORONA_MIN, GRAD_DESPEJADO

# ST_TRAD: USGS, «Landsat 8-9 Collection 2 Level 2 Science Product Guide» (LSDS-1619 v6.0), Tabla 6-1, p. 12: factor 0,001,
# relleno -9999. «Contains the Level 1 thermal band converted to thermal surface radiance» (p. 11).
ESCALA_TRAD, RELLENO_TRAD = 0.001, -9999
BITS_NUBE = (1, 2, 3)            # QA_PIXEL: borde de nube, cirro, nube (fuentes en swir/lector_landsat.py)
BIT_SOMBRA, BIT_NIEVE = 4, 5
ANILLO_M = (1000.0, 5000.0)
CONTROL_MIN_M, CONTROL_MAX_M, N_CONTROLES, MIN_CONTROLES = 1500.0, 5000.0, 8, 6
MARGEN_NUBE_M, MAX_NUBE, MIN_ANILLO = 500.0, 0.10, 0.5
MIN_TOMAS, FRAC_RESALTA, RHO_IGUAL = 10, 0.80, 0.5


class Geometria:
    """Relieve en una grilla UTM de 30 m, el círculo del cráter y sus ocho controles.

    POR QUÉ los controles se eligen con el relieve y nada más: si se eligieran mirando temperaturas, se podrían escoger los que
    dejan bien parado al cráter."""

    def __init__(self, z, x0, y0, cx, cy, radio_m, epsg):
        self.z = np.asarray(z, dtype=np.float64)
        self.x0, self.y0, self.cx, self.cy = float(x0), float(y0), float(cx), float(cy)
        self.radio_m, self.epsg = float(radio_m), int(epsg)
        alto, ancho = self.z.shape
        self.xx, self.yy = np.meshgrid(self.x0 + (np.arange(ancho) + .5) * 30, self.y0 - (np.arange(alto) + .5) * 30)
        self.d = np.hypot(self.xx - self.cx, self.yy - self.cy)
        g_fila, g_col = np.gradient(self.z, 30.0)
        self.dzdx, self.dzdy = g_col, -g_fila            # la fila crece hacia el sur
        self.pend = np.degrees(np.arctan(np.hypot(self.dzdx, self.dzdy)))
        self.crater = self.d <= self.radio_m
        self.corona = (self.d >= self.radio_m + 100) & (self.d <= 1000)
        self.anillo = (self.d >= ANILLO_M[0]) & (self.d <= ANILLO_M[1])
        self.controles = self._elegir()
        self.discos = [self.disco(x, y) for x, y in self.controles]

    def disco(self, x, y):
        return np.hypot(self.xx - x, self.yy - y) <= self.radio_m

    def _elegir(self):
        h, p = self.z[self.crater].mean(), self.pend[self.crater].mean()
        cand = []
        n = int(CONTROL_MAX_M // 250)
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x, y = self.cx + 250 * i, self.cy + 250 * j
                if CONTROL_MIN_M <= math.hypot(250 * i, 250 * j) <= CONTROL_MAX_M:
                    k = self.disco(x, y)
                    if np.isfinite(self.z[k]).all():
                        cand.append((round(abs(self.z[k].mean() - h) / 300 + abs(self.pend[k].mean() - p) / 15, 6), i, j, x, y))
        elegidos = []
        for _, _, _, x, y in sorted(cand):
            if all(math.hypot(x - a, y - b) >= 2 * self.radio_m + 100 for a, b in elegidos):
                elegidos.append((x, y))
                if len(elegidos) == N_CONTROLES:
                    return elegidos
        raise ValueError("el relieve no da ocho controles")

    def iluminacion(self, azimut, elevacion):
        """Coseno del ángulo entre el sol y la perpendicular al terreno; 0 si la ladera le da la espalda."""
        a, e = math.radians(azimut), math.radians(elevacion)
        sx, sy, sz = math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)
        return np.clip((sz - self.dzdx * sx - self.dzdy * sy) / np.sqrt(1 + self.dzdx ** 2 + self.dzdy ** 2), 0, None)


def radiancia_trad(dn):
    dn = np.asarray(dn)
    r = dn.astype(np.float64) * ESCALA_TRAD
    r[dn == RELLENO_TRAD] = np.nan
    return r


def una_por_paso(escenas):
    """Una escena por satélite y fecha: la definitiva antes que la preliminar (RT) y, a igualdad, la fila menor.

    POR QUÉ: el volcán suele caer en dos filas vecinas del mismo paso; contarlas dos veces inventaría tomas."""
    mejor = {}
    for e in escenas:
        p = e["id"].split("_")
        rango = (p[-1] == "RT", p[2])
        if (p[3], p[0]) not in mejor or rango < mejor[p[3], p[0]][0]:
            mejor[p[3], p[0]] = (rango, e)
    return [mejor[k][1] for k in sorted(mejor)]


def _entorno(t, m, variables):
    """Temperatura esperada del terreno en toda la grilla. Un segundo ajuste saca lo que se aparta mucho (lava, lagos)."""
    x = np.stack([np.ones(t.shape)] + variables, -1)
    for _ in range(2):
        c = np.linalg.lstsq(x[m], t[m], rcond=None)[0]
        res = t - x @ c
        centro = np.median(res[m])
        m = m & (np.abs(res - centro) <= 3 * 1.4826 * np.median(np.abs(res[m] - centro)) + 1e-6)
    return x @ c, float(c[1])


def medir(tb, geo, dia, qa=None, sol=None):
    """Mide una toma. tb: temperatura de brillo de B10 en °C, NaN sin dato. qa: QA_PIXEL (sólo de día). sol: (azimut, elevación).

    POR QUÉ no se responde sin el cráter completo o con menos de seis controles: un hueco no es frío."""
    tb = np.asarray(tb, dtype=np.float64)
    ok = np.isfinite(tb) & np.isfinite(geo.z)
    out = {"util": False, "despejada": False}
    nube = np.zeros(tb.shape, bool)
    if dia:
        for b in BITS_NUBE:
            nube |= bit(qa, b)
        cerca = geo.d <= geo.radio_m + MARGEN_NUBE_M
        out.update(nube=round(float(nube[cerca].mean()), 2), sombra=round(float(bit(qa, BIT_SOMBRA)[geo.crater].mean()), 2),
                   nieve=round(float(bit(qa, BIT_NIEVE)[geo.crater].mean()), 2))
    limpio = ok & ~nube
    frac = float(limpio[geo.anillo].mean())
    m = limpio & geo.anillo
    if not ok[geo.crater].all() or m.sum() < 500:
        return out
    esperado, _ = _entorno(tb, m, [geo.z / 1000] + ([geo.iluminacion(*sol)] if dia else []))

    def dif(k):
        p = np.unravel_index(np.argmax(np.where(k, tb, -np.inf)), tb.shape)
        return p, float(tb[p] - esperado[p])
    controles = [round(dif(k)[1], 2) if (limpio[k].mean() >= .9 and ok[k].all()) else None for k in geo.discos]
    p, d = dif(geo.crater)
    out.update(t_max=round(float(tb[p]), 2), t_entorno=round(float(esperado[p]), 2), dif=round(d, 2), dif_controles=controles)
    if dia:
        out["despejada"] = bool(out["nube"] <= MAX_NUBE and frac >= MIN_ANILLO)
    else:
        # La misma regla de cielo que la ficha nocturna de Villarrica (S232): la recta va con todo el anillo, sin sacar nada.
        a, b = np.polyfit(geo.z[m] / 1000, tb[m], 1)
        corona = float(np.nanmedian((tb - (a * geo.z / 1000 + b))[geo.corona]))
        out.update(grad=round(float(a), 2), corona=round(corona, 1),
                   despejada=bool(frac >= .9 and a <= GRAD_DESPEJADO and corona >= CORONA_MIN))
    vivos = [c for c in controles if c is not None]
    if len(vivos) >= MIN_CONTROLES:
        out.update(util=True, senal=round(d - float(np.median(vivos)), 2))
    return out


def _rangos(v):
    v = np.asarray(v, float)
    return np.array([(np.sum(v < x) + (np.sum(v == x) + 1) / 2) for x in v])


def veredicto(tomas):
    """Aplica el criterio sellado a las tomas despejadas de un volcán, todas de día o todas de noche."""
    ts = [t for t in tomas if t["util"] and t["despejada"]]
    v = {"n": len(ts), "sirve": "no_se_puede_decir"}
    if len(ts) < MIN_TOMAS:
        return v
    dif = np.array([t["dif"] for t in ts], float)
    c = np.array([[np.nan if k is None else k for k in t["dif_controles"]] for t in ts], float)
    med = np.nanmedian(c, 1)
    senal = dif - med
    v["frac_supera"] = round(float(np.mean(dif > np.nanmax(c, 1))), 2)
    v["resalta"] = bool(v["frac_supera"] >= FRAC_RESALTA)
    a, b = _rangos(dif), _rangos(med)
    rho = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else 0.0
    v["rho_control"], v["control_se_mueve_igual"] = round(rho, 2), bool(abs(rho) >= RHO_IGUAL)
    desv = []
    for j in range(c.shape[1]):
        dj = c[:, j] - np.nanmedian(np.delete(c, j, 1), 1)
        dj = dj[np.isfinite(dj)]
        if len(dj):
            desv.append(np.abs(dj - np.median(dj)))
    ruido = float(np.percentile(np.concatenate(desv), 95))
    v.update(ruido=round(ruido, 2), senal_mediana=round(float(np.median(senal)), 2), senal_min=round(float(senal.min()), 2),
             senal_max=round(float(senal.max()), 2))
    v["se_veria_apagarse"] = bool(np.median(senal) > ruido)
    v["se_vio_encenderse"] = bool(senal.max() - np.median(senal) > 3 * ruido)
    v["sirve"] = "si" if not v["control_se_mueve_igual"] and (v["se_veria_apagarse"] or v["se_vio_encenderse"]) else "no"
    return v


def reservas(serie):
    """Juicios que el criterio da pero que no se afirman, con su motivo.

    POR QUÉ: las noches de Villarrica que hay se eligieron en S232 por tener calor o por estar frías según MIROVA. En el último
    año son sólo frías y son justo el mínimo de tomas: quitar una cambia el resultado. Se levanta al bajar las que faltan."""
    anio = (dt.date.fromisoformat(serie["hasta"]) - dt.timedelta(days=364)).isoformat()
    if serie["area"]["id"] == "villarrica_crater" and any(d >= anio for d in serie["noches_sin_bajar"]):
        return {"12_meses": {"noche": "las noches leídas se eligieron por estar frías y faltan las demás"}}
    return {}


def lectura(serie, periodo, momento):
    """Lo que se le dice a quien mira: el veredicto, salvo que tenga una reserva."""
    if serie.get("reservas", {}).get(periodo, {}).get(momento):
        return "no_se_puede_decir"
    return serie["veredicto"][periodo][momento]["sirve"]


def juzgar(tomas, desde, hasta):
    """Los dos juicios de la serie: el último año (hasta un año antes de `hasta`) y todo desde `desde`, de día y de noche."""
    anio = (dt.date.fromisoformat(hasta) - dt.timedelta(days=364)).isoformat()
    return {p: {d: veredicto([t for t in tomas if t["dia"] == (d == "dia") and t["fecha_utc"] >= x]) for d in ("dia", "noche")}
            for p, x in (("12_meses", anio), ("toda", desde))}


def texto_serie(serie):
    """JSON de la serie, una toma por línea para que los cambios se puedan leer. Un NaN falla aquí, antes de escribir."""
    return json.dumps(serie, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace('{"id":"L', '\n{"id":"L')
