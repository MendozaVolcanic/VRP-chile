# -*- coding: utf-8 -*-
"""S221 (issue #1196): la frescura de la guardia K se mide contra las pasadas NOCTURNAS de producción, no por calendario.

POR QUÉ, COMO GEÓLOGO. La guardia K corre sólo de noche (sus perfiles declaran `enable_daytime_modis: false` y
`enable_daytime_viirs: false`): K no se midió de día. Producción, en cambio, procesa también el día. Con Terra cesado
(~1-dic, issue #1191), MODIS de noche depende sólo de Aqua, y Aqua no tomó a Isluga de noche del 3 al 6-dic (borde de
franja el 3; NASA sin gránulos de 07:30 a 09:20 UTC el 4 y de 06:30 a 10:00 el 5, diagnóstico en el issue). La
vigilancia contaba los días desde el último dato de la guardia y decía «la guardia de Isluga no produce hace 4 días:
ese volcán y sensor están ciegos», aunque no hubo ninguna noche que procesar; producción tampoco tenía noche (sólo
pasadas de día). Una falsa ceguera gasta la atención del operador igual que una falsa alerta.

QUÉ VIGILA.
1. El caso #1196: guardia hasta el 2-dic, producción sólo con pasadas de día después: sin aviso; queda un informativo
   que lo dice (no hubo noche que procesar).
2. Control: la misma escena con UNA pasada nocturna de producción que la guardia no tiene sigue avisando, a los mismos
   días de antes desde esa pasada perdida.
3. Aqua vuelve: la guardia tiene hasta MAX_DIAS_SOMBRA_SIN_DATOS días para ponerse al día desde la primera noche
   nueva; antes no es ceguera (informativo).
4. Guardia sin ningún record en la ventana con noches de producción: aviso, como antes.
5. Un volcán sin coordenadas cuenta todas sus pasadas como nocturnas (lado seguro: no se excusa).
6. Lo que la guardia mira de día se lee de su perfil: si un perfil abriera el día, la excusa no aplicaría.
7. La cadena real `evaluar` usa la regla nueva en MODIS y en VIIRS, lee el día del perfil y le pasa la referencia.
8. Verificador de #1319: si ni producción ni la guardia tienen una noche que MIROVA sí registra (MIROVA anota una fila
   por pasada aunque no haya anomalía), es aviso: la noche falla en los dos lados y producción sigue fresca por el día.
   Sin noche en ninguno de los tres, una sola línea informativa por sensor.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Sin el arreglo el caso 1 da el aviso «no produce hace 4 días» (reproducido sobre
main 777700133 con `vs._avisos_frescura`, la función que se reemplaza; ver `test_el_caso_1196_avisaba_con_la_regla_vieja`).
(2) Cada excusa tiene su control que avisa (puntos 2, 4, 5 y 6): la prueba puede dar los dos resultados.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scripts.vigilancia_guardia_modis as vg  # noqa: E402
import scripts.vigilancia_guardia_viirs as vv  # noqa: E402

VOL = "Isluga"


def _rec(fecha, hhmm, vol=VOL, sensor="MODIS_AQUA", b="MODIS"):
    dt = datetime.strptime(f"{fecha} {hhmm}", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    return {"vol": vol, "b": b, "dt": dt, "noche": fecha, "sensor": sensor, "pub": False, "perfil": None,
            "lab": "sin_info", "via": None, "caida_k": None}


# Isluga (19,2° S, 68,8° O): 08:20 UTC es de noche y 20:30 UTC es de día en diciembre.
GUARDIA = [_rec("2026-11-30", "07:10"), _rec("2026-12-02", "08:20")]
PROD_SOLO_DIA = GUARDIA + [_rec("2026-12-02", "20:30"), _rec("2026-12-03", "21:10"), _rec("2026-12-05", "20:45")]


def _fres(guardia, prod, hoy, **kw):
    kw.setdefault("vols", [VOL])
    return vg.frescura_guardia(guardia, prod, hoy, "guardia-k-modis.yml", **kw)


def test_las_horas_del_caso_son_de_noche_y_de_dia():
    """El caso descansa en que 08:20 UTC es noche y 20:30 UTC es día en Isluga: se mide, no se supone."""
    lat, lon = vg.aa._coords_por_volcan()[VOL]
    assert vg.aa._solar_elevation(lat, lon, _rec("2026-12-02", "08:20")["dt"]) <= 0
    assert vg.aa._solar_elevation(lat, lon, _rec("2026-12-05", "20:45")["dt"]) > 0


def test_el_caso_1196_avisaba_con_la_regla_vieja():
    av = vg.vs._avisos_frescura(GUARDIA, "2026-12-06", "la guardia (K)", "guardia-k-modis.yml", vols=[VOL],
                                sensores=["MODIS"])
    assert len(av) == 1 and "no produce hace 4 días" in av[0], av


def test_caso_1196_sin_noche_en_produccion_no_es_ceguera():
    av, info = _fres(GUARDIA, PROD_SOLO_DIA, "2026-12-06")
    assert av == [], av
    assert len(info) == 1 and "Isluga" in info[0] and "no hubo noche que procesar" in info[0], info


def test_control_una_noche_de_produccion_que_la_guardia_no_tiene_avisa():
    prod = PROD_SOLO_DIA + [_rec("2026-12-03", "07:25")]
    av, _ = _fres(GUARDIA, prod, "2026-12-06")
    assert av == [], "a los 3 días de la noche perdida todavía no (mismo plazo que la regla vieja)"
    av, info = _fres(GUARDIA, prod, "2026-12-07")
    assert len(av) == 1 and "no produce hace 5 días" in av[0] and "1 pasadas nocturnas" in av[0], av
    assert info == []


def test_aqua_vuelve_la_guardia_tiene_plazo_para_ponerse_al_dia():
    g = [_rec("2026-12-03", "07:20")]
    prod = g + [_rec("2026-12-07", "08:15"), _rec("2026-12-07", "20:40")]
    av, info = _fres(g, prod, "2026-12-08")
    assert av == [] and len(info) == 1 and "2026-12-07" in info[0], (av, info)
    av, _ = _fres(g, prod, "2026-12-11")
    assert len(av) == 1 and "no produce hace 8 días" in av[0], av


def test_guardia_sin_records_en_la_ventana():
    av, _ = _fres([], [_rec("2026-11-20", "07:10")], "2026-12-06")
    assert len(av) == 1 and "no hay records de la guardia (K)" in av[0], av
    av, info = _fres([], [_rec("2026-11-20", "20:40")], "2026-12-06")
    assert av == [] and len(info) == 1, (av, info)


def test_la_guardia_fresca_no_dice_nada():
    assert _fres(GUARDIA, PROD_SOLO_DIA, "2026-12-04") == ([], [])


def test_volcan_sin_coordenadas_cuenta_todo_como_noche():
    g = [_rec("2026-12-02", "08:20", vol="X")]
    prod = g + [_rec("2026-12-03", "20:30", vol="X")]
    av, _ = _fres(g, prod, "2026-12-07", vols=["X"], coords={})
    assert len(av) == 1 and "no produce hace 5 días" in av[0], av


def test_si_la_guardia_mirara_de_dia_no_hay_excusa():
    av, _ = _fres(GUARDIA, PROD_SOLO_DIA, "2026-12-07", de_dia=True)
    assert len(av) == 1 and "no produce hace 5 días" in av[0], av


def test_el_dia_de_la_guardia_se_lee_de_su_perfil(tmp_path):
    assert vg.guardia_mira_de_dia(vg.PERFIL_GUARDIA_YAML, "MODIS") is False
    assert vg.guardia_mira_de_dia(vv.PERFIL_GUARDIA_YAML, "VIIRS375") is False
    abierto = tmp_path / "p.yaml"
    abierto.write_text("paths:\n  enable_daytime_modis: true\n", encoding="utf-8")
    assert vg.guardia_mira_de_dia(str(abierto), "MODIS") is True
    # sin la clave el perfil hereda el día de producción: no se excusa
    vacio = tmp_path / "v.yaml"
    vacio.write_text("paths: {}\n", encoding="utf-8")
    assert vg.guardia_mira_de_dia(str(vacio), "VIIRS750") is True
    assert vg.guardia_mira_de_dia(str(tmp_path / "no_existe.yaml"), "MODIS") is True


def _fila(fecha, hhmm, vol=VOL, b="MODIS"):
    return {"volcano": vol, "sensor_bucket": b, "fecha_utc": f"{fecha} {hhmm}:00", "vrp_mw": 0.0, "tipo": "RUTINA",
            "source": "CONS"}


def test_noche_que_mirova_tiene_y_ni_produccion_ni_la_guardia_es_aviso():
    """Verificador de #1319, hallazgo 1: si la noche falla en los dos lados (descarga o filtro nocturno compartidos),
    producción sigue fresca por el día y la excusa callaría la ceguera. MIROVA anota una fila por pasada: la corrobora."""
    filas = [_fila("2026-12-03", "07:25"), _fila("2026-12-04", "08:05")]
    av, _ = _fres(GUARDIA, PROD_SOLO_DIA, "2026-12-07", filas=filas)
    assert len(av) == 1 and "MIROVA registra 2 días" in av[0] and "desde el 2026-12-03" in av[0], av
    # en plazo desde la primera noche de MIROVA: informativo
    av, info = _fres(GUARDIA, PROD_SOLO_DIA, "2026-12-06", filas=filas)
    assert av == [] and len(info) == 1 and "MIROVA registra" in info[0], (av, info)
    # control: filas de MIROVA sólo de día (o de otro sensor, o de otro volcán) no corroboran nada
    filas_dia = [_fila("2026-12-03", "20:30"), _fila("2026-12-04", "07:25", b="VIIRS375"),
                 _fila("2026-12-04", "07:25", vol="Lascar")]
    av, info = _fres(GUARDIA, PROD_SOLO_DIA, "2026-12-07", filas=filas_dia)
    assert av == [] and "no hubo noche que procesar" in info[0], (av, info)
    # una fila posterior a `hoy` (corrida con la fecha fijada) no cuenta
    av, info = _fres(GUARDIA, PROD_SOLO_DIA, "2026-12-06", filas=[_fila("2026-12-07", "08:15")])
    assert av == [] and "no hubo noche que procesar" in info[0], (av, info)


def test_los_volcanes_sin_noche_van_en_una_sola_linea():
    g = GUARDIA + [_rec("2026-12-02", "08:20", vol="Lascar")]
    p = PROD_SOLO_DIA + [_rec("2026-12-04", "20:30", vol="Lascar")]
    av, info = _fres(g, p, "2026-12-07", vols=[VOL, "Lascar"])
    assert av == [] and len(info) == 1 and "Isluga" in info[0] and "Lascar" in info[0], (av, info)


def _cadena(monkeypatch, mod, sensor, prod, guardia, hoy, evaluar, extra=()):
    """La cadena real de `evaluar` con insumos sintéticos (sin red ni node). La referencia trae una fila RUTINA de
    DÍA (16:44 UTC) por volcán: viva para los avisos de referencia y sin noches que corroboren una ceguera."""
    filas = [{"volcano": v, "sensor_bucket": sensor, "fecha_utc": f"{hoy} 16:44:00", "vrp_mw": 0.0,
              "tipo": "RUTINA", "source": "CONS"} for v in vg.aa.VOLS] + list(extra)
    monkeypatch.setattr(mod, "cargar_insumos", lambda *a, **k: (filas, prod, guardia, 0))
    monkeypatch.setattr(mod, "leer_encendido", lambda *a, **k: {"encendido_utc": None, "primera_observacion": None,
                                                                "via": set(), "caidas": {}})
    # vigilancia_guardia_viirs importa vigilancia_guardia_modis por nombre: es otro objeto módulo que `vg` de aquí
    monkeypatch.setattr(getattr(mod, "vg", mod), "flag_produccion_encendido", lambda *a, **k: False)
    monkeypatch.setattr(vg.vs, "_diurna_por_defecto", lambda: (lambda *a: False))
    monkeypatch.setattr(vg.aa, "VOLS", [VOL])
    monkeypatch.setattr(mod, "leer_juzgadas", lambda *a, **k: {})
    return evaluar()


def test_cadena_modis_usa_la_regla_nueva(monkeypatch):
    out = _cadena(monkeypatch, vg, "MODIS", PROD_SOLO_DIA, GUARDIA, "2026-12-06", lambda: vg.evaluar("2026-12-06"))
    assert not any("no produce" in a for a in out["avisos"]), out["avisos"]
    assert any("no hubo noche que procesar" in a for a in out["avisos_informativos"]), out["avisos_informativos"]
    prod = PROD_SOLO_DIA + [_rec("2026-12-03", "07:25")]
    out = _cadena(monkeypatch, vg, "MODIS", prod, GUARDIA, "2026-12-07", lambda: vg.evaluar("2026-12-07"))
    assert any("guardia (K) de Isluga en MODIS no produce" in a for a in out["avisos"]), out["avisos"]
    # la referencia de MIROVA llega a la frescura: una noche que MIROVA tiene y nadie más, a 4 días, es aviso
    out = _cadena(monkeypatch, vg, "MODIS", PROD_SOLO_DIA, GUARDIA, "2026-12-07", lambda: vg.evaluar("2026-12-07"),
                  extra=[_fila("2026-12-03", "07:25")])
    assert any("MIROVA registra 1 días" in a for a in out["avisos"]), out["avisos"]


def test_cadena_viirs_usa_la_regla_nueva(monkeypatch):
    def r(fecha, hhmm):
        return _rec(fecha, hhmm, sensor="VIIRS_NOAA20", b="VIIRS375")
    g = [r("2026-12-02", "06:20")]
    prod = g + [r("2026-12-03", "18:40"), r("2026-12-05", "18:10")]
    out = _cadena(monkeypatch, vv, "VIIRS375", prod, g, "2026-12-06", lambda: vv.evaluar("2026-12-06", "v375"))
    assert not any("guardia (K)" in a and "no produce" in a for a in out["avisos"]), out["avisos"]
    prod = prod + [r("2026-12-03", "06:00")]
    out = _cadena(monkeypatch, vv, "VIIRS375", prod, g, "2026-12-07", lambda: vv.evaluar("2026-12-07", "v375"))
    assert any("guardia (K) de Isluga en VIIRS375 no produce" in a for a in out["avisos"]), out["avisos"]


def test_cadena_modis_lee_el_dia_del_perfil(monkeypatch, tmp_path):
    """Verificador de #1319, hallazgo 6: `evaluar` toma lo que la guardia mira de día de su perfil. Con un perfil que
    abriera el día de MODIS, las pasadas de día de producción también son perdidas y hay aviso."""
    abierto = tmp_path / "guardia.yaml"
    abierto.write_text("paths:\n  enable_daytime_modis: true\n", encoding="utf-8")
    monkeypatch.setattr(vg, "PERFIL_GUARDIA_YAML", str(abierto))
    out = _cadena(monkeypatch, vg, "MODIS", PROD_SOLO_DIA, GUARDIA, "2026-12-07", lambda: vg.evaluar("2026-12-07"))
    assert any("guardia (K) de Isluga en MODIS no produce" in a for a in out["avisos"]), out["avisos"]
