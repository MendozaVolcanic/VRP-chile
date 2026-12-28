# -*- coding: utf-8 -*-
"""S209 (auditoría Codex ronda 8, frente U: R8FU-101 y R8FU-114; acta de la ronda 8, decisión 1; A45 aprobado por
Nicolás el 2026-12-02): el reemplazo automático NRT por Standard de pipeline/store.py ya no borra una alerta medida
con una escena no medida ni baja un record de la vía «código MIROVA» a una caída a K.

POR QUÉ. NASA entrega primero la versión rápida del gránulo (NRT, de LANCE) y días después la definitiva (Standard).
Desde S12, `append_record` reemplaza el record NRT por el Standard de la misma pasada sin que nadie lo pida, guiándose
sólo por la etiqueta de versión. Dos casos hacían daño, reproducidos con el `append_record` real por Codex y por dos
verificadores Claude de contexto limpio:
- R8FU-101: si el Standard llega como escena no medida (reflejo solar, sin ángulo, sin radiancia, fondo no estimado,
  cráter no evaluado: `diag_codigo_mirova.motivo_vacio`), una alerta NRT medida de 5 MW pasaba a 0 MW. Una escena que
  no se midió no dice que no haya calor.
- R8FU-114: si el Standard cae a K (`via_codigo_mirova` distinto de True, por ejemplo `geo_distinta`), un record de la
  vía, que es el detector de producción, se reemplazaba por el de la guardia.
En las 1.391 transiciones NRT por Standard de noviembre en los 11 Tier A ninguno de los dos casos ocurrió, y el arreglo
no habría cambiado ninguna. Un Standard medido de la vía sigue reemplazando al NRT (corrige o retira la alerta), y
`overwrite` sigue mandando.

COSTO ACEPTADO (R8C-122, gravedad 1, acta decisión 2): un NRT de la vía SIN medir seguido sólo de un Standard K queda
como NRT hasta que llegue un Standard de la vía o un reproceso con overwrite (0 casos en noviembre). Lo fija
`test_nrt_no_medido_queda_si_solo_llega_k`.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría antes del arreglo? Sí: con el store.py del tag
`pre-s209-store-r8fu101` fallan las de defensa (no medida, K y el costo aceptado). (2) ¿Podría pasar sin mirar nada?
No: las de control (un Standard medido corrige el NRT, overwrite manda, otro sensor no se toca, idempotencia) pasan
con los dos stores y fallarían si el arreglo rehusara todo reemplazo.
"""
import copy

import pytest

from pipeline import store


def r(ver="nrt", vrp=5.0, via=True, motivo=None):
    return dict(datetime_utc="2026-11-03 08:05", sensor="MODIS_TERRA", product_version=ver,   # S248: Aqua ya no pasa a la definitiva
                granule=ver + ".hdf", via_codigo_mirova=via, n_anomalous_pixels=3 if vrp else 0,
                vrp_mw=vrp, distance_class="summit" if vrp else None, hotspot_dist_km=0.5,
                diag_codigo_mirova=dict(motivo_vacio=motivo),
                primary_cluster=dict(vrp_mw=vrp, centroid_dist_km=0.5))


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)

    def put(rec, **kw):
        store.append_record("caso", copy.deepcopy(rec), **kw)
        return store.get_records("caso")
    return put


@pytest.mark.parametrize("motivo", ["escena_invalida", "sunglint", "angulo_ausente", "fondo_no_estimado",
                                    "sin_radiancia_valida", "crater_no_evaluado"])
def test_no_medida_no_borra_alerta(app, motivo):
    app(r())
    got = app(r("standard", 0, motivo=motivo))[0]
    assert got["product_version"] == "nrt" and got["vrp_mw"] == 5.0


@pytest.mark.parametrize("marca", ["geo_distinta", "sin_mxd03", False])
def test_standard_k_no_baja_via(app, marca):
    app(r())
    assert app(r("standard", 2, via=marca))[0]["product_version"] == "nrt"


# S210 (R8FU-103, decisión de Nicolás del 2026-12-03, opción conservadora): antes el parámetro incluía vrp=0 (un Standard
# medido de 0 MW retiraba la alerta NRT de 5 MW). Ahora un Standard que da vuelta la alerta del NRT medido no se publica
# (queda en standard_alternativo): ese caso vive en tests/test_store_r8fu103_standard_no_voltea_s210.py.
@pytest.mark.parametrize("vrp", [2, 7])
def test_standard_medido_corrige_nrt_medido(app, vrp):
    app(r())
    got = app(r("standard", vrp))[0]
    assert got["vrp_mw"] == vrp and got["product_version"] == "standard"


def test_reintento_medido_despues_de_rechazo(app):
    app(r())
    app(r("standard", 0, motivo="escena_invalida"))
    assert app(r("standard", 7))[0]["vrp_mw"] == 7


def test_overwrite_manda(app):
    app(r())
    assert app(r("standard", 0, motivo="escena_invalida"), overwrite=True)[0]["product_version"] == "standard"


def test_identidad_conserva_otro_sensor(app):
    app(r())
    otro = r()
    otro["sensor"] = "MODIS_TERRA"
    assert len(app(otro)) == 2


@pytest.mark.parametrize("nuevo", [r("standard", 7), r("standard", 0), r("standard", 0, motivo="escena_invalida"),
                                   r("standard", 2, via="geo_distinta")])
def test_idempotencia_archivo_ante_repeticion(app, nuevo):
    app(r())
    app(nuevo)
    p = store.DATA_DIR / "caso.json"
    antes = p.read_bytes()
    app(nuevo)
    assert p.read_bytes() == antes


def test_nrt_no_medido_queda_si_solo_llega_k(app):
    """R8C-122, costo aceptado en el acta de la ronda 8 (decisión 2)."""
    app(r(vrp=0, motivo="angulo_ausente"))
    got = app(r("standard", 2, via="geo_distinta"))[0]
    assert got["product_version"] == "nrt" and got["vrp_mw"] == 0


def test_k_sobre_k_sigue_reemplazando(app):
    """Verificador de #1177, H1: la defensa de la vía sólo protege records de la vía. Un NRT que ya había caído a K
    (sin grilla) se reemplaza por su Standard aunque éste también caiga a K, como antes."""
    app(r(via="sin_grilla"))
    got = app(r("standard", 2, via="geo_distinta"))[0]
    assert got["product_version"] == "standard" and got["vrp_mw"] == 2


@pytest.mark.parametrize("n_px,vrp", [(0, 5.0), (3, 0)])
def test_sin_alerta_completa_la_no_medida_reemplaza(app, n_px, vrp):
    """Verificador de #1177, H1: «alerta medida» exige píxeles alertados Y VRP mayor que 0; si falta uno, una escena no
    medida reemplaza como antes (no hay alerta que proteger)."""
    viejo = r()
    viejo["n_anomalous_pixels"], viejo["vrp_mw"] = n_px, vrp
    app(viejo)
    assert app(r("standard", 0, motivo="escena_invalida"))[0]["product_version"] == "standard"


def test_el_rechazo_dice_la_causa(app, capsys):
    app(r())
    app(r("standard", 0, motivo="sunglint"))
    app(r("standard", 2, via="geo_distinta"))
    salida = capsys.readouterr().out
    assert "REHUSADO" in salida and "(...)" not in salida
    assert "escena no medida (sunglint)" in salida and "bajaría de la vía a K" in salida
