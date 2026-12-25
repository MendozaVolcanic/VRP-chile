# -*- coding: utf-8 -*-
"""S237: aviso al turno, primera etapa (prueba, sólo por issue de GitHub). Aprobado por Nicolás el 2026-12-25.

POR QUÉ: un volcán que pasa de 2 MW tras una semana sin hacerlo es una novedad; los días siguientes de la misma actividad no.
Lo que se vigila: que salga un aviso por novedad y ninguno repetido (corrida rehecha, record que pasa de NRT a Standard, lista
de issues que no se puede leer), y que un dato vacío, atrasado o ilegible se diga como «sin datos» y nunca se lea como calma.
El GitHub de estas pruebas es falso y guarda los issues en memoria. El predicado es el del tablero, corrido en node.
"""
import copy
import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))
if shutil.which("node") is None:
    pytest.skip("sin node", allow_module_level=True)

import scripts.aviso_turno as at  # noqa: E402

UTC = timezone.utc
AHORA = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
V = "Villarrica"


def _t(dias=0.0, hora="06:00"):
    d = (AHORA - timedelta(days=dias)).strftime("%Y-%m-%d")
    return datetime.strptime(f"{d} {hora}", "%Y-%m-%d %H:%M").replace(tzinfo=UTC)


def _rec(t, mw=0.0, sensor="VIIRS_NOAA20", dc="summit", **kw):
    pc = {"vrp_mw": mw, "centroid_dist_km": 0.5, "n_pixels": 1} if mw else None
    return {"datetime_utc": t.strftime("%Y-%m-%d %H:%M"), "sensor": sensor, "distance_class": dc if mw else None, "vrp_mw": mw,
            "t_max_k": 300.0, "primary_cluster": pc, "via_codigo_mirova": True, "anomaly_pixels": [], **kw}


class GitHubFalso:
    def __init__(self):
        self.issues, self.log, self.falla_lista = [], [], False
        self.falla_crear = self.falla_editar = lambda x: False

    def listar(self, etiqueta):
        if self.falla_lista:
            raise RuntimeError("gh: HTTP 502")
        return [copy.deepcopy(i) for i in self.issues if etiqueta in i["etiquetas"]]

    def crear(self, titulo, cuerpo, etiqueta):
        if self.falla_crear(titulo):
            raise RuntimeError("gh issue create: HTTP 403 límite")
        n = len(self.issues) + 1
        self.issues.append({"number": n, "title": titulo, "body": cuerpo, "state": "OPEN", "etiquetas": [etiqueta]})
        self.log.append(("crear", titulo))
        return n

    def comentar(self, n, texto):
        self.log.append(("comentar", texto))

    def editar(self, n, cuerpo):
        if self.falla_editar(n):
            raise RuntimeError("gh issue edit: HTTP 502")
        self.issues[n - 1]["body"] = cuerpo
        self.log.append(("editar", n))

    def cerrar(self, n, comentario):
        self.issues[n - 1]["state"] = "CLOSED"
        self.log.append(("cerrar", n))

    @property
    def avisos(self):
        return [i for i in self.issues if at.ETIQUETA in i["etiquetas"]]

    @property
    def ciegos(self):
        return [i for i in self.issues if at.ETIQUETA_CIEGO in i["etiquetas"]]


@pytest.fixture
def mundo(tmp_path):
    """Los 11 volcanes con 14 días sanos (VIIRS 375 y 750 cada 12 h, MODIS cada día) y antes una medida por día, sin calor."""
    class M:
        gh, data, filas, ahora = GitHubFalso(), tmp_path / "data", [], AHORA

        def __init__(self):
            self.data.mkdir()
            self.recs = {v: [_rec(_t(d, h), sensor=s) for d in range(14) for h in ("05:30", "18:00")
                             for s in ("VIIRS_NOAA20", "VIIRS_NOAA20_750") if _t(d, h) < AHORA]
                         + [_rec(_t(d, "05:30")) for d in range(14, 60)]
                         + [_rec(_t(d, "02:00"), sensor="MODIS_AQUA") for d in range(14)] for v in at.VOLCANES}

        def correr(self, **kw):
            kw.setdefault("encendido", AHORA - timedelta(days=7))
            for v, rs in self.recs.items():
                f = self.data / f"{v}.json"
                if rs is None:
                    f.unlink(missing_ok=True)
                elif isinstance(rs, str):
                    f.write_text(rs, encoding="utf-8")
                else:
                    f.write_text(json.dumps({"volcano": v, "records": rs}), encoding="utf-8")
            return at.correr(self.gh, self.ahora, data=self.data, filas=self.filas, **kw)
    return M()


def _fila(t, mw, tipo="ALERTA_TERMICA", b="VIIRS375", source="CONS"):
    return {"volcano": V, "sensor_bucket": b, "fecha_utc": t.strftime("%Y-%m-%d %H:%M:%S"), "vrp_mw": mw, "tipo": tipo,
            "source": source, "dist_km": 0.5, "sin_geometria": tipo == "ALERTA_SIN_GEOMETRIA_OCR"}


# ------------------------------------------------------------------ cuándo sale un correo
def test_sale_un_aviso_con_todo_lo_que_debe_decir(mundo):
    mundo.recs[V].append(_rec(_t(0, "06:12"), 2.4))
    r = mundo.correr()
    assert len(mundo.gh.avisos) == 1 and mundo.gh.ciegos == [] and r["codigo"] == 0
    i = mundo.gh.avisos[0]
    assert i["title"].startswith("PRUEBA") and "Villarrica" in i["title"] and "2,4 MW" in i["title"]
    c = i["body"]
    for frase in ("No es una alerta oficial", "Villarrica", "2026-12-20 06:12 UTC", "03:12 en Chile", "VIIRS 375 m", "NOAA-20",
                  "2,4 MW", "pendiente", "de noche"):
        assert frase in c, frase
    assert "@" not in c.replace("https://", "")


@pytest.mark.parametrize("mw,avisa", [(1.99, 0), (2.0, 1)])
def test_el_umbral_es_desde_2_mw(mundo, mw, avisa):
    mundo.recs[V].append(_rec(_t(0), mw))
    mundo.correr()
    assert len(mundo.gh.avisos) == avisa


@pytest.mark.parametrize("dias,avisa", [(7, 0), (8, 1)])
def test_siete_dias_sin_superarlo(mundo, dias, avisa):
    """Con la pasada anterior hace 7 días quedan 6 días enteros de silencio; con 8, los 7 que pide la regla."""
    mundo.recs[V] += [_rec(_t(dias), 5.0), _rec(_t(0), 3.0)]
    mundo.correr()
    assert len([i for i in mundo.gh.avisos if "3 MW" in i["title"]]) == avisa


def test_lo_que_el_tablero_no_publica_no_avisa(mundo):
    """Calor lejos del cráter, y potencia alta sobre una escena helada: el tablero la descarta como nube aunque traiga MW."""
    frio = _rec(_t(0), 30.0)
    frio.update(via_codigo_mirova=False, t_max_k=240.0)
    mundo.recs[V] += [_rec(_t(0), 50.0, dc="far"), frio]
    mundo.correr()
    assert mundo.gh.avisos == []


def test_una_erupcion_en_curso_al_encenderlo_no_avisa(mundo):
    mundo.recs[V] += [_rec(_t(d), 30.0) for d in range(0, 40)]
    r = mundo.correr()
    assert mundo.gh.avisos == [] and any("Villarrica" in x for x in r["sin_avisar"])


@pytest.mark.parametrize("marca", ["sin_issue", "marca_borrada"])
def test_una_actividad_que_no_para_no_avisa_cuando_la_ventana_deja_atras_su_inicio(mundo, marca):
    """Chillán, activo desde antes del encendido: a los 60 días su inicio sale de lo que se lee y la primera pasada que queda no es
    una novedad. Tampoco si se borró la marca de su issue (verificador de #1443, N1)."""
    mundo.recs[V] += [_rec(_t(d), 30.0) for d in range(0, 80, 3)]
    if marca == "marca_borrada":
        t = _t(79).strftime("%Y-%m-%d %H:%M")
        mundo.gh.crear(f"PRUEBA, aviso al turno: Villarrica, 30 MW (VIIRS 375 m, {t} UTC)", "editado a mano", at.ETIQUETA)
    antes = len(mundo.gh.avisos)
    for dias in (0, 1, 2, 5):
        mundo.ahora = AHORA + timedelta(days=dias)
        mundo.recs[V].append(_rec(mundo.ahora - timedelta(hours=6), 30.0))
        mundo.correr(encendido=_t(90))
    assert len(mundo.gh.avisos) == antes


def test_una_novedad_al_octavo_dia_de_la_ventana_si_avisa(mundo):
    mundo.recs[V].append(_rec(_t(52), 2.4))
    mundo.correr(encendido=_t(90))
    assert len(mundo.gh.avisos) == 1


def test_dos_volcanes_dos_correos(mundo):
    mundo.recs[V].append(_rec(_t(0), 2.5))
    mundo.recs["Lascar"].append(_rec(_t(0), 4.0, "VIIRS_NOAA21_750"))
    mundo.correr()
    assert len(mundo.gh.avisos) == 2


# ------------------------------------------------------------------ nunca dos veces
def test_rehacer_la_corrida_no_repite(mundo):
    mundo.recs[V].append(_rec(_t(0), 2.4))
    for _ in range(3):
        mundo.correr()
    assert len(mundo.gh.avisos) == 1


def test_el_paso_de_nrt_a_standard_no_repite(mundo):
    """Cambia la potencia, se corre un minuto, baja del umbral, desaparece o vuelve: el aviso ya salió."""
    base = list(mundo.recs[V])
    mundo.recs[V] = base + [_rec(_t(0, "06:12"), 2.4)]
    mundo.correr()
    for cambio in ([_rec(_t(0, "06:12"), 2.9)], [_rec(_t(0, "06:13"), 2.4)], [_rec(_t(0, "06:12"), 1.8)], [],
                   [_rec(_t(0, "05:00"), 2.2), _rec(_t(0, "06:12"), 2.4)], [_rec(_t(0, "06:12"), 2.4, "VIIRS_NOAA20_750")]):
        mundo.recs[V] = base + cambio
        mundo.correr()
    assert len(mundo.gh.avisos) == 1


def test_el_estado_sobrevive_a_un_record_que_se_va(mundo):
    """Avisado el día 0; vuelve a pasar los días 6 y 12. Si el Standard borra el del día 6, el del 12 no es novedad: ya se vio seguido."""
    base = list(mundo.recs[V])
    mundo.recs[V] = base + [_rec(_t(12), 2.4)]
    mundo.ahora = _t(12, "12:00")
    mundo.correr()
    mundo.recs[V] = base + [_rec(_t(12), 2.4), _rec(_t(6), 2.4)]
    mundo.ahora = _t(6, "12:00")
    mundo.correr()
    mundo.recs[V] = base + [_rec(_t(12), 2.4), _rec(_t(6), 1.9), _rec(_t(0), 2.4)]
    mundo.ahora = AHORA
    mundo.correr()
    assert len(mundo.gh.avisos) == 1


def test_una_novedad_posterior_si_avisa_aunque_el_issue_anterior_siga_abierto_o_cerrado(mundo):
    mundo.recs[V].append(_rec(_t(10), 2.4))
    mundo.ahora = _t(10, "12:00")
    mundo.correr(encendido=_t(20))
    mundo.gh.issues[0]["state"] = "CLOSED"
    mundo.recs[V].append(_rec(_t(0), 3.3))
    mundo.ahora = AHORA
    mundo.correr()
    assert len(mundo.gh.avisos) == 2
    mundo.recs[V].append(_rec(_t(0, "08:00"), 3.5))      # con dos issues manda lo último visto, no lo primero
    mundo.correr()
    assert len(mundo.gh.avisos) == 2


def test_los_dias_son_fechas_utc_y_no_bloques_de_24_horas(mundo):
    mundo.recs[V] += [_rec(_t(7, "00:10"), 5.0), _rec(_t(0, "11:00"), 3.0)]      # 7,45 días, pero 6 días completos entre medio
    mundo.correr()
    assert not [i for i in mundo.gh.avisos if "3 MW" in i["title"]]


def test_sin_poder_leer_los_issues_no_crea_y_queda_en_rojo(mundo):
    mundo.recs[V].append(_rec(_t(0), 2.4))
    mundo.gh.falla_lista = True
    with pytest.raises(RuntimeError):
        mundo.correr()
    assert mundo.gh.issues == []


def test_un_issue_con_la_marca_borrada_no_repite(mundo):
    mundo.recs[V].append(_rec(_t(0), 2.4))
    mundo.correr()
    mundo.gh.issues[0]["body"] = "editado a mano"
    r = mundo.correr()
    assert len(mundo.gh.avisos) == 1 and r["codigo"] == 0


def test_un_record_con_fecha_futura_no_congela_los_avisos(mundo):
    mundo.recs[V] += [_rec(AHORA + timedelta(days=30), 9.0), _rec(_t(0), 2.4)]
    mundo.correr()
    assert len(mundo.gh.avisos) == 1 and "2,4 MW" in mundo.gh.avisos[0]["title"]


def test_un_record_futuro_ni_avisa_ni_tapa_un_apagon(mundo):
    """Del mismo día, unas horas después de ahora: no es una medida, y no puede hacer pasar por al día a un volcán atrasado."""
    mundo.recs[V] = [r for r in mundo.recs[V] if r["datetime_utc"] < _t(2).strftime("%Y-%m-%d")]
    mundo.recs[V] += [_rec(AHORA + timedelta(hours=8), 9.0, s) for s in ("VIIRS_NOAA20", "VIIRS_NOAA20_750")]
    r = mundo.correr()
    assert mundo.gh.avisos == [] and r["ciegos"] == [V]


def test_una_pasada_que_llega_tarde_avisa_y_lo_dice(mundo):
    mundo.recs[V].append(_rec(_t(3), 2.4))
    mundo.correr()
    assert len(mundo.gh.avisos) == 1 and "hace 3 días" in mundo.gh.avisos[0]["body"]


# ------------------------------------------------------------------ qué dice de MIROVA
@pytest.mark.parametrize("filas,dice", [
    ([], "pendiente"), (None, "no se pudo consultar"),
    ([_fila(_t(0), 2.2)], "también la publicó, con 2,2 MW"),
    ([_fila(_t(0), 0.0, "RUTINA")], "miró esa pasada y no publicó"),
    ([_fila(_t(0), 3.0, "FALSO_POSITIVO")], "lejos del cráter"),
    ([_fila(_t(0), 2.0, "ALERTA_SIN_GEOMETRIA_OCR", source="OCR")], "sin distancia"),
    ([_fila(_t(0), 2.2, b="MODIS")], "pendiente"),
    ([_fila(_t(0) + timedelta(minutes=50), 2.2)], "pendiente")])      # la pasada siguiente del otro satélite
def test_mirova_en_la_misma_pasada_y_sensor(mundo, filas, dice):
    mundo.recs[V].append(_rec(_t(0), 2.4))
    mundo.filas = filas
    mundo.correr()
    assert dice in mundo.gh.avisos[0]["body"]


def test_cuando_mirova_confirma_se_corrige_el_mismo_issue(mundo):
    mundo.recs[V].append(_rec(_t(0), 2.4))
    mundo.correr()
    mundo.filas = [_fila(_t(0), 2.2)]
    mundo.correr()
    antes = len(mundo.gh.log)
    mundo.correr()
    assert len(mundo.gh.avisos) == 1 and "también la publicó" in mundo.gh.avisos[0]["body"]
    assert "2,4 MW" in mundo.gh.avisos[0]["body"] and len(mundo.gh.log) == antes    # sin cambios no edita


def test_pendiente_no_es_para_siempre(mundo):
    mundo.recs[V].append(_rec(_t(0), 2.4))
    mundo.correr()
    mundo.ahora = AHORA + timedelta(hours=50)
    mundo.correr()
    assert "no tiene esa pasada" in mundo.gh.avisos[0]["body"]


# ------------------------------------------------------------------ sin datos no es calma
def _solo(recs, hasta):
    return [r for r in recs if datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC) <= hasta]


@pytest.mark.parametrize("romper,dice", [
    (lambda rs: None, "no se pudo leer"),
    (lambda rs: "", "no se pudo leer"),
    (lambda rs: '{"records": [{"datetime', "no se pudo leer"),
    (lambda rs: "[]", "no se pudo leer"),
    (lambda rs: [], "sin ninguna medida"),
    (lambda rs: _solo(rs, _t(2)), "última medida VIIRS 375 m"),
    (lambda rs: [r for r in rs if r["sensor"] != "VIIRS_NOAA20"], "VIIRS 375 m"),
    (lambda rs: [r for r in rs if r["sensor"] != "VIIRS_NOAA20_750"], "VIIRS 750 m"),
    (lambda rs: [{**r, "vrp_mw": float("nan")} for r in rs], "ilegibles"),
    (lambda rs: [{**r, "diag_codigo_mirova": {"motivo_vacio": "sunglint"}} for r in rs], "sin ninguna medida"),
], ids=["falta", "vacio", "cortado", "otra_forma", "sin_records", "atrasado", "sin_375", "sin_750", "nan", "sin_escena"])
def test_un_volcan_sin_datos_se_dice(mundo, romper, dice):
    mundo.recs[V] = romper(mundo.recs[V])
    mundo.recs["Lascar"].append(_rec(_t(0), 4.0))
    r = mundo.correr()
    assert len(mundo.gh.ciegos) == 1 and "Villarrica" in mundo.gh.ciegos[0]["body"] and dice in mundo.gh.ciegos[0]["body"]
    assert "no significa calma" in mundo.gh.ciegos[0]["body"]
    assert len(mundo.gh.avisos) == 1 and "Lascar" in mundo.gh.avisos[0]["title"].replace("á", "a")   # los demás siguen avisando
    assert "al avisar:** Villarrica" in mundo.gh.avisos[0]["body"]         # y el aviso dice de quién no hay datos
    assert "sin datos" in r["resumen"] and "calma" not in r["resumen"].replace("no significa calma", "")


def test_modis_solo_no_deja_ciego_pero_se_dice(mundo):
    for v in mundo.recs:
        mundo.recs[v] = [r for r in mundo.recs[v] if r["sensor"] != "MODIS_AQUA"]
    r = mundo.correr()
    assert mundo.gh.ciegos == [] and "MODIS" in r["resumen"]


def test_el_issue_sin_datos_es_uno_y_se_cierra_solo(mundo):
    sanos = mundo.recs[V]
    mundo.recs[V] = None
    mundo.correr()
    mundo.correr()
    mundo.recs["Lascar"], lascar = None, mundo.recs["Lascar"]
    mundo.correr()
    assert len(mundo.gh.ciegos) == 1 and "Láscar" in mundo.gh.ciegos[0]["body"]
    mundo.recs[V], mundo.recs["Lascar"] = sanos, lascar
    mundo.correr()
    assert mundo.gh.ciegos[0]["state"] == "CLOSED"
    mundo.recs[V] = None
    mundo.correr()
    assert len(mundo.gh.ciegos) == 2


def test_todo_sano_y_sin_calor_no_escribe_nada(mundo):
    r = mundo.correr()
    assert mundo.gh.issues == [] and r["codigo"] == 0 and "11 de 11 volcanes con datos al día" in r["resumen"]


def test_en_seco_no_escribe(mundo):
    mundo.recs[V].append(_rec(_t(0), 2.4))
    r = mundo.correr(en_seco=True)
    assert mundo.gh.issues == [] and "Villarrica" in r["resumen"]


# ------------------------------------------------------------------ fallas a medias (verificador de #1443)
def test_dos_novedades_y_falla_la_segunda_se_reintenta(mundo):
    mundo.recs[V] += [_rec(_t(9), 2.4), _rec(_t(0), 3.3)]
    mundo.gh.falla_crear = lambda t: "3,3 MW" in t
    r = mundo.correr(encendido=_t(20))
    assert r["codigo"] == 1 and "FALLA" in r["resumen"] and len(mundo.gh.avisos) == len(r["avisados"]) == 1
    mundo.gh.falla_crear = lambda t: False
    assert mundo.correr(encendido=_t(20))["codigo"] == 0
    assert ["2,4 MW" in mundo.gh.avisos[0]["title"], "3,3 MW" in mundo.gh.avisos[1]["title"], len(mundo.gh.avisos)] == [True, True, 2]


def test_si_falla_la_primera_novedad_no_se_salta_ni_se_da_por_vista(mundo):
    """Con un issue anterior: si no se pudo crear la novedad de hace 9 días, la de hoy espera y el issue viejo no avanza."""
    mundo.recs[V].append(_rec(_t(20), 2.1))
    mundo.ahora = _t(20, "12:00")
    mundo.correr(encendido=_t(30))
    mundo.recs[V] += [_rec(_t(9), 2.4), _rec(_t(0), 3.3)]
    mundo.ahora = AHORA
    mundo.gh.falla_crear = lambda t: "2,4 MW" in t
    assert mundo.correr()["codigo"] == 1 and len(mundo.gh.avisos) == 1
    mundo.gh.falla_crear = lambda t: False
    mundo.correr()
    assert [i["title"].split("Villarrica, ")[1][:6] for i in mundo.gh.avisos] == ["2,1 MW", "2,4 MW", "3,3 MW"]


def test_una_falla_en_un_volcan_no_calla_a_los_demas(mundo):
    mundo.recs["Lascar"].append(_rec(_t(0), 4.0))
    mundo.correr()
    mundo.filas = [{**_fila(_t(0), 4.1), "volcano": "Lascar"}]          # obliga a corregir el issue de Láscar
    mundo.recs[V].append(_rec(_t(0), 9.0))
    mundo.recs["Isluga"] = None
    mundo.gh.falla_editar = lambda n: True
    r = mundo.correr()
    assert r["codigo"] == 1 and len(mundo.gh.ciegos) == 1 and "Villarrica, 9 MW" in mundo.gh.avisos[1]["title"]
    mundo.recs["Llaima"].append(_rec(_t(0), 5.0))
    mundo.gh.falla_crear = lambda t: "Llaima" in t
    mundo.recs["Copahue"].append(_rec(_t(0), 6.0))                      # Copahue va después de Llaima en la lista
    assert mundo.correr()["codigo"] == 1 and "Copahue, 6 MW" in mundo.gh.avisos[-1]["title"]


@pytest.mark.parametrize("despues", ["sin_tabla", "dos_meses"])
def test_lo_que_mirova_ya_dijo_no_se_borra(mundo, despues):
    mundo.recs[V].append(_rec(_t(0), 2.4))
    mundo.filas = [_fila(_t(0), 2.2)]
    mundo.correr()
    mundo.filas = None if despues == "sin_tabla" else []
    mundo.ahora = AHORA if despues == "sin_tabla" else AHORA + timedelta(days=62)
    mundo.correr()
    assert "también la publicó, con 2,2 MW" in mundo.gh.avisos[0]["body"]


# ------------------------------------------------------------------ apagones largos
def test_tras_un_apagon_largo_avisa_aunque_la_actividad_lleve_semanas(mundo):
    """El flujo estuvo detenido 20 días; un volcán sin issue previo se activó hace 15 y sigue: avisa una vez y dice que llegó tarde."""
    mundo.recs[V] += [_rec(_t(d), 8.0) for d in range(0, 16)]
    mundo.correr(encendido=_t(40))
    assert len(mundo.gh.avisos) == 1 and "hace 15 días" in mundo.gh.avisos[0]["body"]


def test_un_hueco_de_datos_no_se_cuenta_como_silencio_comprobado(mundo):
    mundo.recs[V] = [r for r in mundo.recs[V] if r["datetime_utc"] < _t(20).strftime("%Y-%m-%d")]
    mundo.recs[V] += [_rec(_t(20), 5.0), _rec(_t(0), 5.0), _rec(_t(0), 0.0, "VIIRS_NOAA20_750")]
    mundo.correr()
    c = mundo.gh.avisos[0]["body"]
    assert "que vemos en 19 días" in c and "En 19 de esos días no hubo ninguna medida VIIRS" in c


def test_sin_huecos_no_habla_de_huecos(mundo):
    mundo.recs[V].append(_rec(_t(0), 2.4))
    mundo.correr()
    assert "no hubo ninguna medida" not in mundo.gh.avisos[0]["body"]


def test_un_segundo_volcan_sin_datos_se_dice_con_un_comentario(mundo):
    mundo.recs[V] = None
    mundo.correr()
    mundo.recs["Lascar"] = None
    mundo.correr()
    mundo.correr()
    mundo.gh.falla_editar = lambda n: True
    mundo.recs["Isluga"] = None
    for _ in range(3):              # si no se pudo corregir el issue, no comenta lo mismo en cada corrida (N2)
        assert mundo.correr()["codigo"] == 1
    assert [t for q, t in mundo.gh.log if q == "comentar"] == [f"También sin datos al día: Láscar. {at.NO_CALMA}"]


@pytest.mark.parametrize("malo,ciego", [
    ({"datetime_utc": "2026-10-30 6:00"}, False), ({"datetime_utc": "2026-12-20 6:00"}, True), ({"datetime_utc": None}, True),
    ({"datetime_utc": "2026-12-20 06:00", "sensor": "VIIRS_NOAA20", "primary_cluster": [1]}, True), (None, True),
    ({"datetime_utc": "2026-12-20 06:00", "sensor": "VIIRS_NOAA20", "anomaly_pixels": [1]}, True)])
def test_records_raros_no_tumban_la_corrida(mundo, malo, ciego):
    mundo.recs[V].append(malo)
    r = mundo.correr()
    assert (r["ciegos"] == [V]) is ciego


@pytest.mark.parametrize("horas,ciego", [(23, False), (25, True)])
@pytest.mark.parametrize("falta", ["VIIRS_NOAA20", "VIIRS_NOAA20_750"])
def test_el_plazo_sin_medidas_es_24_h(mundo, horas, ciego, falta):
    corte = (AHORA - timedelta(hours=horas)).strftime("%Y-%m-%d %H:%M")
    mundo.recs[V] = [r for r in mundo.recs[V] if r["sensor"] != falta or r["datetime_utc"] < corte]
    mundo.recs[V].append(_rec(AHORA - timedelta(hours=horas), sensor=falta))
    assert (mundo.correr()["ciegos"] == [V]) is ciego


def test_en_seco_tampoco_dice_sin_datos(mundo):
    mundo.recs[V] = None
    mundo.correr(en_seco=True)
    assert mundo.gh.issues == []


# ------------------------------------------------------------------ el GitHub real y la referencia
def test_la_lista_no_usa_la_busqueda_y_trae_los_cerrados(monkeypatch):
    """`gh issue list --label` pasa por el índice de búsqueda, que se atrasa. La API REST no, y se pide paginada."""
    vistos = []

    class R:
        returncode, stderr = 0, ""
        stdout = '{"number":2,"title":"a","body":null,"state":"closed"}\n{"number":1,"title":"b","body":"x","state":"open"}\n'
    monkeypatch.setattr(at.subprocess, "run", lambda a, **k: vistos.append((a, k.get("input"))) or R)
    assert [i["number"] for i in at.GitHub().listar("aviso-turno")] == [2, 1]
    a = vistos[0][0]
    assert a[:3] == ["gh", "api", "--paginate"] and "labels=aviso-turno&state=all" in a[3] and "search" not in " ".join(a)
    at.GitHub().crear("t", "c", "e")
    assert vistos[1] == (["gh", "issue", "create", "--title", "t", "--label", "e", "--body-file", "-"], "c")
    R.returncode = 1
    with pytest.raises(RuntimeError):
        at.GitHub().listar("aviso-turno")


def test_una_referencia_atrasada_no_sirve_para_decir_pendiente(monkeypatch):
    import referencia_mirova_unificada as rmu
    for dias, sirve in ((1, True), (3, False)):
        monkeypatch.setattr(rmu, "cargar_referencia_unificada", lambda d=dias: [_fila(_t(d), 0.0, "RUTINA")])
        assert (at.filas_mirova(AHORA) is not None) is sirve


# ------------------------------------------------------------------ el flujo
WF = RAIZ / ".github" / "workflows" / "aviso-turno.yml"


def test_el_flujo_corre_tras_el_nrt_y_solo_escribe_issues():
    y = yaml.safe_load(WF.read_text(encoding="utf-8"))
    nrt = yaml.safe_load((WF.parent / "nrt.yml").read_text(encoding="utf-8"))["name"]
    assert "on" in y and y["on"]["workflow_run"]["workflows"] == [nrt] and y["on"]["workflow_run"]["branches"] == ["main"]
    assert y["permissions"] == {"contents": "read", "issues": "write"} and y["concurrency"]["cancel-in-progress"] is False
    texto = WF.read_text(encoding="utf-8")
    assert "git push" not in texto and "secrets." not in texto and "assignee" not in texto
    pasos = y["jobs"]["aviso"]["steps"]
    bajados = pasos[0]["with"]["sparse-checkout"].split()
    assert {"scripts", "pipeline", "frontend", "data/mirova_equivalent", "data/mirova_reference"} <= set(bajados)
    assert pasos[0]["with"]["ref"] == "main"
    aviso = next(p for p in pasos if p.get("name") == "Aviso")
    assert "set -o pipefail" in aviso["run"] and aviso["timeout-minutes"] < y["jobs"]["aviso"]["timeout-minutes"]
    assert aviso["env"]["EN_SECO"] == "${{ github.event_name == 'workflow_dispatch' && inputs.en_seco && '--en-seco' || '' }}"
    assert y["jobs"]["aviso"]["env"]["GH_REPO"] and texto.count(".author.is_bot") == 2      # un issue ajeno no tapa la caída
    import perdidas_aceptadas as pa
    assert {Path(f).parent.relative_to(RAIZ).as_posix() for f in pa.FUENTES} <= set(bajados)
    falla = pasos[-1]
    assert pasos[-2]["name"].startswith("Cerrar") and "if" not in pasos[-2]      # sólo tras una corrida que terminó bien
    assert falla["if"] == "failure()" and "no significa calma" in falla["run"]


def test_esta_en_la_vigilancia_de_cadencia():
    js = (RAIZ / "scripts" / "nrt_monitor_decision.js").read_text(encoding="utf-8")
    assert "wf: 'aviso-turno.yml'" in js
    assert "aviso-turno.yml sin corrida" in (RAIZ / "docs/audit_s142/CRON_EXTERNO_PASO_A_PASO.md").read_text(encoding="utf-8")
