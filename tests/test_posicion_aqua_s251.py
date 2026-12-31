# -*- coding: utf-8 -*-
"""S251: la posición rápida de Aqua reconstruida desde los focos de incendio (scripts/posicion_aqua.py).

POR QUÉ. MIROVA midió la historia de Aqua con la versión rápida de NASA, que ubica al satélite con la órbita de a bordo; la que
queda archivada usa la órbita recalculada. La imagen es la misma, corrida entera a lo largo de la trayectoria, desde unos metros
hasta varios kilómetros, y eso cambia cuánto calor cae en cada celda. INPE guarda los focos de incendio de la versión rápida y
NASA los de la definitiva: la resta foco a foco es el corrimiento.

Lo que no puede pasar: inventar un corrimiento con pocos focos, o corregir sin decirlo en el record."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import pipeline.profile as PERFIL  # noqa: E402
import pipeline.reglas_mirova as RG  # noqa: E402
import pipeline.store as store  # noqa: E402
import scripts.posicion_aqua as P  # noqa: E402
import scripts.rehacer_desde_recortes as R  # noqa: E402

DATOS = REPO / "tests" / "datos_s251_aqua"
G = "MYD021KM.A2024001.0555.recorte.hdf"
T0 = np.datetime64("2024-01-01T05:55")


def focos(la, lo, frp, t=T0):
    n = len(la)
    return P.Focos(np.full(n, t, "datetime64[s]"), np.asarray(la, float), np.asarray(lo, float), np.asarray(frp, float))


def pasada_simulada(n=12, avance=1174.0, barrido=4.0, semilla=1, ruido=0.0, sube=False):
    """Focos definitivos al azar en Sudamérica y los mismos corridos como si la órbita rápida fuera adelantada (de noche)."""
    a = np.random.default_rng(semilla)
    la, lo, frp = a.uniform(-30, 5, n), a.uniform(-70, -55, n), np.round(np.linspace(5, 90, n), 1)
    e, s = P.ejes_trayectoria(la, sube=sube)
    m = np.stack([avance + a.normal(0, ruido, n), barrido + a.normal(0, ruido, n)])
    de, dn = m[0] * e[0] + m[1] * s[0], m[0] * e[1] + m[1] * s[1]
    return focos(la + dn / P.M_POR_GRADO, lo + de / P.M_POR_GRADO / np.cos(np.radians(la)), frp), focos(la, lo, frp)


# ----------------------------------------------------------------------------------------------------------- el corrimiento
@pytest.mark.parametrize("avance", (-42.0, 247.0, 1174.0, -11600.0))
def test_recupera_el_corrimiento_aunque_pase_de_un_pixel(avance):
    c = P.corrimiento(T0, *pasada_simulada(avance=avance, n=40))
    # con 11 km el rumbo cambia un poco entre los dos puntos
    assert c["trayectoria_m"] == pytest.approx(avance, abs=0.5) and c["barrido_m"] == pytest.approx(4.0, abs=2.0) and c["focos"] == 40


def test_de_dia_el_satelite_va_hacia_el_norte():
    t = np.datetime64("2024-01-01T19:30")
    r, d = (f._replace(t=np.full(len(f.t), t)) for f in pasada_simulada(avance=207.0, sube=True))
    assert P.corrimiento(t, r, d)["trayectoria_m"] == pytest.approx(207.0, abs=0.5)
    assert np.median(r.lat - d.lat) > 0                    # adelantada, de día, es más al norte


def test_la_potencia_parecida_no_basta_y_el_minuto_cuenta():
    rap, dfn = pasada_simulada(n=5)
    casi = P.Focos(*(np.r_[x, y] for x, y in zip(dfn, focos(dfn.lat + .003, dfn.lon, dfn.frp + .1))))
    otro = P.Focos(*(np.r_[x, y] for x, y in zip(dfn, focos(dfn.lat + .003, dfn.lon, dfn.frp, T0 + np.timedelta64(6, "m")))))
    assert P.corrimiento(T0, rap, casi)["focos"] == P.corrimiento(T0, rap, otro)["focos"] == 5


def test_un_foco_vecino_de_otra_potencia_no_engana():
    """La falla de la primera versión: con más de un kilómetro de corrimiento, el definitivo más cercano es OTRO píxel."""
    rap, dfn = pasada_simulada(avance=1174.0)
    e, _ = P.ejes_trayectoria(dfn.lat, sube=False)
    vec = focos(np.r_[dfn.lat, dfn.lat + 1050 * e[1] / P.M_POR_GRADO],
                np.r_[dfn.lon, dfn.lon + 1050 * e[0] / P.M_POR_GRADO / np.cos(np.radians(dfn.lat))], np.r_[dfn.frp, dfn.frp + .7])
    assert P.corrimiento(T0, rap, vec)["trayectoria_m"] == pytest.approx(1174.0, abs=0.5)


def test_pareja_ambigua_se_descarta():
    rap, dfn = pasada_simulada(n=4)
    doble = focos(np.r_[dfn.lat, dfn.lat[0] + .004], np.r_[dfn.lon, dfn.lon[0]], np.r_[dfn.frp, dfn.frp[0]])
    assert P.corrimiento(T0, rap, doble)["focos"] == 3


def test_un_definitivo_no_sirve_a_dos_rapidos():
    rap, dfn = pasada_simulada(n=4)
    r2 = focos(np.r_[rap.lat, rap.lat[0] + .003], np.r_[rap.lon, rap.lon[0]], np.r_[rap.frp, rap.frp[0]])
    assert P.corrimiento(T0, r2, dfn)["focos"] == 3


def test_con_dos_focos_no_hay_corrimiento_y_lo_dice():
    c = P.corrimiento(T0, *pasada_simulada(n=2))
    assert "trayectoria_m" not in c and c["focos"] == 2 and "2 focos" in c["motivo"]


def test_focos_que_no_concuerdan_no_dan_corrimiento():
    c = P.corrimiento(T0, *pasada_simulada(n=30, avance=300.0, ruido=60.0))
    assert "trayectoria_m" not in c and "dispers" in c["motivo"]


def test_la_pasada_de_al_lado_no_aporta():
    """La siguiente órbita cruza Sudamérica unos 99 minutos después, con otro corrimiento."""
    rap, dfn = pasada_simulada()
    for m in (99, -99, 20):
        assert P.corrimiento(T0 + np.timedelta64(m, "m"), rap, dfn)["focos"] == 0


def test_el_barrido_de_pocos_focos_ruidosos_pesa_poco():
    """En cordillera el sentido del barrido trae el error del relieve de cada foco. El de la órbita es de pocos metros."""
    rap, dfn = pasada_simulada(n=4, avance=300, barrido=60.0)
    a = np.random.default_rng(3)
    _, s = P.ejes_trayectoria(dfn.lat, sube=False)
    x = np.array([-90.0, -30.0, 30.0, 90.0])
    rap = focos(rap.lat + x * s[1] / P.M_POR_GRADO, rap.lon + x * s[0] / P.M_POR_GRADO / np.cos(np.radians(dfn.lat)), rap.frp)
    assert abs(P.corrimiento(T0, rap, dfn)["barrido_m"]) < 5


# ------------------------------------------------------------------------------------------------------ la posición corregida
def test_reproduce_la_posicion_rapida_real_y_el_relieve_hace_falta():
    """Tupungatito, 21-dic-2026: la única verdad directa, la misma imagen en las dos versiones."""
    z = np.load(DATOS / "par_tupungatito.npz")
    d = {k: z[k] for k in z.files}

    def error(la, lo):
        c = np.cos(np.radians(d["lat"]))
        return float(np.percentile(np.hypot(la - d["lat_rapida"], (lo - d["lon_rapida"]) * c) * P.M_POR_GRADO, 95))
    c = {"trayectoria_m": 246.6, "barrido_m": 6.1}
    con, sin = error(*P.mover(d, "Tupungatito", c)), error(*P.mover(d, "Tupungatito", c, relieve=False))
    assert con < 10 and sin > 2 * con
    assert error(d["lat"], d["lon"]) > 200


def test_corrimiento_cero_no_mueve_nada():
    z = np.load(DATOS / "par_tupungatito.npz")
    d = {k: z[k] for k in z.files}
    la, lo = P.mover(d, "Tupungatito", {"trayectoria_m": 0.0, "barrido_m": 0.0})
    assert np.array_equal(la, d["lat"]) and np.array_equal(lo, d["lon"])


def test_un_volcan_sin_relieve_guardado_es_un_error_no_un_silencio():
    z = np.load(DATOS / "par_tupungatito.npz")
    with pytest.raises(KeyError):
        P.mover({k: z[k] for k in z.files}, "Osorno", {"trayectoria_m": 10.0, "barrido_m": 0.0})


# --------------------------------------------------------------------------------------------------------- rehacer la historia
@pytest.fixture
def posicion():
    return P.PosicionAqua(DATOS / "rapida.csv.gz", DATOS / "definitiva.csv.gz")


@pytest.fixture
def trozo(tmp_path):
    orig = tmp_path / "corrida" / "compartido-1-2024-01-01_2024-01-01-intento-1"
    orig.mkdir(parents=True)
    (orig / "resumen.json").write_text(json.dumps({"perfil": "_s172_retro_s250", "terminado": True, "volcanes": {
        "Villarrica": {"2024-01-01": {"estado": "completo", "motivos": []}}}}), encoding="utf-8")
    (orig / "Villarrica.json").write_text(json.dumps({"volcano": "Villarrica", "records": [
        {"datetime_utc": "2024-01-01 05:55", "sensor": "MODIS_AQUA", "granule": G}]}), encoding="utf-8")
    return orig


def correr(trozo, tmp_path, monkeypatch, **k):
    monkeypatch.setenv("VRP_PROFILE", "_s172_retro_s250")
    for n, v in vars(RG.de_thresholds(PERFIL._load_profile()["thresholds"])).items():
        monkeypatch.setattr(PERFIL, n, v)
    monkeypatch.setattr(PERFIL, "PROFILE_NAME", "_s172_retro_s250")
    monkeypatch.setattr(store, "PROFILE_NAME", "_s172_retro_s250")
    s = tmp_path / k.pop("en", "salida")
    codigo = R.rehacer("_s172_retro_s250", DATOS / "recortes", trozo, s, **k)
    d = s / trozo.name
    r, = json.loads((d / "Villarrica.json").read_text(encoding="utf-8"))["records"]
    return codigo, r, json.loads((d / "resumen.json").read_text(encoding="utf-8"))


FOCOS = (DATOS / "rapida.csv.gz", DATOS / "definitiva.csv.gz")


def test_villarrica_da_la_cifra_de_mirova_y_el_record_dice_de_donde_sale(trozo, tmp_path, monkeypatch):
    """MIROVA publicó 61,156 MW. Con la definitiva salen 64,1."""
    codigo, r, res = correr(trozo, tmp_path, monkeypatch, focos_aqua=FOCOS)
    assert codigo == 0 and r["vrp_mw"] == pytest.approx(61.156, abs=0.05)
    m = r["diag_codigo_mirova"]["posicion_aqua"]
    assert m["origen"] == "rapida_reconstruida" and m["focos"] >= 10 and m["trayectoria_m"] == pytest.approx(90, abs=2)
    assert set(m) == {"origen", "focos", "trayectoria_m", "barrido_m", "dispersion_m"}
    x = res["desde_recortes"]["posicion_aqua"]
    assert x["pasadas"] == {"rapida_reconstruida": 1} and all(len(h) == 64 for h in x["sha256"].values())


def test_apagado_no_cambia_nada_ni_agrega_claves(trozo, tmp_path, monkeypatch):
    codigo, r, res = correr(trozo, tmp_path, monkeypatch)
    assert codigo == 0 and r["vrp_mw"] == pytest.approx(64.10, abs=0.05)
    assert "posicion_aqua" not in r["diag_codigo_mirova"] and "posicion_aqua" not in res["desde_recortes"]


def test_sin_focos_queda_la_definitiva_y_lo_dice(trozo, tmp_path, monkeypatch):
    import gzip
    vacio = tmp_path / "vacio.csv.gz"
    with gzip.open(FOCOS[1], "rt") as f, gzip.open(vacio, "wt") as g:
        g.write(f.readline())
    _, base, _ = correr(trozo, tmp_path, monkeypatch, en="base")
    codigo, r, res = correr(trozo, tmp_path, monkeypatch, focos_aqua=(FOCOS[0], vacio))
    m = r["diag_codigo_mirova"].pop("posicion_aqua")
    assert codigo == 0 and m["origen"] == "definitiva" and "0 focos" in m["motivo"] and "no trae" in m["motivo"]
    assert res["desde_recortes"]["posicion_aqua"]["pasadas"] == {"definitiva": 1}
    sin_hora = lambda x: {k: v for k, v in x.items() if not k.endswith("processed_utc")}  # noqa: E731
    assert sin_hora(r) == sin_hora(base)


@pytest.mark.parametrize("granulo", ("MOD021KM.A2024001.0555.061.x.hdf", "VJ102MOD.A2024001.0555.021.x.nc"))
def test_los_otros_satelites_no_se_tocan(posicion, granulo):
    d = {"lat": np.zeros((2, 2)), "lon": np.zeros((2, 2))}
    assert posicion.corregir("Villarrica", granulo, d) == (d["lat"], d["lon"], None)


def test_un_granulo_que_ya_es_rapido_no_se_corre_dos_veces(posicion):
    d = {"lat": np.zeros((2, 2)), "lon": np.zeros((2, 2))}
    la, lo, m = posicion.corregir("Villarrica", "MYD021KM.A2024001.0555.061.2024001095259.NRT.hdf", d)
    assert la is d["lat"] and m == {"origen": "rapida"}


def test_sobre_lo_comprobado_el_record_dice_aproximada(posicion, monkeypatch):
    z = np.load(DATOS / "par_tupungatito.npz")
    d = {k: z[k] for k in z.files}
    for m, origen in ((1174.0, "rapida_reconstruida"), (-1174.0, "rapida_reconstruida"), (-3000.0, "rapida_aproximada"), (14368.0, "rapida_aproximada")):
        monkeypatch.setattr(P, "corrimiento", lambda *a: {"focos": 9, "trayectoria_m": m, "barrido_m": 0.0, "dispersion_m": 2.0})
        assert posicion.corregir("Tupungatito", G, d)[2]["origen"] == origen


def test_la_marca_de_aqua_no_pasa_a_la_pasada_siguiente(posicion):
    class Art:
        def leer(self, volcan, granulo):
            with np.load(next((DATOS / "recortes" / "Villarrica").glob("*.npz"))) as z:
                return {k: z[k] for k in z.files}
    b, terra = R.Borde(Art(), "Villarrica", {}, posicion), G.replace("MYD", "MOD")
    b._geo = {"a": G, "t": terra}
    b.posicion("a")
    assert b._marca["origen"] == "rapida_reconstruida"
    b.posicion("t")
    assert b._marca is None and set(b.posiciones) == {G}


def test_un_archivo_rapido_no_sirve_de_definitivo(tmp_path):
    a = tmp_path / "f.csv"
    a.write_text("latitude,longitude,acq_date,acq_time,satellite,version,frp\n-1,-60,2026-12-01,0600,A,6.1NRT,5\n", encoding="utf-8")
    with pytest.raises(ValueError, match="rápida"):
        P.leer_focos(a)


def test_lee_las_tres_tablas_y_solo_aqua(tmp_path):
    a = tmp_path / "myd14.csv"
    a.write_text("granulo,hora_utc,lat,lon,frp_mw\nMYD14.A2026307.0800.061.2.hdf,2026-11-03T08:02:11,-10.12345,-60.5,12.34\n", encoding="utf-8")
    f = P.leer_focos(a)
    assert f.t[0] == np.datetime64("2026-11-03T08:02:11") and f.frp[0] == 12.34
    b = tmp_path / "inpe.csv"
    b.write_text("lat,lon,data_hora_gmt,satelite,frp\n-1,-60,2024-01-01 05:55:00,AQUA_M-M,5\n-1,-60,2024-01-01 05:55:00,TERRA_M-M,5\n", encoding="utf-8")
    assert len(P.leer_focos(b).t) == 1
    c = tmp_path / "otra.csv"
    c.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        P.leer_focos(c)
