# -*- coding: utf-8 -*-
"""S249: el reproceso de la historia baja cada imagen de NASA una sola vez y la usa en todos los volcanes que cubre.

POR QUÉ. Una pasada de satélite ve varios volcanes a la vez, pero el reproceso trabajaba de a un volcán y bajaba de nuevo la
misma imagen para cada uno. Compartirla ahorra bajadas; lo que no puede hacer es cambiar una medida ni esconder una falla:
con una imagen compartida, un solo archivo malo toca a muchos volcanes a la vez.

CÓMO SE PRUEBA. NASA es simulada en el borde (earthaccess): catálogo con huellas, archivos VIIRS 750 sintéticos que leen los
procesadores de verdad. La referencia es el propio scripts/run_pipeline.py corrido volcán por volcán sobre el mismo catálogo.
"""
import json
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
h5py = pytest.importorskip("h5py")

from pipeline import fetch, mirova_v750_codigo as MV, store  # noqa: E402
from scripts import reproc_compartido as RC, run_pipeline as rp  # noqa: E402

SF, AO = 0.0005, 0.0                        # escala ilustrativa del L1B sintético, no la de NASA
POS = {v["name"]: (v["lat"], v["lon"]) for v in rp.load_volcanoes()}
SUR = (-39.05, -71.83)                      # entre Villarrica y Llaima: una imagen centrada aquí cubre los dos
VOLCANES = ["Villarrica", "Llaima", "Lascar"]
HORA = ("processed_utc", "first_processed_utc")      # lo único que puede cambiar
D1, D2 = "2026-09-20", "2026-09-21"


class Granulo(dict):
    def __init__(self, nombre, ini):
        fin = ini + timedelta(minutes=6)
        super().__init__(umm={"GranuleUR": nombre, "TemporalExtent": {"RangeDateTime": {
            "BeginningDateTime": f"{ini:%Y-%m-%dT%H:%M:%S}.000Z", "EndingDateTime": f"{fin:%Y-%m-%dT%H:%M:%S}.000Z"}}})
        self.nombre, self.ini, self.fin = nombre, ini, fin

    def data_links(self, *a, **k):
        return [f"https://ladsweb.modaps.eosdis.nasa.gov/{self.nombre}"]


def _escribir(ruta, centro, semilla, geo):
    """Imagen VIIRS 750 de unos 170 x 100 km con un foco sobre cada volcán que cae dentro."""
    paso, nf, nc = 0.75, 241, 141
    rng = np.random.default_rng(semilla)
    fil, col = np.indices((nf, nc))
    lat = centro[0] + ((nf // 2 - fil) * paso + rng.normal(0, 0.04, (nf, nc))) / 111.32
    lon = centro[1] + ((col - nc // 2) * paso + rng.normal(0, 0.04, (nf, nc))) / (111.32 * math.cos(math.radians(centro[0])))
    with h5py.File(ruta, "w") as f:
        if geo:
            g = f.create_group("geolocation_data")
            g["latitude"], g["longitude"] = lat, lon
            for k, v in (("sensor_zenith", 20.0), ("solar_zenith", 120.0), ("sensor_azimuth", -100.0), ("solar_azimuth", 50.0)):
                g[k] = np.full((nf, nc), v)
            return
        t13 = 268.0 + rng.normal(0, 0.4, (nf, nc))
        t15 = t13 - 3.0
        for n, (la, lo) in POS.items():
            d = np.hypot((lat - la) * 111.32, (lon - lo) * 86.0)
            if d.min() < 1.0:
                t13[np.unravel_index(d.argmin(), d.shape)] = 340.0
        obs = f.create_group("observation_data")
        for b, t, lam in (("M13", t13, MV.LAMBDA_M13), ("M15", t15, MV.LAMBDA_M15)):
            ds = obs.create_dataset(b, data=np.clip(np.round(MV.temperatura_a_radiancia(t, lam) / SF), 0, 65527).astype(np.uint16))
            ds.attrs["scale_factor"], ds.attrs["add_offset"] = np.array([SF]), np.array([AO])
            obs.create_dataset(f"{b}_quality_flags", data=np.zeros((nf, nc), np.uint16))


class Nasa:
    """earthaccess simulado: catálogo por huella y fecha, y descarga que cuenta cada archivo entregado."""
    __store__ = None

    def __init__(self):
        self.catalogo, self.centros = [], {}
        self.entregas, self.intentos = [], []
        self.caidas, self.danadas, self.rechaza, self.busqueda_caida = set(), set(), False, None
        self.estado_http, self.cortes = None, 0        # código con que rechaza toda bajada; búsquedas VNP02MOD que no conectan

    def imagen(self, corto, ini, centro):
        t = datetime.strptime(ini, "%Y-%m-%d %H:%M")
        for c in (corto, corto.replace("02", "03")):
            n = f"{c}.A{t:%Y%j}.{t:%H%M}.002.{t:%Y%j}235959.nc"
            self.catalogo.append((c, Granulo(n, t), centro))
            self.centros[n] = (centro, len(self.centros) // 2)

    def login(self, **k):
        return self

    def search_data(self, short_name, version, temporal, count, bounding_box=(-180, -90, 180, 90)):
        o, s, e, n = bounding_box
        if self.busqueda_caida and s <= POS[self.busqueda_caida][0] <= n:
            raise RuntimeError("HTTP 500 del catálogo")
        if short_name == "VNP02MOD" and self.cortes:
            self.cortes -= 1
            raise requests.exceptions.ConnectionError("el catálogo no responde")
        lo = datetime.strptime(temporal[0][:10], "%Y-%m-%d")
        hi = datetime.strptime(temporal[1][:10], "%Y-%m-%d") + timedelta(hours=23, minutes=59, seconds=59)
        return [g for c, g, (la, lx) in self.catalogo if c == short_name and g.ini <= hi and g.fin >= lo
                and s <= la + .8 and n >= la - .8 and o <= lx + .6 and e >= lx - .6]

    def download(self, granulos, local_path):
        rutas = []
        for g in granulos:
            self.intentos.append(g.nombre)
            if self.rechaza:
                raise fetch.EarthdataCredentialError("EARTHDATA_CREDENTIAL_INVALID")
            if self.estado_http:
                raise RuntimeError(f"Download failed for https://x/{g.nombre}. Status code: {self.estado_http}")
            if g.nombre in self.caidas:
                raise RuntimeError("Download failed: respuesta cortada")
            p = Path(local_path) / g.nombre
            if not p.exists():
                Path(local_path).mkdir(parents=True, exist_ok=True)
                centro, semilla = self.centros[g.nombre]
                if g.nombre in self.danadas:
                    p.write_bytes(b"archivo cortado")
                else:
                    _escribir(p, centro, semilla, geo="03" in g.nombre[:6])
                self.entregas.append(g.nombre)
            rutas.append(p)
        return rutas


@pytest.fixture()
def nasa(monkeypatch, tmp_path):
    import time
    n = Nasa()
    n.imagen("VNP02MOD", f"{D1} 05:30", SUR)
    n.imagen("VJ102MOD", f"{D1} 06:12", SUR)
    n.imagen("VNP02MOD", f"{D2} 05:12", SUR)
    n.imagen("VNP02MOD", f"{D1} 05:24", POS["Lascar"])
    n.imagen("VNP02MOD", f"{D2} 05:06", POS["Lascar"])
    monkeypatch.setattr(time, "sleep", lambda s: None)
    monkeypatch.setattr(fetch, "earthaccess", n)
    monkeypatch.setattr(fetch, "auth", lambda: None)
    monkeypatch.setattr(rp, "TMP_DIR", tmp_path / "tmp")
    monkeypatch.setattr(store, "DATA_DIR", tmp_path / "compartido")
    monkeypatch.delenv("VRP_CONSERVAR_GRANULOS", raising=False)
    fetch.limpiar_fallas()
    fetch.configurar_archivos_vistos(None)
    n.tmp = tmp_path
    yield n
    fetch.limpiar_fallas()
    fetch.reiniciar_ventana()


def _dias(*ds):
    return [datetime.strptime(d, "%Y-%m-%d") for d in ds]


def _compartido(nasa, dias=(D1, D2), volcanes=VOLCANES, **k):
    codigo = RC.correr(volcanes, _dias(*dias), nasa.tmp / "resumen.json", nasa.tmp / "cob", **k)
    return codigo, json.loads((nasa.tmp / "resumen.json").read_text(encoding="utf-8"))


def _estados(res):
    return {v: {d: x["estado"] for d, x in ds.items()} for v, ds in res["volcanes"].items()}


def _records(carpeta, volcan):
    p = Path(carpeta) / f"{volcan}.json"
    return json.loads(p.read_text(encoding="utf-8"))["records"] if p.exists() else []


def _por_volcan(nasa, monkeypatch, volcan):
    """El reproceso de hoy: run_pipeline.py --overwrite --estricto-cobertura para un volcán."""
    carpeta = nasa.tmp / "uno"
    monkeypatch.setattr(store, "DATA_DIR", carpeta)
    monkeypatch.setattr(sys, "argv", ["run_pipeline.py", "--volcano", volcan, "--start", D1, "--end", D2, "--overwrite",
                                      "--estricto-cobertura", "--cobertura-json", str(nasa.tmp / "uno_cob" / f"{volcan}.json")])
    with pytest.raises(SystemExit) as e:
        rp.main()
    return e.value.code


# ── lo que tiene que ser igual ────────────────────────────────────────────────────────────────────────────────────
def test_mismos_records_y_misma_cobertura_que_volcan_por_volcan(nasa, monkeypatch):
    codigo, res = _compartido(nasa)
    assert codigo == 0, res
    entregas = list(nasa.entregas)
    nasa.entregas.clear()
    for v in VOLCANES:
        assert _por_volcan(nasa, monkeypatch, v) == 0
        a, b = _records(nasa.tmp / "compartido", v), _records(nasa.tmp / "uno", v)
        assert a and any(r["vrp_mw"] > 0 for r in a), "control: la escena sintética tiene que alertar"
        assert len(a) == len(b)
        for x, y in zip(a, b):
            assert {k: (x.get(k), y.get(k)) for k in x.keys() | y.keys() if x.get(k) != y.get(k) and k not in HORA} == {}
        ca, cb = (json.loads(p.read_text(encoding="utf-8")) for p in (nasa.tmp / "cob" / f"cobertura_{v}.json",
                                                                     nasa.tmp / "uno_cob" / f"{v}.json"))
        for c in (ca, cb):
            c.pop("generado_utc")
            [x.pop("utc") for x in c["busquedas"]]
        assert ca == cb
    assert len(entregas) == 10 and len(nasa.entregas) == 16       # 5 imágenes con su posición; antes, 3 de ellas dos veces


def test_cada_imagen_se_baja_una_vez_y_no_queda_ninguna_en_disco(nasa):
    _, res = _compartido(nasa)
    assert len(nasa.entregas) == len(set(nasa.entregas)) == 10
    assert res["imagenes"] == {"bajadas": 10, "usos": 16, "repetidas": [], "max_mb": res["imagenes"]["max_mb"]}
    assert not [p for p in (nasa.tmp / "tmp").rglob("*") if p.is_file()]


def test_la_radiancia_se_borra_al_terminar_el_ultimo_volcan_que_la_usa(nasa, monkeypatch):
    """El disco del runner no aguanta un día entero de todo Chile: no se espera al fin del día."""
    visto = {}
    real = rp.process_date

    def espia(v, d, **k):
        visto[v["name"]] = {p.name[:8] for p in (nasa.tmp / "tmp").rglob("*02MOD*")}
        return real(v, d, **k)
    monkeypatch.setattr(rp, "process_date", espia)
    _compartido(nasa, dias=(D1,))
    assert list(visto) == ["Lascar", "Llaima", "Villarrica"]                  # de norte a sur
    assert visto["Llaima"] == set() and visto["Villarrica"] == {"VNP02MOD", "VJ102MOD"}


def test_la_posicion_del_archivo_vecino_tambien_se_comparte(nasa):
    """scripts/geo_vecina.py baja el archivo anterior y el siguiente cuando el volcán quedó en la juntura."""
    from scripts import geo_vecina
    nasa.imagen("VNP02MOD", f"{D1} 05:36", SUR)
    with RC.Compartidas(fetch, nasa.tmp / "comun").puestas():
        for v in ("a", "b"):
            assert len(geo_vecina.bajar("VIIRS_SNPP_750", f"{D1} 05:30", nasa.tmp / v)) == 2
    assert len(nasa.entregas) == 2 and fetch.earthaccess is nasa


# ── lo que no puede quedar verde ──────────────────────────────────────────────────────────────────────────────────
def test_una_busqueda_caida_marca_sus_dias_y_deja_bien_a_los_demas(nasa):
    nasa.busqueda_caida = "Llaima"
    codigo, res = _compartido(nasa)
    assert codigo == 3
    assert _estados(res) == {"Lascar": {D1: "completo", D2: "completo"}, "Villarrica": {D1: "completo", D2: "completo"},
                             "Llaima": {D1: "incompleto", D2: "incompleto"}}
    assert "busqueda" in " ".join(res["volcanes"]["Llaima"][D1]["motivos"])


def test_la_ventana_de_busqueda_se_apaga_solo_para_el_volcan_que_fallo(nasa):
    """Apagada para todos, cada volcán pasaría a consultar el catálogo día por día por la mala racha de uno."""
    e = RC.EstadoPorVolcan(fetch)
    visto = {}
    for v in ("a", "b", "c", "a", "d", "e"):
        with e.de(v):
            visto.setdefault(v, []).append(fetch._VENTANA_APAGADA)
            fetch._VENTANA_APAGADA = fetch._VENTANA_APAGADA or v in "acd"
    assert visto == {"a": [False, True], "b": [False], "c": [False], "d": [False], "e": [True]}   # al tercero, para todos


def test_una_imagen_que_no_baja_toca_solo_su_dia_y_no_se_reintenta_por_cada_volcan(nasa):
    mala = next(g.nombre for c, g, _ in nasa.catalogo if c == "VNP02MOD")
    nasa.caidas.add(mala)
    codigo, res = _compartido(nasa)
    assert codigo == 3
    assert _estados(res) == {"Lascar": {D1: "completo", D2: "completo"}, "Villarrica": {D1: "incompleto", D2: "completo"},
                             "Llaima": {D1: "incompleto", D2: "completo"}}
    assert nasa.intentos.count(mala) == 4                                      # los 4 intentos de fetch, una sola vez
    for v in ("Villarrica", "Llaima"):                                         # la otra pasada del día sí se midió
        assert {r["sensor"] for r in _records(nasa.tmp / "compartido", v) if r["datetime_utc"][:10] == D1} == {"VIIRS_NOAA20_750"}
        assert any("05:30" in m for m in res["volcanes"][v][D1]["motivos"])


def test_una_imagen_danada_queda_dicha_en_cada_volcan_que_cubre(nasa):
    nasa.danadas.add(next(g.nombre for c, g, _ in nasa.catalogo if c == "VNP02MOD"))
    codigo, res = _compartido(nasa)
    assert codigo == 3
    e = _estados(res)
    assert (e["Villarrica"][D1], e["Llaima"][D1]) == ("incompleto",) * 2
    assert (e["Villarrica"][D2], e["Llaima"][D2], e["Lascar"][D1]) == ("completo",) * 3
    assert "error_procesamiento" in " ".join(res["volcanes"]["Llaima"][D1]["motivos"])


def test_un_error_en_un_volcan_no_corta_a_los_otros(nasa, monkeypatch):
    real = rp.process_date

    def falla(v, d, **k):
        if v["name"] == "Llaima" and d == _dias(D1)[0]:
            raise OSError("disco")
        return real(v, d, **k)
    monkeypatch.setattr(rp, "process_date", falla)
    codigo, res = _compartido(nasa)
    assert codigo == 1
    e = _estados(res)
    assert e["Llaima"] == {D1: "incompleto", D2: "completo"} and e["Villarrica"] == {D1: "completo", D2: "completo"}
    assert "OSError" in res["volcanes"]["Llaima"][D1]["motivos"][0]


def test_permiso_rechazado_corta_y_deja_escrito_lo_que_no_se_miro(nasa):
    nasa.rechaza = True
    codigo, res = _compartido(nasa)
    assert codigo == 1 and res["terminado"] is False
    e = _estados(res)
    assert e["Lascar"] == {D1: "incompleto", D2: "sin_intentar"}
    assert e["Villarrica"] == {D1: "sin_intentar", D2: "sin_intentar"}


def test_un_dia_sin_ningun_record_no_es_completo(nasa):
    """Todo satélite pasa cada noche: un día sin una sola pasada es un catálogo vacío, no un volcán tranquilo."""
    nasa.catalogo = [x for x in nasa.catalogo if not (x[1].ini.day == 21 and x[2] == SUR)]
    codigo, res = _compartido(nasa)
    assert codigo == 3 and _estados(res)["Llaima"] == {D1: "completo", D2: "incompleto"}


def test_se_detiene_solo_antes_de_que_lo_corte_el_reloj(nasa, monkeypatch):
    reloj = iter([0, 0, 60, 120] + [99999] * 50)
    monkeypatch.setattr(RC, "_reloj", lambda: next(reloj))
    codigo, res = _compartido(nasa, minutos_max=10)
    assert codigo == 3 and res["terminado"] is False
    e = _estados(res)
    assert set(e["Villarrica"].values()) == {"sin_intentar"} or e["Villarrica"][D2] == "sin_intentar"
    assert e["Lascar"][D1] == "completo"


def _llaima_sin_via(monkeypatch):
    real = store.append_record

    def sin_marca(v, r, **k):
        if v == "Llaima":
            r = {**r, "via_codigo_mirova": "sin_grilla"}
        return real(v, r, **k)
    monkeypatch.setattr(store, "append_record", sin_marca)


def test_en_cualquier_punto_en_que_muera_no_hay_un_dia_completo_sin_comprobar(nasa, monkeypatch):
    """Si el runner corta el trabajo, lo último escrito en disco es lo que se sube. Se mira cada versión de resumen.json,
    no sólo la final: ninguna puede dar por completo un día medido con el detector antiguo."""
    _llaima_sin_via(monkeypatch)
    versiones, reemplazar = [], RC.os.replace

    def espia(a, b):
        reemplazar(a, b)
        if Path(b).name == "resumen.json":
            versiones.append(json.loads(Path(b).read_text(encoding="utf-8")))
    monkeypatch.setattr(RC.os, "replace", espia)
    _compartido(nasa)
    assert len(versiones) >= 7                                             # al partir y tras cada volcán y día
    assert all("completo" not in _estados(r)["Llaima"].values() for r in versiones)
    assert _estados(versiones[-2])["Villarrica"][D2] == "completo"          # control: lo bueno sí se rescata


def test_disco_lleno_al_escribir_el_resumen_conserva_el_anterior(nasa, monkeypatch):
    real, n = Path.write_text, [0]

    def lleno(p, *a, **k):
        if p.name.startswith("resumen.json"):
            n[0] += 1
            if n[0] == 3:
                p.write_bytes(b"")
                raise OSError(28, "No space left on device")
        return real(p, *a, **k)
    monkeypatch.setattr(Path, "write_text", lleno)
    with pytest.raises(OSError):
        _compartido(nasa)
    res = json.loads((nasa.tmp / "resumen.json").read_text(encoding="utf-8"))
    assert _estados(res)["Lascar"][D1] == "completo" and res["terminado"] is False


@pytest.mark.parametrize("cortes,estado", [(1, "completo"), (2, "incompleto")])
def test_una_busqueda_que_no_conecta_en_el_ensayo_se_vuelve_a_hacer_en_la_corrida(nasa, monkeypatch, cortes, estado):
    """La lista vacía de una búsqueda fallida no se guarda: servida en la corrida, sería «no pasó ningún satélite» sin
    falla anotada, o sea una noche sin mirar dada por completa. Si tampoco conecta en la corrida, el día queda incompleto."""
    monkeypatch.setenv("VRP_BUSQUEDA_VENTANA", "0")
    nasa.cortes = cortes
    _, res = _compartido(nasa, dias=(D1,), volcanes=["Villarrica", "Llaima"])
    for v in ("Villarrica", "Llaima"):
        assert res["volcanes"][v][D1]["estado"] == estado
        sensores = {r["sensor"] for r in _records(nasa.tmp / "compartido", v)}
        assert ("VIIRS_SNPP_750" in sensores) == (estado == "completo")


@pytest.mark.parametrize("http", [401, 403])
def test_el_ensayo_no_cuenta_como_bajada_buena(nasa, http):
    """fetch corta la corrida si NASA rechaza todo y nada bajó bien antes. El ensayo no baja nada: si contara, un permiso
    vencido pasaría por fallas sueltas y el trabajo seguiría golpeando a NASA con él."""
    nasa.estado_http = http
    codigo, res = _compartido(nasa)
    assert codigo == 1 and res["terminado"] is False
    assert _estados(res)["Villarrica"] == {D1: "sin_intentar", D2: "sin_intentar"}


def test_una_imagen_que_no_se_puede_borrar_no_bota_el_trabajo(nasa, monkeypatch):
    """Un lector que falló puede dejar tomado el archivo (HDF4 cortado en Windows). Borrar es sólo por disco."""
    real = Path.unlink

    def tomado(p, *a, **k):
        if "02MOD" in p.name:
            raise PermissionError(13, "archivo en uso")
        return real(p, *a, **k)
    monkeypatch.setattr(Path, "unlink", tomado)
    codigo, res = _compartido(nasa)
    assert codigo == 0 and res["terminado"] is True


def test_medir_el_disco_no_tapa_el_error_de_la_bajada(nasa):
    def download(granulos, local_path):
        Path(local_path).rmdir()                                           # la carpeta desaparece y además falla la bajada
        raise RuntimeError("el error de verdad")
    nasa.download = download
    with pytest.raises(RuntimeError, match="el error de verdad"):
        RC.Compartidas(fetch, nasa.tmp / "comun").download([nasa.catalogo[0][1]])


def test_sin_la_marca_de_la_via_el_volcan_entero_queda_incompleto(nasa, monkeypatch):
    _llaima_sin_via(monkeypatch)
    codigo, res = _compartido(nasa)
    assert codigo == 3 and set(_estados(res)["Llaima"].values()) == {"incompleto"}
    assert set(_estados(res)["Villarrica"].values()) == {"completo"}


# ── la orden de consola ───────────────────────────────────────────────────────────────────────────────────────────
def _main(*extra, perfil="_s172_retro_paquete"):
    return RC.main(["--profile", perfil, "--volcanes", "Lascar", "--tramos", f"{D1}:{D1}", "--resumen", "x.json",
                    "--cobertura-dir", "cob", *extra])


def test_rehusa_un_perfil_que_no_es_de_reproceso():
    with pytest.raises(SystemExit) as e:
        _main(perfil="mirova_equivalent")
    assert e.value.code == 2


def test_rehusa_un_volcan_que_no_existe(nasa):
    with pytest.raises(ValueError, match="Etna"):
        _compartido(nasa, volcanes=["Lascar", "Etna"])


def test_rehusa_escribir_sobre_un_archivo_que_ya_existe(nasa):
    (nasa.tmp / "compartido").mkdir()
    (nasa.tmp / "compartido" / "Lascar.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Lascar"):
        _compartido(nasa)
