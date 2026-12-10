"""Registro de escenas de la capa SWIR: `data/swir/<Volcan>/escenas.json` (S216, contrato swir-escenas-v1).

POR QUÉ. El workflow diario es incremental: sólo procesa escenas que no están registradas. Si la clave de una escena
cambia cuando el proveedor la reprocesa (USGS publica primero la versión RT de Landsat y días después la T1 o T2, con
otro identificador; ESA republica Sentinel-2 con otra baseline), el registro la contaría dos veces o nunca
reemplazaría la preliminar. Y si «sin dato» (escena que no se pudo procesar) se guarda como 0 píxeles, la página
mostraría un volcán frío donde no se miró (A7). Estas pruebas fijan esas reglas sin red ni rasterio.
"""
import json

import pytest

from swir import registro as R


def _esc(id_escena, fecha="2026-12-01T14:37:29Z", n=3, **extra):
    r = {
        "id_escena": id_escena,
        "plataforma": "Landsat-8" if id_escena.startswith("LC") else "Sentinel-2B",
        "sensor": "OLI" if id_escena.startswith("LC") else "MSI",
        "fuente": "usgs-m2m" if id_escena.startswith("LC") else "earth-search",
        "nivel": "L1TP" if id_escena.startswith("LC") else "L1C",
        "categoria": id_escena.rsplit("_", 1)[-1] if id_escena.startswith("LC") else None,
        "fecha_utc": fecha,
        "pixel_m": 30 if id_escena.startswith("LC") else 20,
        "caja": {"crs": "EPSG:32719", "semilado_km": 5, "centro_lat": -23.369, "centro_lon": -67.732},
        "calidad": {"pix_total": 100, "pix_validos": 100, "pix_saturados": 0, "frac_nube_caja": None,
                    "metodo_nube": None},
        "piso_a": None if n is None else {"metodo": "massimetti2020", "version": 1, "n_pix_paso1": n,
                                          "n_pix_alerta": n, "n_cumulos": 1 if n else 0, "pixeles": []},
        "piso_b": None,
        "error": None if n is not None else "sin bandas",
    }
    r.update(extra)
    return r


L8_RT = "LC08_L1TP_233076_20261201_20261202_02_RT"
L8_T1 = "LC08_L1TP_233076_20261201_20261215_02_T1"
S2_N0510 = "S2B_MSIL1C_20261201T143729_N0510_R096_T19KFS_20261201T162000"
S2_N0511 = "S2B_MSIL1C_20261201T143729_N0511_R096_T19KFS_20270301T101010"


def test_clave_de_escena_ignora_version_y_procesamiento():
    assert R.clave_escena(L8_RT) == R.clave_escena(L8_T1)
    assert R.clave_escena(S2_N0510) == R.clave_escena(S2_N0511)
    # Otra fecha, otro path/row u otro tile son otra escena
    assert R.clave_escena(L8_T1) != R.clave_escena("LC08_L1TP_233076_20261217_20261218_02_T1")
    assert R.clave_escena(L8_T1) != R.clave_escena("LC08_L1TP_232076_20261201_20261215_02_T1")
    # misma toma S2 leída desde otra tesela que también cubre la caja: es la misma escena (verificador de #1265, H4)
    assert R.clave_escena(S2_N0511) == R.clave_escena(S2_N0511.replace("T19KFS", "T19KGS"))
    assert R.clave_escena(S2_N0511) != R.clave_escena(S2_N0511.replace("S2B_", "S2A_"))
    assert R.clave_escena(L8_T1) != R.clave_escena(L8_T1.replace("LC08", "LC09"))


def test_filas_wrs_vecinas_de_la_misma_pasada_son_una_escena():
    # POR QUÉ: dos filas consecutivas (087 y 088) se solapan; si la caja cae en el solape, es la misma toma.
    a = "LC08_L1TP_232087_20261119_20261201_02_T1"
    b = "LC08_L1TP_232088_20261119_20261201_02_T1"
    assert R.clave_escena(a) == R.clave_escena(b)
    doc = R.vacio("Villarrica")
    ea = _esc(a, n=0)
    ea["calidad"]["pix_validos"] = 80
    eb = _esc(b, n=0)
    assert R.agregar(doc, ea) is True
    assert R.agregar(doc, eb) is True  # misma versión, más píxeles válidos: reemplaza
    assert [e["id_escena"] for e in doc["escenas"]] == [b]
    assert R.agregar(doc, ea) is False  # menos válidos: no reemplaza
    # la guardada cubre la caja entera (100 de 100): no hace falta leer la otra fila
    assert R.ya_registrada(doc, a) and R.ya_registrada(doc, b)
    doc2 = R.vacio("Villarrica")
    R.agregar(doc2, ea)  # cubre 80 de 100: la otra fila sí se lee
    assert not R.ya_registrada(doc2, b) and R.ya_registrada(doc2, a)


def test_clave_desconocida_falla_en_voz_alta():
    with pytest.raises(ValueError):
        R.clave_escena("algo_raro")


def test_agregar_nueva_y_repetida():
    doc = R.vacio("Lascar")
    assert R.agregar(doc, _esc(L8_RT)) is True
    assert R.agregar(doc, _esc(L8_RT, n=9)) is False  # la misma versión no se reescribe
    assert doc["escenas"][0]["piso_a"]["n_pix_alerta"] == 3


def test_t1_reemplaza_rt_y_no_al_reves():
    doc = R.vacio("Lascar")
    R.agregar(doc, _esc(L8_RT, n=3))
    assert R.agregar(doc, _esc(L8_T1, n=5)) is True
    assert [e["id_escena"] for e in doc["escenas"]] == [L8_T1]
    assert R.agregar(doc, _esc(L8_RT, n=7)) is False
    assert doc["escenas"][0]["piso_a"]["n_pix_alerta"] == 5


def test_baseline_nueva_de_s2_reemplaza_la_vieja():
    doc = R.vacio("Lascar")
    R.agregar(doc, _esc(S2_N0510, n=1))
    assert R.agregar(doc, _esc(S2_N0511, n=2)) is True
    assert R.agregar(doc, _esc(S2_N0510, n=4)) is False
    assert [e["id_escena"] for e in doc["escenas"]] == [S2_N0511]


def test_escena_que_fallo_se_reintenta_y_no_pisa_una_buena():
    doc = R.vacio("Lascar")
    R.agregar(doc, _esc(L8_T1, n=None))
    assert R.agregar(doc, _esc(L8_T1, n=0)) is True  # antes no hubo dato; ahora sí (cero alertas)
    assert doc["escenas"][0]["piso_a"]["n_pix_alerta"] == 0
    assert R.agregar(doc, _esc(L8_T1, n=None)) is False  # una falla no borra un dato bueno


def test_t1_que_falla_no_pisa_la_rt_buena_y_se_reintenta():
    doc = R.vacio("Lascar")
    R.agregar(doc, _esc(L8_RT, n=4))
    assert R.agregar(doc, _esc(L8_T1, n=None)) is False
    assert doc["escenas"][0]["id_escena"] == L8_RT and doc["escenas"][0]["piso_a"]["n_pix_alerta"] == 4
    assert not R.ya_registrada(doc, L8_T1)  # la T1 se vuelve a intentar mañana


def test_ya_registrada_mira_la_clave():
    doc = R.vacio("Lascar")
    R.agregar(doc, _esc(L8_RT))
    assert R.ya_registrada(doc, L8_RT)
    assert not R.ya_registrada(doc, L8_T1)  # la T1 todavía hay que procesarla
    R.agregar(doc, _esc(L8_T1))
    assert R.ya_registrada(doc, L8_T1) and R.ya_registrada(doc, L8_RT)


def test_validar_rechaza_sin_dato_disfrazado_de_cero():
    doc = R.vacio("Lascar")
    malo = _esc(L8_T1, n=0, error="sin bandas")
    with pytest.raises(ValueError):
        R.validar_escena(malo)
    malo2 = _esc(L8_T1, n=None, error=None)
    with pytest.raises(ValueError):
        R.validar_escena(malo2)
    R.validar(doc)


@pytest.mark.parametrize("campo,valor", [
    ("fecha_utc", "2026-12-01T14:37:29"),  # sin Z
    ("fecha_utc", "2026-12-01 14:37:29Z"),
    ("pixel_m", 0),
])
def test_validar_campos(campo, valor):
    with pytest.raises(ValueError):
        R.validar_escena(_esc(L8_T1, **{campo: valor}))


def test_validar_tope_de_pixeles_y_conteo_entero():
    e = _esc(L8_T1, n=3)
    e["piso_a"]["pixeles"] = [[-23.37, -67.73, 0.5, "alfa"]] * 201
    with pytest.raises(ValueError):
        R.validar_escena(e)
    e = _esc(L8_T1, n=3)
    e["piso_a"]["n_pix_alerta"] = 2.5
    with pytest.raises(ValueError):
        R.validar_escena(e)
    e = _esc(L8_T1, n=3)
    e["piso_a"]["n_pix_alerta"] = -1
    with pytest.raises(ValueError):
        R.validar_escena(e)


def test_piso_b_tiene_que_decir_que_no_es_mirova():
    e = _esc(L8_T1, n=3, piso_b={"metodo": "layana2020_adaptado", "version": 1, "experimental": True,
                                 "rotulo": "No es MIROVA", "mascara_partida": "piso_a"})
    R.validar_escena(e)
    e["piso_b"]["rotulo"] = "MIROVA"
    with pytest.raises(ValueError):
        R.validar_escena(e)
    e["piso_b"]["rotulo"] = "No es MIROVA"
    e["piso_b"]["experimental"] = False
    with pytest.raises(ValueError):
        R.validar_escena(e)


def test_guardar_y_cargar_ida_y_vuelta_ordenado(tmp_path):
    doc = R.vacio("Lascar")
    R.agregar(doc, _esc(S2_N0511, fecha="2026-12-05T14:37:29Z"))
    R.agregar(doc, _esc(L8_T1, fecha="2026-12-01T14:30:00Z"))
    ruta = R.guardar(doc, base=tmp_path, generado_utc="2026-12-09T23:00:00Z")
    assert ruta == tmp_path / "Lascar" / "escenas.json"
    leido = R.cargar("Lascar", base=tmp_path)
    assert leido["esquema"] == "swir-escenas-v1" and leido["volcan"] == "Lascar"
    assert leido["generado_utc"] == "2026-12-09T23:00:00Z"
    assert [e["fecha_utc"] for e in leido["escenas"]] == ["2026-12-01T14:30:00Z", "2026-12-05T14:37:29Z"]
    # una escena por línea, para que el diff de git de cada día sea legible
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    assert sum(1 for l in lineas if '"id_escena"' in l) == 2
    assert json.loads(ruta.read_text(encoding="utf-8")) == leido


def test_cargar_inexistente_da_vacio(tmp_path):
    doc = R.cargar("Lascar", base=tmp_path)
    assert doc["escenas"] == [] and doc["volcan"] == "Lascar"


def test_guardar_rechaza_documento_invalido(tmp_path):
    doc = R.vacio("Lascar")
    doc["escenas"].append(_esc(L8_T1, n=0, error="x"))
    with pytest.raises(ValueError):
        R.guardar(doc, base=tmp_path, generado_utc="2026-12-09T23:00:00Z")
    assert not (tmp_path / "Lascar" / "escenas.json").exists()
