# -*- coding: utf-8 -*-
"""S238 (actas de las rondas 16 y 17 de Codex, aprobado por Nicolás el 2026-12-25): lo que falta en el sitio se dice.

POR QUÉ. Un volcán que desaparece del archivo o del mosaico se lee como un volcán sin nada que mostrar, y nadie sale a
buscar la falla. (R16FAD-109) Un preliminar con la sombra o la historia ilegible salía de las dos listas con código 0.
(V16-C-701) La revisión del sitio arma su lista desde el artefacto, así que un archivo que el despliegue no logró armar
no se revisaba ni se echaba de menos. (V16-A3-702) No miraba dos JSON que lee el tablero ni la serie del laboratorio.
(V16-A3-703) Los JSON recientes saltaban un volcán ilegible y terminaban en verde.

LAS DOS PREGUNTAS DEL INSTRUMENTO. ¿Fallarían con el defecto? Sí, sobre el código anterior. ¿Pueden dar verde sin mirar?
No: la lista de lo exigible sale de volcanes.js (lo que el tablero muestra), no del artefacto, y si no se puede leer es
problema; el control con el sitio completo da «ok».
"""
import importlib.util
import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
WF = RAIZ / ".github" / "workflows"


def _mod(nombre):
    s = importlib.util.spec_from_file_location(nombre + "_s238", RAIZ / "scripts" / (nombre + ".py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


A, S, V = _mod("build_archivo_json"), _mod("build_serie_json"), _mod("vigilar_pages_servido")


def _r(dt="2026-12-20 06:18"):
    return {"datetime_utc": dt, "sensor": "VIIRS_NOAA20", "vrp_mw": 0.1, "distance_class": "summit",
            "primary_cluster": {"vrp_mw": 0.1, "centroid_dist_km": 1.0}}


def _arbol(tmp_path):
    d = tmp_path / "data"
    for c in ("mirova_equivalent", "historia_34", "sombra_34"):
        (d / c).mkdir(parents=True)
    ok = json.dumps({"records": [_r()]})
    for v in A.ONCE:
        (d / "mirova_equivalent" / f"{v}.json").write_text(ok, encoding="utf-8")
    for v in ("Osorno", "Antuco"):
        (d / "historia_34" / f"{v}.json").write_text(ok, encoding="utf-8")
        (d / "sombra_34" / f"{v}.json").write_text(ok, encoding="utf-8")
    (d / "sombra_34" / "Maipo.json").write_text(ok, encoding="utf-8")   # preliminar nuevo: sin historia, es normal
    yml = "volcanoes:\n" + "".join(f"- name: {v}\n  display_name: {v}\n  lat: -30.0\n  lon: -70.0\n" for v in [*A.ONCE, "Osorno", "Antuco", "Maipo"])
    (tmp_path / "volcanoes.yaml").write_text(yml, encoding="utf-8")
    return d


def _archivo(tmp_path, d):
    sal = tmp_path / "archivo"
    rc = A.main(["--data", str(d), "--volcanes", str(tmp_path / "volcanoes.yaml"), "--salida", str(sal)])
    return rc, {v["name"]: v for v in json.loads((sal / "indice.json").read_text(encoding="utf-8"))["volcanes"]}, sal


def _serie(tmp_path, d):
    sal = tmp_path / "serie"
    return S.main(["--data", str(d), "--salida", str(sal)]), sal


def test_control_arbol_sano(tmp_path):
    d = _arbol(tmp_path)
    rc, ind, _ = _archivo(tmp_path, d)
    assert rc == 0 and len(ind) == 14 and not any(v.get("sin_dato") for v in ind.values())
    assert _serie(tmp_path, d)[0] == 0


def _romper(d, que):
    if que == "sombra ilegible":
        (d / "sombra_34" / "Osorno.json").write_text("{cortado", encoding="utf-8")
    elif que == "historia ilegible":
        (d / "historia_34" / "Osorno.json").write_text("", encoding="utf-8")
    elif que == "sombra con otra forma":
        (d / "sombra_34" / "Osorno.json").write_text('{"records": null}', encoding="utf-8")
    elif que == "sombra con texto mal codificado":
        (d / "sombra_34" / "Osorno.json").write_bytes(b'{"records": [{"x": "\xff"}]}')
    else:
        (d / "sombra_34" / "Osorno.json").unlink()


ROTURAS = ["sombra ilegible", "historia ilegible", "sombra ausente", "sombra con otra forma", "sombra con texto mal codificado"]


@pytest.mark.parametrize("que", ROTURAS)
def test_preliminar_ilegible_queda_sin_dato_en_el_archivo(tmp_path, que, capsys):
    d = _arbol(tmp_path)
    _romper(d, que)
    rc, ind, sal = _archivo(tmp_path, d)
    assert rc == 2, "el despliegue tiene que avisar"
    assert ind["Osorno"]["sin_dato"] is True and ind["Osorno"]["preliminar"] is True and ind["Osorno"]["n"] is None
    assert not (sal / "Osorno.json").exists(), "una lista vacía se leería como volcán tranquilo"
    assert ind["Antuco"]["n"] == 1 and not ind["Antuco"].get("sin_dato"), "los demás salen igual"
    assert "Osorno" in capsys.readouterr().err


@pytest.mark.parametrize("que", ROTURAS)
def test_preliminar_ilegible_hace_avisar_a_la_serie(tmp_path, que, capsys):
    d = _arbol(tmp_path)
    _romper(d, que)
    rc, sal = _serie(tmp_path, d)
    assert rc == 2 and not (sal / "Osorno.json").exists() and (sal / "Antuco.json").exists()
    assert "Osorno" in capsys.readouterr().err


def test_la_pagina_del_archivo_muestra_sin_dato():
    html = (RAIZ / "frontend" / "archivo.html").read_text(encoding="utf-8")
    assert re.search(r'v\.sin_dato \? " · sin dato"', html), "el selector no puede decir «null filas»"
    assert "sin_dato" in re.search(r"async function filasDe\(nombre\) \{.*?\n\}", html, re.S).group(0)


# ---------- V16-A3-703 ----------
def test_recientes_avisa_si_salta_un_volcan(tmp_path):
    (tmp_path / "Lascar.json").write_text(json.dumps({"records": [_r()]}), encoding="utf-8")
    cmd = [sys.executable, str(RAIZ / "scripts" / "build_recent_json.py"), "--data-dir", str(tmp_path), "--now", "2026-12-25"]
    assert subprocess.run(cmd, capture_output=True).returncode == 0
    (tmp_path / "Copahue.json").write_text("{cortado", encoding="utf-8")
    (tmp_path / "Llaima.json").write_bytes(b'{"records": [{"x": "\xff"}]}')
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 1 and "Copahue" in r.stderr and "Llaima" in r.stderr
    assert (tmp_path / "Lascar_recent.json").exists(), "los legibles se escriben igual"


def test_el_despliegue_no_se_cae_si_un_generador_avisa():
    pasos = yaml.safe_load((WF / "pages-deploy.yml").read_text(encoding="utf-8"))["jobs"]["build"]["steps"]
    run = next(p["run"] for p in pasos if p.get("name") == "Prepare Pages artifact")
    for g in ("build_recent_json.py", "build_serie_json.py", "build_archivo_json.py", "build_marcas_preliminares.py"):
        (linea,) = [x for x in run.splitlines() if x.strip().startswith("python scripts/" + g)]
        assert '|| echo "::warning::' in linea, g + ": con bash -e, un aviso no puede dejar al sitio sin publicar"


# ---------- V16-C-701 y V16-A3-702 ----------
VOLCANES_JS = (RAIZ / "frontend" / "volcanes.js").read_bytes()


def _sitio(quitar=(), volcanes=VOLCANES_JS):
    m = {"index.html": b"<html></html>", "periodo.js": b"const P = 1;\n", "volcanes.js": volcanes}
    nombres = V.volcanes_del_tablero(VOLCANES_JS.decode("utf-8"))
    for f in V.exigidos(nombres):
        m[f] = b'{"x": 1}'
    return {k: v for k, v in m.items() if k not in quitar}


def _tar(tmp_path, miembros):
    ruta = tmp_path / "artifact.tar"
    with tarfile.open(ruta, "w") as t:
        for n, datos in miembros.items():
            i = tarfile.TarInfo("./" + n)
            i.size = len(datos)
            t.addfile(i, io.BytesIO(datos))
    return ruta


def _revisar(tmp_path, monkeypatch, miembros):
    """La revisión completa (main) sobre un sitio que sirve bien todo lo que trae el artefacto."""
    def bajar(nombre, tipo, intento):
        if nombre not in miembros:
            return {"status": 404, "largo": 0, "error": None}
        if tipo == "completo":
            return {"status": 200, "cuerpo": miembros[nombre], "error": None}
        return {"status": 200, "largo": len(miembros[nombre]), "largo_real": len(miembros[nombre]), "error": None}
    monkeypatch.setattr(V, "bajar_de_la_red", lambda *_: bajar)
    sal = tmp_path / "r.json"
    rc = V.main(["--tar", str(_tar(tmp_path, miembros)), "--base-url", "http://x/", "--espera-inicial-s", "0",
                 "--espera-s", "0", "--json-out", str(sal)])
    return rc, json.loads(sal.read_text(encoding="utf-8"))


def test_volcanes_del_tablero_son_los_que_muestra_la_pagina():
    n = V.volcanes_del_tablero(VOLCANES_JS.decode("utf-8"))
    r = subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(require(process.argv[1]).VOLCANOES.map(v => [v.name, !!v.hasMirova])))",
                        str(RAIZ / "frontend" / "volcanes.js")], capture_output=True, text=True, encoding="utf-8", check=True)
    assert sorted(n.items()) == sorted((a, b) for a, b in json.loads(r.stdout))


def test_control_sitio_completo_da_ok(tmp_path, monkeypatch):
    rc, r = _revisar(tmp_path, monkeypatch, _sitio())
    assert (rc, r["estado"], r["problemas"]) == (0, "ok", [])


@pytest.mark.parametrize("falta", ["data/marcas_preliminares.json", "data/archivo/indice.json", "data/archivo/Osorno.json",
                                   "data/archivo/Lascar.json", "data/serie/Osorno.json", "data/serie/Lascar.json",
                                   "data/mirova_equivalent/Lascar_recent.json"])
def test_lo_que_el_despliegue_no_armo_queda_mal(tmp_path, monkeypatch, falta):
    rc, r = _revisar(tmp_path, monkeypatch, _sitio(quitar=(falta,)))
    assert rc == 1 and r["estado"] == "mal"
    assert [p["archivo"] for p in r["problemas"]] == [falta]
    p = r["problemas"][0]
    assert "no está en el artefacto" in p["detalle"] and p["pasadas_mal"] == r["intentos"]


def test_lista_de_volcanes_ilegible_no_es_verde(tmp_path, monkeypatch):
    rc, r = _revisar(tmp_path, monkeypatch, _sitio(volcanes=b"const OTRA = [];\n"))
    assert rc == 1 and any(p["archivo"] == "volcanes.js" for p in r["problemas"])


def test_mira_los_json_de_auditoria_que_lee_el_tablero_y_el_laboratorio(tmp_path):
    nuevos = ["data/audit_continuous/latest.json", "data/audit_continuous/comparacion_via_k.json",
              "data/laboratorio_nhi/indice.json", "data/laboratorio_nhi/lascar_crater/serie.json"]
    fuera = ["data/audit_continuous/guardia_modis_latest.json", "data/laboratorio_nhi/lascar_crater/recorte.png"]
    m = V.manifiesto_desde_tar(_tar(tmp_path, {n: b'{"x": 1}' for n in nuevos + fuera}))
    assert sorted(m) == sorted(nuevos)
    # y son los que las páginas piden de verdad
    fuente = "".join((RAIZ / "frontend" / p).read_text(encoding="utf-8") for p in ("index.html", "comparacion_via_k.js", "experimental/nhi.js"))
    assert "data/audit_continuous/latest.json" in fuente and "data/audit_continuous/comparacion_via_k.json" in fuente
    assert "data/laboratorio_nhi/" in fuente and "/serie.json" in fuente and "indice.json" in fuente


def test_el_issue_explica_un_archivo_que_no_se_armo():
    y = (WF / "vigilancia-pages.yml").read_text(encoding="utf-8")
    assert "no está en el artefacto" in y and "Prepare Pages artifact" in y


def test_textos_limpios():
    for p in (Path(__file__), RAIZ / "scripts" / "vigilar_pages_servido.py", RAIZ / "scripts" / "build_archivo_json.py"):
        s = p.read_text(encoding="utf-8")
        assert chr(0x2014) not in s and chr(0x2013) not in s, p.name
