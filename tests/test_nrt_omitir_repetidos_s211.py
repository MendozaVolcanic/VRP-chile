# -*- coding: utf-8 -*-
"""S211: el NRT no vuelve a bajar archivos que ya dejaron su record, y los 11 volcanes corren a la vez.

POR QUÉ, COMO GEÓLOGO. El turno ve un dato cuando termina la corrida entera. Medido la semana del 2026-11-28
(D:\\vrp-trabajo\\temporales\\s211\\latencia_etapas.txt), de noche NASA demora 2,1 h y nosotros unos 28 min más, y después
el tablero espera a que terminen los 11 volcanes, que iban en dos tandas. Buena parte de cada trabajo es volver a bajar
los 7 días anteriores, archivo por archivo, para que pipeline/store.py los descarte por repetidos: sin `overwrite` un
record sólo cambia cuando llega el definitivo sobre el provisorio, que es OTRO archivo.

QUÉ EXIGE. Con `--omitir-repetidos`, un archivo L1B cuyo nombre exacto ya está en un record del volcán no se baja, pero
sólo si su servidor ya entregó algo en esta corrida: el primer archivo de cada servidor se baja siempre y prueba el token.
La corrida va del día más viejo al más nuevo; sin ese control, un 401 o un 403 pasajero en el primer archivo nuevo botaba
el trabajo y se perdía también lo de hoy (verificador limpio de S211, D1). Un nombre que no se puede leer se baja igual.
"""
from __future__ import annotations

import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pipeline.fetch as fetch  # noqa: E402

NRT = ROOT / ".github" / "workflows" / "nrt.yml"
VOLCAN = {"name": "Lascar", "lat": -23.37, "lon": -67.73, "radius_km": 25, "sensors": ["MODIS"]}
AHORA = datetime(2026, 11, 24, 8, 10)
AQUA_NRT = "MYD021KM.A2026325.0600.061.2026325090000.NRT.hdf"
AQUA_DEF = "MYD021KM.A2026325.0600.061.2026325190000.hdf"


class Granulo(dict):
    """Como un DataGranule de earthaccess: un dict con `data_links()`."""

    def __init__(self, nombre, dia, servidor):
        super().__init__(umm={"GranuleUR": "LANCEMODIS:3117603138",
                              "DataGranule": {"Identifiers": [{"Identifier": nombre,
                                                               "IdentifierType": "ProducerGranuleId"}]},
                              "TemporalExtent": {"RangeDateTime": {"BeginningDateTime": f"{dia}T06:00:00.000Z"}}})
        self._url = f"https://{servidor}/{nombre}"

    def data_links(self):
        return [self._url]


@pytest.fixture(autouse=True)
def _aislado(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda s: None)
    monkeypatch.setattr(fetch, "auth", lambda: None)
    fetch.limpiar_fallas()
    yield
    fetch.limpiar_fallas()
    fetch.configurar_archivos_vistos(None)


def _bajar(monkeypatch, tmp_path, pares, fecha=datetime(2026, 11, 21), falla_en=()):
    """Corre fetch_for_volcano para cada (L1B, servidor) de `pares`, un día por par, y da los L1B pedidos.
    `falla_en`: nombres cuya descarga responde 401."""
    pedidos = []

    def descarga(granulos, local_path):
        nombre = granulos[0]["umm"]["DataGranule"]["Identifiers"][0]["Identifier"]
        pedidos.append(nombre)
        if nombre in falla_en:
            raise RuntimeError("401 Client Error: Unauthorized for url: https://%s" % nombre)
        rutas = []
        for i, _g in enumerate(granulos):
            p = Path(local_path) / f"{len(pedidos)}_{i}.x"
            p.write_bytes(b"FALSO")
            rutas.append(str(p))
        return rutas

    monkeypatch.setattr(fetch.earthaccess, "download", descarga)
    for k, (l1b, servidor) in enumerate(pares):
        dia = (fecha + timedelta(days=k)).strftime("%Y-%m-%d")
        monkeypatch.setattr(fetch, "search_granules", lambda clave, *a, l=l1b, d=dia, s=servidor: {
            "MODIS_AQUA_L1B": [Granulo(l, d, s)],
            "MODIS_AQUA_GEO": [Granulo("MYD03.A.x.hdf", d, s)]}.get(clave, []))
        fetch.fetch_for_volcano(VOLCAN, fecha + timedelta(days=k), tmp_path, nighttime_only=False, ahora=AHORA)
    return pedidos


LAADS, LANCE = "ladsweb.modaps.eosdis.nasa.gov", "nrt3.modaps.eosdis.nasa.gov"
VIEJO, NUEVO = "MYD021KM.A2026325.0600.061.2026325190000.hdf", "MYD021KM.A2026326.0600.061.2026326190000.hdf"


def test_control_sin_configurar_se_bajan_los_repetidos(monkeypatch, tmp_path):
    assert _bajar(monkeypatch, tmp_path, [(VIEJO, LAADS), (NUEVO, LAADS)]) == [VIEJO, NUEVO]


def test_el_primero_se_baja_de_control_y_los_demas_repetidos_no(monkeypatch, tmp_path):
    fetch.configurar_archivos_vistos({VIEJO, NUEVO})
    assert _bajar(monkeypatch, tmp_path, [(VIEJO, LAADS), (NUEVO, LAADS)]) == [VIEJO]
    assert fetch.fallas_de_cobertura() == []
    assert not [i for i in fetch.incidencias_de_cobertura() if i["tipo"] not in ("sin_granulos", "dia_parcial")]


def test_cada_servidor_necesita_su_control(monkeypatch, tmp_path):
    """LAADS sano no dice nada de LANCE (regla de S210): el primero de LANCE también se baja."""
    fetch.configurar_archivos_vistos({VIEJO, NUEVO})
    assert _bajar(monkeypatch, tmp_path, [(VIEJO, LAADS), (NUEVO, LANCE)]) == [VIEJO, NUEVO]


def test_un_archivo_nuevo_del_mismo_servidor_si_se_baja(monkeypatch, tmp_path):
    """El definitivo de una pasada que sólo tiene provisorio es otro archivo: store.py lo necesita."""
    fetch.configurar_archivos_vistos({VIEJO})
    assert _bajar(monkeypatch, tmp_path, [(VIEJO, LAADS), (NUEVO, LAADS)]) == [VIEJO, NUEVO]


def test_sin_descarga_buena_no_se_salta_nada(monkeypatch, tmp_path):
    """Verificador, D1: si el primer archivo responde 401 (sin ninguna descarga buena), sigue abortando como antes."""
    fetch.configurar_archivos_vistos({VIEJO, NUEVO})
    with pytest.raises(fetch.EarthdataCredentialError):
        _bajar(monkeypatch, tmp_path, [(VIEJO, LAADS)], falla_en={VIEJO})


def test_nombre_ilegible_o_gránulo_mal_formado_se_baja_igual():
    fetch.configurar_archivos_vistos({VIEJO, ""})
    fetch._HOSTS_DESCARGA_BUENA.add("x")
    sin_servidor = {"umm": {"GranuleUR": VIEJO}}   # repetido, pero no se sabe de qué servidor viene
    for g in ({"umm": {"GranuleUR": ""}}, {"umm": {}}, {}, sin_servidor):
        assert fetch._quitar_archivos_vistos("MODIS_AQUA", [g]) == [g]


def test_el_nombre_es_el_del_archivo_y_no_cualquier_identificador():
    g = Granulo(VIEJO, "2026-11-21", LAADS)
    g["umm"]["DataGranule"]["Identifiers"] = [{"Identifier": "otro", "IdentifierType": "LocalVersionId"},
                                              {"Identifier": VIEJO, "IdentifierType": "ProducerGranuleId"}]
    assert fetch._nombre_archivo(g) == VIEJO
    assert fetch._nombre_archivo({"umm": {"GranuleUR": NUEVO}}) == NUEVO
    assert fetch._nombre_archivo({"umm": {"DataGranule": {"Identifiers": ["roto"]}}}) is None


def test_archivos_con_record_incluye_el_definitivo_alternativo():
    """R8FU-103: un definitivo que daría vuelta la alerta queda en `standard_alternativo`; ya se procesó."""
    import scripts.run_pipeline as rp
    recs = [{"granule": AQUA_NRT, "standard_alternativo": {"granule": AQUA_DEF}}, {"granule": None}, {}]
    assert rp.archivos_con_record(recs) == {AQUA_NRT, AQUA_DEF}


def test_run_pipeline_entrega_los_nombres_y_no_con_overwrite(monkeypatch):
    import scripts.run_pipeline as rp
    dados = []
    monkeypatch.setattr(rp.fetch, "configurar_archivos_vistos", lambda n: dados.append(n))
    monkeypatch.setattr(rp.store, "get_records", lambda v, last_n=None: [{"granule": AQUA_DEF}])
    monkeypatch.setattr(rp, "process_date", lambda *a, **k: None)
    monkeypatch.setattr(rp.fetch, "configurar_ventana", lambda *a, **k: True)
    monkeypatch.setattr(rp, "informar_cobertura", lambda *a, **k: 0)
    base = ["run_pipeline.py", "--volcano", "Lascar", "--date", "2026-11-21"]
    for extra, esperado in ((["--omitir-repetidos"], {AQUA_DEF}), ([], None)):
        dados.clear()
        monkeypatch.setattr(sys, "argv", base + extra)
        with pytest.raises(SystemExit) as e:
            rp.main()
        assert e.value.code == 0 and dados[-1] == esperado, (extra, dados)
    monkeypatch.setattr(sys, "argv", base + ["--omitir-repetidos", "--overwrite"])
    with pytest.raises(SystemExit) as e:
        rp.main()
    assert e.value.code not in (0, None), "reprocesar pide volver a bajar: no se combinan"


def _nrt():
    return yaml.safe_load(NRT.read_text(encoding="utf-8"))["jobs"]["process"]


def test_el_nrt_usa_la_bandera_salvo_en_un_reproceso():
    """La línea real se evalúa en bash: con overwrite no va, sin él sí (un comentario no cuenta)."""
    paso = next(s for s in _nrt()["steps"] if s.get("id") == "pipeline_mireq")
    lineas = [ln for ln in paso["run"].splitlines() if "--omitir-repetidos" in ln and not ln.strip().startswith("#")]
    assert len(lineas) == 1, lineas
    assert lineas[0].strip() == 'if [ "$VRP_OVERWRITE" != "true" ]; then ARGS+=(--omitir-repetidos); fi'
    assert '"${ARGS[@]}"' in paso["run"][paso["run"].index(lineas[0]):], "ARGS se pasa después de armarlo"


def test_los_once_volcanes_corren_en_una_sola_tanda():
    """El tablero se publica cuando termina la corrida entera: con 8 a la vez, los 3 últimos la atrasaban ~10 min."""
    est = _nrt()["strategy"]
    assert est["max-parallel"] >= len(est["matrix"]["volcano"])
