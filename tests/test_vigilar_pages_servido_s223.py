# -*- coding: utf-8 -*-
"""S223: después de cada despliegue, el sitio publicado se compara con el artefacto que se subió.

POR QUÉ. El 2026-12-13 el despliegue 49152348836 terminó en verde y el sitio sirvió con HTTP 200 y 0 bytes seis
archivos .js (periodo.js entre ellos) aunque el artefacto los traía completos. index.html quedó en «Cargando datos»
y nada avisó. El redespliegue 49154364863 sólo cambió qué archivos salían vacíos (index.html, cobertura.js y JSON
del tablero, entre otros), de forma intermitente. `scripts/vigilar_pages_servido.py` revisa los archivos de primer
nivel (contenido idéntico) y los JSON del tablero (largo no cero) tras vencer la caché del CDN;
`.github/workflows/vigilancia-pages.yml` lo corre tras cada despliegue y abre un issue.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el incidente? Sí: un archivo servido vacío con HTTP 200 es
problema (periodo.js), también un JSON con largo 0, y también una falla intermitente que en cada pasada vacía otro
archivo. (2) ¿Podría dar verde sin mirar nada? No: un artefacto sin index.html o sin ningún .js de primer nivel es
«sin dato» (código 2), no verde, y no se baja nada. Todo sin red: la descarga se inyecta.
"""
import gzip
import hashlib
import io
import sys
import tarfile
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import vigilar_pages_servido as V  # noqa: E402

WF_VIGILANCIA = RAIZ / ".github" / "workflows" / "vigilancia-pages.yml"
WF_PAGES = RAIZ / ".github" / "workflows" / "pages-deploy.yml"

PERIODO = b"const Periodo = {};\n" * 50
INDEX = b"<html><script src='periodo.js'></script></html>"
LASCAR = b'{"records": []}'
JSON_LASCAR = "data/mirova_equivalent/Lascar_recent.json"


def _tar(tmp_path, miembros):
    """Arma un artifact.tar como el de actions/upload-pages-artifact (rutas con «./»)."""
    ruta = tmp_path / "artifact.tar"
    with tarfile.open(ruta, "w") as t:
        for nombre, datos in miembros.items():
            info = tarfile.TarInfo(nombre)
            info.size = len(datos)
            t.addfile(info, io.BytesIO(datos))
    return ruta


def _manifiesto():
    return {
        "index.html": V.huella(INDEX),
        "periodo.js": V.huella(PERIODO),
        JSON_LASCAR: V.huella(LASCAR, "no_vacio"),
    }


def _ok(datos):
    return {"status": 200, "cuerpo": datos, "error": None}


def _largo(n):
    return {"status": 200, "largo": n, "error": None}


def _sitio(series):
    """Descarga falsa: series[nombre] es una lista de respuestas por pasada (la última se repite)."""
    llamadas = []

    def bajar(nombre, tipo, intento):
        llamadas.append((nombre, tipo, intento))
        serie = series[nombre]
        return serie[min(intento, len(serie) - 1)]

    bajar.llamadas = llamadas
    return bajar


def _sano(**cambios):
    base = {"index.html": [_ok(INDEX)], "periodo.js": [_ok(PERIODO)], JSON_LASCAR: [_largo(len(LASCAR))]}
    base.update(cambios)
    return base


def _correr(series, intentos=4, espera_inicial_s=0.0):
    esperas = []
    bajar = _sitio(series)
    r = V.vigilar(_manifiesto(), bajar, intentos=intentos, espera_s=120, espera_inicial_s=espera_inicial_s,
                  dormir=esperas.append, log=lambda *_: None)
    return r, esperas, bajar


def test_manifiesto_toma_primer_nivel_completo_y_json_del_tablero_por_largo(tmp_path):
    ruta = _tar(tmp_path, {
        "./index.html": INDEX,
        "./periodo.js": PERIODO,
        "./estilo.css": b"body{}",
        "./" + JSON_LASCAR: LASCAR,
        "./data/mirova/Lascar.json": LASCAR,
        "./data/alerts/latest.json": LASCAR,
        "./data/cobertura/resumen.json": LASCAR,
        "./data/_c0_residuales/x.json": LASCAR,
        "./data/mirova_equivalent/sub/y.json": LASCAR,
        "./otra/index.html": b"<html></html>",
        "./experimental/index.html": b"<html></html>",   # S245: el laboratorio también se revisa
        "./latest_consolidado.csv": b"a,b\n",
    })
    m = V.manifiesto_desde_tar(ruta)
    assert sorted(m) == sorted(["index.html", "periodo.js", "estilo.css", "experimental/index.html", JSON_LASCAR, "data/mirova/Lascar.json",
                                "data/alerts/latest.json", "data/cobertura/resumen.json"])
    assert m["periodo.js"] == {"bytes": len(PERIODO), "sha256": hashlib.sha256(PERIODO).hexdigest(),
                               "tipo": "completo"}
    assert m[JSON_LASCAR] == {"bytes": len(LASCAR), "sha256": None, "tipo": "no_vacio"}


def test_incidente_archivo_vacio_con_http_200_es_problema():
    """periodo.js llega con 200 y 0 bytes en todas las pasadas."""
    r, esperas, _ = _correr(_sano(**{"periodo.js": [_ok(b"")]}), espera_inicial_s=660)
    assert r["estado"] == "mal"
    assert [p["archivo"] for p in r["problemas"]] == ["periodo.js"]
    assert "0 bytes" in r["problemas"][0]["detalle"]
    assert r["problemas"][0]["pasadas_mal"] == 4
    assert esperas == [660, 120, 120, 120], "espera la caché del CDN y agota las pasadas antes de alertar"
    assert V.codigo_salida(r) == 1


def test_json_del_tablero_con_largo_cero_es_problema():
    r, _, _ = _correr(_sano(**{JSON_LASCAR: [_largo(0)]}))
    assert r["estado"] == "mal"
    assert [p["archivo"] for p in r["problemas"]] == [JSON_LASCAR]


def test_falla_intermitente_no_pasa_por_verde():
    """Lo observado a las 19:52 y 19:53 UTC: cada pedido vacía otro juego de archivos.

    Cada archivo sale bien en alguna pasada, pero nunca hay dos pasadas seguidas limpias.
    """
    r, _, _ = _correr(_sano(**{
        "index.html": [_ok(b""), _ok(INDEX)],
        "periodo.js": [_ok(PERIODO), _ok(b""), _ok(PERIODO), _ok(b"")],
    }))
    assert r["estado"] == "mal"
    assert {p["archivo"] for p in r["problemas"]} == {"periodo.js"}
    # index.html falló sólo en la primera pasada: fuera de las últimas tres, no se informa.


def test_archivo_vacio_tambien_en_el_artefacto_no_alerta():
    m = _manifiesto()
    m["vacio.js"] = V.huella(b"")
    bajar = _sitio(_sano(**{"vacio.js": [_ok(b"")]}))
    r = V.vigilar(m, bajar, intentos=3, espera_s=1, dormir=lambda s: None, log=lambda *_: None)
    assert r["estado"] == "ok"


def test_excepcion_inesperada_es_sin_dato_no_alerta(monkeypatch):
    """Un error del script no puede abrir un issue de «Pages sirve mal»: sale con 2, como sin dato."""
    def revienta(argv=None):
        raise RuntimeError("falla interna")
    monkeypatch.setattr(V, "main", revienta)
    assert V._main_seguro() == 2  # noqa: SLF001


def test_cache_vieja_que_se_renueva_no_alerta():
    """Una pasada con la versión anterior y después dos limpias seguidas: ok, sin agotar las pasadas."""
    viejo = b"const Periodo = {viejo: 1};\n"
    r, esperas, bajar = _correr(_sano(**{"periodo.js": [_ok(viejo), _ok(PERIODO)]}))
    assert r["estado"] == "ok"
    assert r["intentos"] == 3
    assert V.codigo_salida(r) == 0
    assert ("index.html", "completo", 2) in bajar.llamadas, "cada pasada revisa todo de nuevo"


def test_contenido_distinto_persistente_es_problema():
    otro = b"const Periodo = {otro: 2};\n" * 50
    r, _, _ = _correr(_sano(**{"periodo.js": [_ok(otro)]}))
    assert r["estado"] == "mal"
    assert "distinto" in r["problemas"][0]["detalle"]


def test_http_404_y_error_de_red_son_problema():
    r, _, _ = _correr(_sano(**{
        "index.html": [{"status": 404, "cuerpo": b"Not Found", "error": None}],
        "periodo.js": [{"status": None, "error": "timed out"}],
    }))
    assert r["estado"] == "mal"
    detalles = " ".join(p["detalle"] for p in r["problemas"])
    assert "404" in detalles and "timed out" in detalles


@pytest.mark.parametrize("quitar", ["index.html", "periodo.js"])
def test_artefacto_incompleto_es_sin_dato_no_verde(quitar):
    m = _manifiesto()
    del m[quitar]
    bajar = _sitio(_sano())
    r = V.vigilar(m, bajar, intentos=2, espera_s=1, dormir=lambda s: None, log=lambda *_: None)
    assert r["estado"] == "sin_dato"
    assert V.codigo_salida(r) == 2
    assert bajar.llamadas == [], "sin manifiesto válido no se baja nada"


def test_decodifica_gzip_como_el_navegador():
    """Pages varía por Accept-Encoding: se pide gzip como un navegador y se compara el contenido descomprimido."""
    assert V.decodificar(gzip.compress(PERIODO), "gzip") == PERIODO
    assert V.decodificar(PERIODO, None) == PERIODO


def test_direccion_sin_parametro_anti_cache():
    """El CDN de Pages ignora el query string en su clave de caché: un parámetro no obliga a ir al origen."""
    base = "https://ejemplo.github.io/VRP-chile/"
    assert V.direccion(base, "periodo.js") == base + "periodo.js"
    assert V.direccion(base.rstrip("/"), JSON_LASCAR) == base + JSON_LASCAR


def test_espera_inicial_supera_el_max_age_del_cdn():
    """Durante 600 s tras el despliegue el CDN puede servir legítimamente la versión anterior."""
    texto = (RAIZ / "scripts" / "vigilar_pages_servido.py").read_text(encoding="utf-8")
    assert '"--espera-inicial-s", type=float, default=660.0' in texto
    assert "--espera-inicial-s" not in WF_VIGILANCIA.read_text(encoding="utf-8"), "el workflow usa la omisión"


# --- El workflow -------------------------------------------------------------------------------------------------

def _wf():
    return yaml.safe_load(WF_VIGILANCIA.read_text(encoding="utf-8"))


def test_workflow_escucha_al_despliegue_por_su_nombre_real():
    """Si alguien renombra pages-deploy.yml, el workflow_run deja de llegar sin aviso: esta prueba lo ve."""
    wf = _wf()
    assert "on" in wf, "A43: «on» va entre comillas (Norway Problem)"
    nombre_pages = yaml.safe_load(WF_PAGES.read_text(encoding="utf-8"))["name"]
    assert wf["on"]["workflow_run"]["workflows"] == [nombre_pages]
    assert wf["on"]["workflow_run"]["types"] == ["completed"]


def test_workflow_no_comparte_concurrencia_con_el_despliegue():
    """Con el grupo «pages» cancelaría despliegues o sería cancelada por ellos y la alerta se perdería.

    Va a nivel de job: así las corridas omitidas (despliegue cancelado, que pasa varias veces por hora) no entran al
    grupo ni cancelan una revisión en curso.
    """
    wf = _wf()
    assert "concurrency" not in wf, "a nivel de workflow, una corrida omitida cancelaría la revisión en curso"
    grupo_pages = yaml.safe_load(WF_PAGES.read_text(encoding="utf-8"))["concurrency"]["group"]
    for job in wf["jobs"].values():
        grupo = job["concurrency"]["group"]
        assert grupo_pages not in (grupo, "'" + grupo_pages + "'")
        assert "workflow_run.conclusion == 'success'" in job["if"]
        # Una corrida omitida (despliegue cancelado) cae en un grupo propio aunque GitHub evaluara la concurrencia
        # antes del if: no puede quitarle el lugar a una revisión real.
        assert "github.run_id" in grupo and "'vigilancia-pages'" in grupo
        # Sin cancelar en curso: con despliegues cada menos de 13 minutos, ninguna revisión terminaría (inanición).
        assert job["concurrency"]["cancel-in-progress"] is False
        assert job["timeout-minutes"] >= 25, "660 s de espera más 4 pasadas cada 120 s, con margen"


def test_workflow_permisos_minimos_y_sin_redespliegue():
    """Sólo alerta: el redespliegue de 19:37 no arregló, cambió qué archivos salían vacíos."""
    wf = _wf()
    assert wf["permissions"] == {"contents": "read", "actions": "read", "issues": "write"}
    for job in wf["jobs"].values():
        assert "permissions" not in job, "los permisos se declaran una vez, arriba"
    texto = WF_VIGILANCIA.read_text(encoding="utf-8")
    assert "gh workflow run" not in texto


def test_workflow_corre_el_script_y_alerta_con_nrt_alert():
    texto = WF_VIGILANCIA.read_text(encoding="utf-8")
    assert "scripts/vigilar_pages_servido.py" in texto
    assert "nrt-alert" in texto
    assert "gh issue create" in texto and "gh issue close" in texto
