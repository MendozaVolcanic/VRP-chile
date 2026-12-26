# -*- coding: utf-8 -*-
"""S219: una pasada juzgada mal escrita se SALTA con aviso; la vigilancia ya no cae entera (decisión 11 del bloque
S219, Nicolás, 2026-12-11; gravedad 1).

EL FENÓMENO. Las pasadas que una persona ya decidió no perseguir (pérdidas aceptadas) se anotan en el JSON de pasadas
juzgadas de cada vigilancia. Hasta S218 el lector de las vigilancias (`vigilancia_sombra.leer_juzgadas`) hacía
`raise ValueError` ante UNA entrada mal escrita (volcán, sensor o fecha inválidos, VRP no válido, sin `protegida`, o
una pasada anotada dos veces con decisiones distintas): la vigilancia entera caía y quedaba ciega para TODOS los
volcanes hasta que alguien corrigiera el JSON. El registro del audit (`perdidas_aceptadas.aceptadas_con_avisos`) en
cambio nunca lanzaba: no aceptaba la entrada mala y avisaba.

EL ARREGLO. La vigilancia salta la entrada mala: no la acepta (esa pasada vuelve a poder disparar, el lado seguro: más
avisos, no menos), sigue leyendo las demás y deja el aviso en `juzgadas_saltadas` del JSON de salida. El workflow de
cada guardia (MODIS, VIIRS 375 y 750) abre con eso un issue propio («juzgada mal escrita»), con cualquier veredicto,
para que una persona corrija la entrada; la sombra de K, retirada en S196, lo imprime en el log de su corrida a mano. Una pasada anotada dos veces con decisiones distintas sigue sin aceptarse ninguna de sus
anotaciones (`pa.misma_decision`, la misma regla del audit). Lo que NO cambia: un archivo ilegible entero (JSON roto,
sin lista `pasadas`) sigue haciendo caer el script, porque ahí no hay ninguna entrada que leer.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código de antes? Sí: con main (af65bac47) el lector lanza
ValueError en cada caso de abajo y `evaluar` no termina (línea base roja en
D:/vrp-trabajo/temporales/s219/perdidas_aviso/). (2) ¿Y si no hubiera nada malo? Los tres archivos reales no dejan
ningún aviso y una entrada buena sigue callando su pasada.
"""
import json
import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import scripts.perdidas_aceptadas as pa  # noqa: E402
import scripts.vigilancia_guardia_viirs as vv  # noqa: E402
import scripts.vigilancia_sombra as vs  # noqa: E402

# La instancia de la guardia de MODIS que parchea el fixture `poner` de S185 (vv importa vigilancia_guardia_modis sin el
# prefijo scripts., que es otro objeto módulo).
vg = vv.vg
from test_vigilancia_plazo_y_nulo_s185 import ENCENDIDO, _caso, poner  # noqa: E402,F401  (fixture `poner`)
from test_vigilancia_sombra_s156 import _caso_pcc, insumos  # noqa: E402,F401  (fixture `insumos`)

# Los lectores reales, tomados antes de que los fixtures los reemplacen por `lambda *a: {}`.
LEER_VS, LEER_VG, LEER_VV = vs.leer_juzgadas, vg.leer_juzgadas, vv.leer_juzgadas

PCC = ("PuyehueCordonCaulle", "VIIRS750", "2026-10-10 05:54")
CHAITEN = ("Chaiten", "MODIS", "2026-11-19 02:30")
WF = ROOT / ".github" / "workflows" / "_archive"


def _fila(volcano, sensor, fecha, vrp, protegida=True, motivo="x #1"):
    return {"volcano": volcano, "sensor": sensor, "fecha_utc": fecha, "vrp_mirova_mw": vrp, "protegida": protegida,
            "decision": "d", "quien": "q", "fecha_decision": "2026-12-11", "evidencia": "e", "motivo_audit": motivo}


def _archivo(tmp_path, pasadas, nombre="j.json"):
    p = tmp_path / nombre
    p.write_text(json.dumps({"pasadas": pasadas}, ensure_ascii=False), encoding="utf-8")
    return str(p)


def _sin(campo):
    f = _fila(*CHAITEN, 1.07)
    del f[campo]
    return f


MALAS = {
    "volcan_desconocido": dict(_fila(*CHAITEN, 1.07), volcano="Puyehue"),
    "volcan_vacio": dict(_fila(*CHAITEN, 1.07), volcano=""),
    "sensor": dict(_fila(*CHAITEN, 1.07), sensor="VIIRS"),
    "fecha_con_T": dict(_fila(*CHAITEN, 1.07), fecha_utc="2026-11-19T02:30"),
    "fecha_imposible": dict(_fila(*CHAITEN, 1.07), fecha_utc="2026-99-99 88:77"),
    "vrp_infinito": _fila(*CHAITEN, float("inf")),
    "vrp_nan": _fila(*CHAITEN, float("nan")),
    "vrp_negativo": _fila(*CHAITEN, -1.0),
    "vrp_400_digitos": _fila(*CHAITEN, 10 ** 400),
    "vrp_texto": _fila(*CHAITEN, "1.07"),
    "sin_vrp": _sin("vrp_mirova_mw"),
    "sin_protegida": _sin("protegida"),
    "protegida_texto": dict(_fila(*CHAITEN, 1.07), protegida="true"),
    "no_es_objeto": "Chaiten MODIS 2026-11-19 02:30",
}


# ------------------------------------------------------------------ el lector: salta la mala, lee la buena
@pytest.mark.parametrize("mala", list(MALAS.values()), ids=list(MALAS))
@pytest.mark.parametrize("orden", ["mala_primero", "buena_primero"])
def test_una_entrada_mala_se_salta_con_aviso_y_la_buena_se_lee(tmp_path, mala, orden):
    filas = [mala, _fila(*PCC, 1.19)]
    if orden == "buena_primero":
        filas.reverse()
    f = _archivo(tmp_path, filas)
    saltadas = []
    juz = vs.leer_juzgadas(f, saltadas)          # antes: ValueError y la vigilancia entera caía
    assert list(juz) == [PCC] and juz[PCC]["vrp_mirova_mw"] == 1.19
    assert len(saltadas) == 1, saltadas
    assert f in saltadas[0] and "no se acepta" in saltadas[0]


def test_la_entrada_mala_no_se_acepta_aunque_su_clave_sea_legible(tmp_path):
    """Lado seguro: un VRP infinito o sin `protegida` no tapa la pasada; esa pasada vuelve a poder disparar."""
    for mala in (MALAS["vrp_infinito"], MALAS["sin_protegida"], MALAS["vrp_negativo"]):
        saltadas = []
        assert vs.leer_juzgadas(_archivo(tmp_path, [mala]), saltadas) == {} and len(saltadas) == 1
        pasada = {"volcano": CHAITEN[0], "sensor": CHAITEN[1], "fecha_utc": CHAITEN[2], "vrp_mirova_mw": 1.07,
                  "protegida": True}
        assert not vs.juzgada(pasada, vs.leer_juzgadas(_archivo(tmp_path, [mala]), []))


def test_sin_lista_de_saltadas_no_cae_y_lo_imprime(tmp_path, capsys):
    """Un llamador que no pide la lista igual ve el aviso en el log: nunca se salta en silencio."""
    f = _archivo(tmp_path, [MALAS["sensor"], _fila(*PCC, 1.19)])
    assert list(vs.leer_juzgadas(f)) == [PCC]
    salida = capsys.readouterr().out
    assert "AVISO" in salida and "no se acepta" in salida


@pytest.mark.parametrize("modulo", [vg, vv], ids=["guardia_modis", "guardia_viirs"])
def test_los_lectores_de_las_guardias_pasan_la_lista(tmp_path, modulo):
    f = _archivo(tmp_path, [MALAS["fecha_imposible"], _fila(*PCC, 1.19)])
    saltadas = []
    assert list({vg: LEER_VG, vv: LEER_VV}[modulo](f, saltadas)) == [PCC] and len(saltadas) == 1


# ------------------------------------------------------------------ duplicados: misma regla que el audit
@pytest.mark.parametrize("campo,valor", [("vrp_mirova_mw", 50.0), ("motivo_audit", "otro #2"), ("protegida", False)],
                         ids=["vrp", "motivo", "protegida"])
def test_pasada_repetida_que_discrepa_no_se_acepta_ninguna_y_no_cae(tmp_path, campo, valor):
    f = _archivo(tmp_path, [_fila(*PCC, 1.0), dict(_fila(*PCC, 1.0), **{campo: valor}), _fila(*CHAITEN, 1.07)])
    saltadas = []
    juz = vs.leer_juzgadas(f, saltadas)
    assert list(juz) == [CHAITEN], "ninguna anotación de la pasada ambigua se acepta; la otra pasada sí"
    assert len(saltadas) == 1 and "dos veces" in saltadas[0] and "no se acepta" in saltadas[0]
    # la misma respuesta que el audit
    assert set(pa.aceptadas_con_avisos([f])[1]) == set(juz)


@pytest.mark.parametrize("tercera", [1.0, 50.0, 7.0], ids=["igual_a_la_primera", "igual_a_la_segunda", "otra"])
def test_una_tercera_anotacion_no_rehabilita_la_ambigua(tmp_path, tercera):
    f = _archivo(tmp_path, [_fila(*PCC, 1.0), _fila(*PCC, 50.0), _fila(*PCC, tercera)])
    saltadas = []
    assert vs.leer_juzgadas(f, saltadas) == {} and len(saltadas) == 1


def test_duplicado_identico_se_lee_una_vez_sin_aviso(tmp_path):
    f = _archivo(tmp_path, [_fila(*PCC, 1.19), _fila(*PCC, 1.19)])
    saltadas = []
    assert list(vs.leer_juzgadas(f, saltadas)) == [PCC] and saltadas == []


def test_una_anotacion_mala_no_vuelve_ambigua_a_la_buena(tmp_path):
    """Como en el audit: con el infinito fuera, la otra anotación de la pasada queda sola y se acepta."""
    f = _archivo(tmp_path, [_fila(*PCC, float("inf")), _fila(*PCC, 1.19)])
    saltadas = []
    assert list(vs.leer_juzgadas(f, saltadas)) == [PCC] and len(saltadas) == 1 and "dos veces" not in saltadas[0]


# ------------------------------------------------------------------ lo que no cambia
def test_un_archivo_ilegible_sigue_haciendo_caer(tmp_path):
    malo = tmp_path / "malo.json"
    malo.write_text("{no es json", encoding="utf-8")
    with pytest.raises(ValueError):
        vs.leer_juzgadas(str(malo), [])
    sin_lista = tmp_path / "sin_lista.json"
    sin_lista.write_text(json.dumps({"pasadas": {"a": 1}}), encoding="utf-8")
    with pytest.raises(ValueError):
        vs.leer_juzgadas(str(sin_lista), [])


@pytest.mark.parametrize("ruta", pa.FUENTES, ids=["sombra_k", "guardia_modis", "guardia_viirs"])
def test_control_los_archivos_reales_no_dejan_avisos(ruta):
    saltadas = []
    vs.leer_juzgadas(ruta, saltadas)
    assert saltadas == [], saltadas


# ------------------------------------------------------------------ evaluar(): la vigilancia no cae y lo informa
def _juzgada_chillan(sensor):
    return _fila("NevadosDeChillan", sensor, "2026-11-12 07:20", 2.18)


@pytest.mark.parametrize("sensor", ["MODIS", "VIIRS375", "VIIRS750"])
def test_evaluar_de_las_guardias_salta_la_mala_y_aplica_la_buena(poner, monkeypatch, tmp_path, sensor):
    filas, prod, guardia = _caso(sensor, "2026-10-20", "2026-11-11")
    next(r for r in prod if r["vol"] == "NevadosDeChillan" and r["pub"])["pub"] = False   # producción calla la protegida
    poner(filas, prod, guardia, sensor=sensor, enc=ENCENDIDO[sensor])
    mod = vg if sensor == "MODIS" else vv
    monkeypatch.setattr(mod, "leer_juzgadas", LEER_VG if mod is vg else LEER_VV)

    def evaluar(pasadas):
        monkeypatch.setattr(mod, "JUZGADAS", _archivo(tmp_path, pasadas))
        if mod is vg:
            return vg.evaluar("2026-11-20")
        return vv.evaluar("2026-11-20", {"VIIRS375": "v375", "VIIRS750": "v750"}[sensor])

    sin_juzgar = evaluar([])
    assert sin_juzgar["veredicto"] != "VERDE" and sin_juzgar["juzgadas_saltadas"] == []   # el instrumento puede disparar
    out = evaluar([MALAS["sensor"], _juzgada_chillan(sensor)])
    assert out["veredicto"] == "VERDE", (out["veredicto"], out.get("avisos"))
    assert [p["fecha_utc"] for p in out["juzgadas"]] == ["2026-11-12 07:20"]
    assert len(out["juzgadas_saltadas"]) == 1 and "no se acepta" in out["juzgadas_saltadas"][0]
    # la juzgada de esa misma pasada, mal escrita, no la tapa: vuelve a disparar como sin juzgar
    out = evaluar([dict(_juzgada_chillan(sensor), vrp_mirova_mw=float("inf"))])
    assert out["veredicto"] == sin_juzgar["veredicto"] and len(out["juzgadas_saltadas"]) == 1


def test_evaluar_de_la_sombra_salta_la_mala_y_aplica_la_buena(insumos, monkeypatch, tmp_path):
    insumos(*_caso_pcc())
    monkeypatch.setattr(vs, "leer_juzgadas", LEER_VS)
    monkeypatch.setattr(vs, "JUZGADAS", _archivo(tmp_path, [MALAS["fecha_imposible"], _fila(*PCC, 1.19)]))
    out = vs.evaluar("2026-10-23")
    assert out["veredicto"] == "VERDE" and [p["fecha_utc"] for p in out["juzgadas"]] == [PCC[2]]
    assert len(out["juzgadas_saltadas"]) == 1


@pytest.mark.parametrize("modulo,args", [(vg, ()), (vv, ())], ids=["modis", "viirs"])
def test_imprimir_muestra_la_saltada(modulo, args, capsys):
    out = {"veredicto": "VERDE", "sensor": "VIIRS375", "juzgadas_saltadas": ["entrada inválida en j.json, no se acepta"]}
    modulo.imprimir(out)
    assert "JUZGADA SALTADA" in capsys.readouterr().out


def test_imprimir_de_la_sombra_muestra_la_saltada(capsys):
    vs.imprimir({"veredicto": "VERDE", "juzgadas_saltadas": ["entrada inválida en j.json, no se acepta"]})
    assert "JUZGADA SALTADA" in capsys.readouterr().out


# ------------------------------------------------------------------ el workflow abre el issue (lo ve un humano)
CASOS_WF = [("vigilancia-guardia-modis.yml", 'abrir "Guardia K de MODIS: juzgada mal escrita"',
             "data/audit_continuous/guardia_modis_latest.json"),
            ("vigilancia-guardia-viirs.yml", 'abrir "Guardia K de $ETIQUETA: juzgada mal escrita"',
             "data/audit_continuous/guardia_v375_latest.json")]
# La sombra de K (vigilancia-sombra.yml) está retirada desde S196: sin cron ni workflow_run, sólo corrida a mano, y su
# lógica la congela tests/test_vigilancia_guardia_modis_s172.py::test_no_modifica_la_vigilancia_de_k. Su script deja
# la saltada en `juzgadas_saltadas` de sombra_latest.json y la imprime («JUZGADA SALTADA») para quien la lance a mano;
# su workflow no se toca.


def _paso_issue(nombre):
    pasos = yaml.safe_load((WF / nombre).read_text(encoding="utf-8"))["jobs"]["vigilar"]["steps"]
    return next(p for p in pasos if p.get("name") == "Open issue")["run"]


@pytest.mark.parametrize("nombre,titulo,latest", CASOS_WF, ids=["modis", "viirs"])
def test_el_workflow_abre_su_issue_fuera_del_case_del_veredicto(nombre, titulo, latest):
    """Con cualquier veredicto (VERDE incluido) y sin pasar por la rama de reversión."""
    run = _paso_issue(nombre)
    assert titulo in run, nombre
    assert run.index("esac") < run.index(titulo), f"{nombre}: el aviso va después del case del veredicto"
    tramo = run[run.index("esac"):run.index(titulo)]
    assert "juzgadas_saltadas" in tramo and "/tmp/saltadas.txt" in tramo, nombre
    assert "revert" not in run[run.index(titulo):].split("\n")[0].lower(), nombre


@pytest.mark.parametrize("nombre,titulo,latest", CASOS_WF, ids=["modis", "viirs"])
def test_el_bloque_del_workflow_lista_la_saltada(tmp_path, nombre, titulo, latest):
    """Se ejecuta el python del workflow sobre un JSON de salida: cada saltada sale como una línea del issue, y sin
    saltadas el archivo queda vacío (no se abre issue)."""
    run = _paso_issue(nombre)
    tramo = run[run.index("esac"):]
    inicio = tramo.index("<<'PY' > /tmp/saltadas.txt")
    codigo = textwrap.dedent(tramo[tramo.index("\n", inicio) + 1:tramo.index("\nPY", inicio)])
    destino = tmp_path / latest
    destino.parent.mkdir(parents=True)
    entorno = dict(os.environ, LATEST=latest, PYTHONIOENCODING="utf-8")
    for saltadas, esperado in ((["entrada inválida en j.json: 'x', no se acepta"], 1), ([], 0)):
        destino.write_text(json.dumps({"veredicto": "VERDE", "sensor": "VIIRS375", "juzgadas_saltadas": saltadas},
                                      ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-c", codigo], cwd=tmp_path, env=entorno, capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
        assert r.returncode == 0, r.stderr
        lineas = r.stdout.splitlines()
        assert len(lineas) == esperado and all("no se acepta" in x for x in lineas), r.stdout


# ------------------------------------------------------------------ el paso del workflow, ejecutado con bash
# Verificador de #1294 (H1, gravedad 2): las pruebas de arriba sólo miran cadenas y el python del paso; cambiar
# `if [ -s /tmp/saltadas.txt ]` por `-z` sobrevivía y el issue dejaba de abrirse con el CI verde. Aquí se ejecuta el
# `run` entero del paso «Open issue» con bash, un `gh` falso en el PATH que anota los títulos creados y un JSON de salida
# con y sin juzgadas saltadas. Sin un bash utilizable la prueba se SALTA con la razón escrita, nunca en silencio.
def _bash():
    b = shutil.which("bash")
    if b is None:
        return None, "no hay bash en el PATH: no se puede ejecutar el paso del workflow"
    if os.name == "nt" and "system32" in b.lower():
        return None, f"el bash del PATH es el de WSL ({b}), no un bash nativo: no se puede ejecutar el paso del workflow"
    return b, None


GH_FALSO = """#!/bin/bash
if [ "$1 $2" = "issue list" ]; then exit 0; fi
if [ "$1 $2" = "issue create" ]; then printf '%s\\n' "$4" >> "$GH_LOG"; exit 0; fi
if [ "$1 $2" = "issue comment" ]; then printf 'comenta %s\\n' "$3" >> "$GH_LOG"; exit 0; fi
echo "gh falso: llamada inesperada $*" >&2; exit 1
"""


@pytest.mark.parametrize("nombre,titulo,latest", CASOS_WF, ids=["modis", "viirs"])
def test_el_paso_del_workflow_abre_el_issue_solo_con_saltadas(tmp_path, nombre, titulo, latest):
    bash, razon = _bash()
    if bash is None:
        pytest.skip(razon)
    binario = tmp_path / "bin"
    binario.mkdir()
    for archivo, texto in (("gh", GH_FALSO),
                           ("python", f'#!/bin/bash\nexec "{Path(sys.executable).as_posix()}" "$@"\n')):
        (binario / archivo).write_text(texto, encoding="utf-8", newline="\n")
        (binario / archivo).chmod(0o755)
    temporal = tmp_path / "tmp"
    temporal.mkdir()
    # /tmp propio por prueba: otras sesiones pueden correr la misma prueba en la misma máquina
    run = _paso_issue(nombre).replace("/tmp/", temporal.as_posix() + "/")
    script = tmp_path / "paso.sh"
    script.write_text("set -e\n" + run, encoding="utf-8", newline="\n")   # GitHub corre `bash -e` sobre un archivo
    destino = tmp_path / latest
    destino.parent.mkdir(parents=True)
    log = tmp_path / "gh.log"
    entorno = dict(os.environ, OUTCOME="success", GH_TOKEN="falso", GH_LOG=log.as_posix(), SENSOR="v375",
                   LATEST=latest, REGLA="regla.md", JUZGADAS="juzgadas.json", PYTHONIOENCODING="utf-8",
                   GITHUB_SERVER_URL="https://github.com", GITHUB_REPOSITORY="x/y", GITHUB_RUN_ID="1",
                   PATH=str(binario) + os.pathsep + os.environ.get("PATH", ""))
    esperado = titulo.split('"')[1].replace("$ETIQUETA", "VIIRS 375")
    for saltadas, abre in ((["entrada inválida en j.json: 'x'; no se acepta"], True), ([], False)):
        if log.exists():
            log.unlink()
        destino.write_text(json.dumps({"veredicto": "VERDE", "sensor": "VIIRS375", "juzgadas_saltadas": saltadas},
                                      ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([bash, script.as_posix()], cwd=tmp_path, env=entorno, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
        assert r.returncode == 0, (r.stdout, r.stderr)
        creados = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        assert (len(creados) == 1 and creados[0].startswith(esperado + ": ")) if abre else creados == [], \
            (saltadas, creados, r.stdout, r.stderr)
