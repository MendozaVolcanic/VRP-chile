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

    def listar(self, etiqueta):
        if self.falla_lista:
            raise RuntimeError("gh: HTTP 502")
        return [copy.deepcopy(i) for i in self.issues if etiqueta in i["etiquetas"]]

    def crear(self, titulo, cuerpo, etiqueta):
        n = len(self.issues) + 1
        self.issues.append({"number": n, "title": titulo, "body": cuerpo, "state": "OPEN", "etiquetas": [etiqueta]})
        self.log.append(("crear", titulo))
        return n

    def editar(self, n, cuerpo):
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
    """Los 11 volcanes con 14 días sanos: VIIRS 375 y 750 cada 12 h y MODIS cada día, sin calor."""
    class M:
        gh, data, filas, ahora = GitHubFalso(), tmp_path / "data", [], AHORA

        def __init__(self):
            self.data.mkdir()
            self.recs = {v: [_rec(_t(d, h), sensor=s) for d in range(14) for h in ("05:30", "18:00")
                             for s in ("VIIRS_NOAA20", "VIIRS_NOAA20_750") if _t(d, h) < AHORA]
                         + [_rec(_t(d, "02:00"), sensor="MODIS_AQUA") for d in range(14)] for v in at.VOLCANES}

        def correr(self, **kw):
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
    mundo.correr()
    mundo.gh.issues[0]["state"] = "CLOSED"
    mundo.recs[V].append(_rec(_t(0), 3.3))
    mundo.ahora = AHORA
    mundo.correr()
    assert len(mundo.gh.avisos) == 2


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
    ([_fila(_t(0), 2.2, b="MODIS")], "pendiente")])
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
    assert "Villarrica" in mundo.gh.avisos[0]["body"]                      # y el aviso dice de quién no hay datos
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
    falla = pasos[-1]
    assert pasos[-2]["name"].startswith("Cerrar") and "if" not in pasos[-2]      # sólo tras una corrida que terminó bien
    assert falla["if"] == "failure()" and "no significa calma" in falla["run"]


def test_esta_en_la_vigilancia_de_cadencia():
    js = (RAIZ / "scripts" / "nrt_monitor_decision.js").read_text(encoding="utf-8")
    assert "wf: 'aviso-turno.yml'" in js
    assert "aviso-turno.yml sin corrida" in (RAIZ / "docs/audit_s142/CRON_EXTERNO_PASO_A_PASO.md").read_text(encoding="utf-8")
